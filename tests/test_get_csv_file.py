import pandas as pd
import time
import os
from pathlib import Path

from src.utils import config as conf
from src.utils.logger import setup_logging, get_logger
from src.graph_helper import plot_caseload_graphs



from urllib.parse import urlparse
import requests
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout, Error as PlaywrightError

from concurrent.futures import ThreadPoolExecutor, as_completed

# Initialize logging
setup_logging()
logger = get_logger(__name__)

def get_csv_file():
    '''
    Download dataset from https://vetapp.vet.cornell.edu/cuha-insights/display?id=23 in csv format
    rename it to anesthesia_appointments.csv
    and return it as a pandas dataframe
    Returns:
        pd.DataFrame: The main dataset as a DataFrame
    '''
    url = getattr(conf, "CUHA_INSIGHTS_URL", "")
    download_path = Path(conf.IMPORTED_FILES_DIR)
    download_path.mkdir(parents=True, exist_ok=True)
    user = getattr(conf, "CUHA_INSIGHTS_USERNAME", "")
    password = getattr(conf, "CUHA_INSIGHTS_PASSWORD", "")
    login_url = getattr(conf, "CUHA_INSIGHTS_LOGIN_URL", "")
    if not (user and password and login_url):
        logger.error("Missing CUHA Insights credentials or login URL.")
        logger.error(f"User: {'✓' if user else '✗'}, Password: {'✓' if password else '✗'}, Login URL: {'✓' if login_url else '✗'}")
        return None

    
    try:
        with sync_playwright() as p:
            # Launch browser
            browser = p.firefox.launch(headless=False)
            # Ignore SSL certificate errors for internal Cornell sites
            context = browser.new_context(
                accept_downloads=True,
                ignore_https_errors=True
            )
            page = context.new_page()
            
            # Navigate directly to the insights page (Cornell SSO will redirect to login)
            logger.info(f"Navigating to {url}")
            page.goto(url, wait_until='domcontentloaded', timeout=60000)
            
            # Handle Cornell login if redirected
            try:
                # Wait for NetID field (Cornell login page) - the input doesn't have name="netid", just id
                page.wait_for_selector('input[type="text"]', timeout=10000)
                logger.info("Cornell login page detected")
                
                # Fill NetID - there's only one text input on this page
                netid_field = page.locator('input[type="text"]').first
                netid_field.click()  # Click to focus first
                netid_field.fill("")  # Clear any existing value
                netid_field.type(user, delay=50)  # Type instead of fill for consistency
                logger.info(f"NetID typed: {user}")
                
                # Small wait to ensure form processes input
                page.wait_for_timeout(500)
                
                # Click Continue button
                continue_button = page.locator('button:has-text("Continue")').first
                continue_button.click()
                logger.info("Continue button clicked")
                
                # Wait for page to transition
                page.wait_for_timeout(2000)
                
                # Take screenshot after clicking continue
                page.screenshot(path=str(download_path / "after_continue.png"))
                logger.info("Screenshot after Continue saved")
                
                # Check if password field appears
                try:
                    page.wait_for_selector('input[type="password"]', timeout=10000)
                    logger.info("Password field found")
                    
                    password_field = page.locator('input[type="password"]').first
                    password_field.click()
                    
                    # Verify we have a password to fill
                    if not password:
                        logger.error("Password is empty! Check your .env file")
                        raise Exception("CUHA_INSIGHTS_PASSWORD is not set")
                    
                    logger.info(f"Password length: {len(password)} characters")
                    
                    # Clear the field first
                    password_field.fill("")
                    
                    # For passwords with special characters, use type() instead of fill()
                    # type() simulates actual keyboard input which handles special chars better
                    password_field.type(password, delay=50)
                    logger.info("Password typed character by character")
                    
                    # Wait a moment and take a screenshot
                    page.wait_for_timeout(1000)
                    page.screenshot(path=str(download_path / "before_submit.png"))
                    logger.info("Screenshot before submitting password saved")
                    
                    # Submit login - try multiple possible submit buttons
                    try:
                        login_button = page.locator('button:has-text("Log in"), button[type="submit"], input[type="submit"]').first
                        login_button.click()
                        logger.info("Login button clicked")
                    except Exception as e:
                        logger.warning(f"Could not find login button: {e}")
                        # Try pressing Enter instead
                        password_field.press("Enter")
                        logger.info("Pressed Enter on password field")
                    
                    # Wait for page to process login
                    page.wait_for_timeout(3000)
                    
                    # Check where we actually ended up
                    final_url = page.url
                    logger.info(f"After login submission, current URL: {final_url}")
                    
                    # Take screenshot to see what page we're on
                    page.screenshot(path=str(download_path / "after_login_submit.png"))
                    logger.info("Screenshot after login submit saved")
                    
                    # Look for error messages on the page
                    try:
                        error_elements = page.locator('div.error, span.error, p.error, div[class*="alert"], div[class*="message"]').all()
                        if error_elements:
                            for elem in error_elements:
                                error_text = elem.text_content()
                                if error_text and error_text.strip():
                                    logger.error(f"Error message on page: {error_text.strip()}")
                    except Exception as e:
                        logger.debug(f"No error messages found: {e}")
                    
                    # Check if we're still on login/SSO page (likely means 2FA needed)
                    if "shibidp.cit.cornell.edu" in final_url or "duo" in final_url.lower():
                        logger.warning("Two-Factor Authentication (2FA) required")
                        logger.warning("=" * 60)
                        logger.warning("PLEASE COMPLETE 2FA IN THE BROWSER WINDOW")
                        logger.warning("Choose your 2FA method (Duo Push, SMS, etc.) and approve")
                        logger.warning("The script will wait up to 3 minutes for you to complete 2FA")
                        logger.warning("=" * 60)
                        
                        # Wait up to 3 minutes for manual 2FA completion
                        # The user needs to interact with the browser to choose and approve 2FA
                        try:
                            page.wait_for_url(lambda url: "vetapp.vet.cornell.edu" in url and "display" in url, timeout=180000)
                            logger.info("2FA completed successfully! Redirected to insights page")
                        except PlaywrightTimeout:
                            logger.error("2FA timeout - no approval received within 3 minutes")
                            logger.error("Please make sure to approve the 2FA request")
                            raise Exception("Login failed - 2FA not completed in time")
                    elif "vetapp.vet.cornell.edu" in final_url and "display" in final_url:
                        logger.info("Login successful, redirected to insights page (no 2FA required)")
                    else:
                        logger.warning(f"Unexpected URL after login: {final_url}")
                        logger.warning("Waiting to see if redirect happens...")
                        page.wait_for_timeout(5000)
                        final_url = page.url
                        if "vetapp.vet.cornell.edu" not in final_url:
                            raise Exception(f"Login failed - unexpected redirect to: {final_url}")
                    
                except PlaywrightTimeout:
                    logger.warning("Password field not found - checking current URL")
                    current_url = page.url
                    logger.info(f"Current URL: {current_url}")
                    
                    # Take screenshot to see what's happening
                    page.screenshot(path=str(download_path / "no_password_field.png"))
                    logger.info("Screenshot saved as no_password_field.png")
                    
                    if "vetapp.vet.cornell.edu" in current_url and "display" in current_url:
                        logger.info("Already on insights page - login may have succeeded")
                    else:
                        logger.error("Not on insights page and no password field found")
                        raise Exception("Login flow stuck - check screenshots for details")
                
            except PlaywrightTimeout:
                logger.info("No login required or already authenticated")
            
            # Wait for the page content to load - try multiple possible selectors
            try:
                page.wait_for_selector('div.visual-view-header, table, div[class*="visual"], div[class*="container"]', timeout=30000)
                logger.info("Page loaded successfully")
            except PlaywrightTimeout:
                # Take a screenshot to debug
                screenshot_path = download_path / "page_debug.png"
                page.screenshot(path=str(screenshot_path))
                logger.error(f"Page element not found. Screenshot saved to {screenshot_path}")
                raise
            
            # Wait longer for any embedded content (iframe, tableau, etc.) to load
            page.wait_for_timeout(5000)
            logger.info("Waiting for data visualization to load...")
            
            # Take a screenshot to see what's on the page
            screenshot_path = download_path / "page_after_login.png"
            page.screenshot(path=str(screenshot_path))
            logger.info(f"Screenshot saved to {screenshot_path}")
            
            # Log all frames on the page
            iframes = page.frames
            logger.info(f"Found {len(iframes)} frames on the page")
            for i, frame in enumerate(iframes):
                logger.info(f"Frame {i}: URL={frame.url}, Name={frame.name}")
            
            # Log all buttons on the main page
            logger.info("Searching for all buttons on main page...")
            all_buttons = page.locator('button').all()
            logger.info(f"Found {len(all_buttons)} buttons on main page")
            for i, btn in enumerate(all_buttons[:10]):  # Log first 10
                try:
                    text = btn.text_content(timeout=500) or ""
                    classes = btn.get_attribute("class", timeout=500) or ""
                    logger.info(f"  Button {i}: text='{text.strip()}', classes='{classes}'")
                except:
                    pass
            
            # The data is in an AWS QuickSight iframe - need to work with that frame
            logger.info("Looking for QuickSight iframe...")
            quicksight_frame = None
            for frame in iframes:
                if "quicksight.aws.amazon.com" in frame.url:
                    quicksight_frame = frame
                    logger.info(f"Found QuickSight iframe: {frame.url[:100]}...")
                    break
            
            if not quicksight_frame:
                logger.error("QuickSight iframe not found!")
                raise Exception("QuickSight dashboard iframe not loaded")
            
            # Wait for content to load in the iframe
            logger.info("Waiting for QuickSight dashboard to fully load...")
            page.wait_for_timeout(3000)
            
            # The menu button is inside the QuickSight iframe
            logger.info("Looking for menu options button in QuickSight iframe...")
            
            # Try to find and click the menu options button in the iframe
            try:
                # Look for buttons in the QuickSight iframe
                iframe_buttons = quicksight_frame.locator('button').all()
                logger.info(f"Found {len(iframe_buttons)} buttons in QuickSight iframe")
                
                # Log first few buttons to see what's available
                for i, btn in enumerate(iframe_buttons[:15]):
                    try:
                        text = btn.text_content(timeout=500) or ""
                        aria_label = btn.get_attribute("aria-label", timeout=500) or ""
                        title = btn.get_attribute("title", timeout=500) or ""
                        logger.info(f"  Iframe Button {i}: text='{text.strip()}', aria-label='{aria_label}', title='{title}'")
                    except:
                        pass
                
                # Try multiple selectors for the menu button in QuickSight
                menu_selectors = [
                    'button[aria-label*="Menu"]',
                    'button[aria-label*="More"]',
                    'button[title*="Menu"]',
                    'button[aria-label*="options"]',
                    'button:has(svg)', # SVG icons common in QuickSight
                ]
                
                menu_button = None
                for selector in menu_selectors:
                    try:
                        count = quicksight_frame.locator(selector).count()
                        if count > 0:
                            logger.info(f"Found {count} elements in iframe with selector: {selector}")
                            menu_button = quicksight_frame.locator(selector).last  # Usually on the right
                            logger.info(f"Using selector: {selector}")
                            break
                    except Exception as e:
                        logger.debug(f"Selector {selector} failed: {e}")
                        continue
                
                if not menu_button:
                    logger.error("Could not find menu button in QuickSight iframe")
                    logger.info("Please check the button logs above to identify the correct button")
                    raise Exception("Menu button not found in iframe")
                
                # Try to interact with the button (force click since iframe elements can be tricky)
                logger.info("Clicking menu button...")
                menu_button.click(force=True, timeout=10000)
                logger.info("Menu button clicked")
                
                # Wait for the dropdown menu to appear
                page.wait_for_timeout(2000)
                
                # Take screenshot of the menu
                page.screenshot(path=str(download_path / "menu_opened.png"))
                logger.info("Screenshot of opened menu saved")
                
                # Look for "Export to CSV" or similar option in the dropdown
                export_option_selectors = [
                    'button:has-text("Export to CSV")',
                    'a:has-text("Export to CSV")',
                    'button:has-text("Export")',
                    'a:has-text("Export")',
                    'button:has-text("Download")',
                    'a:has-text("Download")',
                ]
                
                export_option = None
                for selector in export_option_selectors:
                    try:
                        if page.locator(selector).count() > 0:
                            export_option = page.locator(selector).first
                            logger.info(f"Found export option with selector: {selector}")
                            break
                    except:
                        continue
                
                if not export_option:
                    logger.error("Menu opened but couldn't find export option. Check menu_opened.png")
                    raise Exception("Export option not found in menu")
                
                # Set up download handler before clicking
                with page.expect_download(timeout=30000) as download_info:
                    export_option.click()
                    logger.info("Clicked export option")
                
                download = download_info.value
                
                # Save the downloaded file
                target_file = download_path / "anesthesia_appointments.csv"
                download.save_as(target_file)
                logger.info(f"CSV file downloaded and saved to {target_file}")
                
            except PlaywrightTimeout as e:
                logger.error(f"Timeout while interacting with menu: {e}")
                page.screenshot(path=str(download_path / "error_state.png"))
                raise
            except Exception as e:
                logger.error(f"Error while clicking menu: {e}")
                page.screenshot(path=str(download_path / "error_state.png"))
                raise
            
            # Close browser
            browser.close()
            
            # Read and return the CSV as DataFrame
            df = pd.read_csv(target_file)
            logger.info(f"CSV loaded successfully with {len(df)} rows")
            return df
            
    except PlaywrightTimeout as e:
        logger.error(f"Timeout while downloading CSV: {e}")
        raise
    except PlaywrightError as e:
        logger.error(f"Playwright error while downloading CSV: {e}")
        raise
    except Exception as e:
        logger.exception(f"Unexpected error downloading CSV: {e}")
        raise

def main() -> None:
    # Read main working dataset
    #working_dataset: pd.DataFrame = pd.read_csv(conf.DATASET)

    # Create daily Dataset
    #pivot_dataset: tuple[pd.DataFrame, pd.DataFrame, int, str] = create_daily_dataset()
    #logger.info('Daily caseload dataset created successfully.')
    #logger.info(f'Filtered dataset preview for the month of {pivot_dataset[2]} for hospital {pivot_dataset[3]}:\n{pivot_dataset[1]}')

    # Create monthly Dataset
    df = get_csv_file()
    logger.info('Monthly caseload dataset created successfully.')
    logger.info(f'Monthly dataset preview:\n{df}')
    

if __name__ == "__main__":
    
    main()