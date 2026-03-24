# connection_helper Script
# Script created  11/12/2025
# Last updated 2/01/2026

import pandas as pd
import os
from urllib.parse import urlparse
import requests
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout, Error as PlaywrightError
from src.file_helper import save_analysis_dataset
from src.utils import config as conf
from src.utils.logger import get_logger
from concurrent.futures import ThreadPoolExecutor, as_completed

logger = get_logger(__name__)

def connect_insight(filename: str) -> pd.DataFrame:
    '''
    Imports dataset from a data file using pandas read_excel function.
    Args:
        filename: Full path to the data file
    Returns:
        Pandas DataFrame
    '''
    # Read the dataset into a DataFrame. Ignore the first 3 rows.
    df: pd.DataFrame = pd.read_excel(filename,
                                   skiprows=3,
                                   header=0)
    required_columns = conf.IMPORTED_FILE_COLUMNS
    missing = set(required_columns) - set(df.columns)
    if missing:
        raise ValueError(f"Cornell imported file missing required columns: {missing}")
    
    # Convert 'Appt Date' to conf.DATE_FORMAT
    df['Appt Date'] = pd.to_datetime(df['Appt Date']).dt.strftime(conf.DATE_FORMAT)
    
    # remove rows corresponnding to today's date
    today_str = pd.Timestamp.now().strftime(conf.DATE_FORMAT)
    df = df[df['Appt Date'] != today_str]
    logger.info(f'Imported dataset from {filename} with {len(df)} entries after filtering today\'s date.')
    
    # filter out rows with 'Appt Type' or 'Calendar Name' contained in the excluded list
    excluded_types = conf.EXCLUDED_APPT_TYPES
    
    if excluded_types:
        initial_count = len(df)
        df = df[~df['Appt Type'].isin(excluded_types) & ~df['Calendar Name'].isin(excluded_types)]
        filtered_count = len(df)
        logger.info(f'Filtered out {initial_count - filtered_count} entries with excluded appointment types.')

    # save the exluded entries to a csv file for debugging
    # get the excluded entries
    excluded_df = df[df['Appt Type'].isin(excluded_types) | df['Calendar Name'].isin(excluded_types)]
    logger.debug(f'Excluded entries:\n{excluded_df.to_string()}')

    if conf.DEBUG_MODE and not excluded_df.empty:
        save_analysis_dataset(conf.OUTPUT_DIR, 'debug_excluded_appointments.csv', excluded_df)

    if conf.DEBUG_MODE:
        logger.debug('Imported DataFrame head:\n')
        logger.debug(df.head().to_string())

    # save the dataframe to a csv file for debugging
    if conf.DEBUG_MODE:
        save_analysis_dataset(conf.OUTPUT_DIR, 'debug_imported_dataset.csv', df)
    
    return df

def get_anesthesia_appointment_info():
    '''
    Download dataset from https://vetapp.vet.cornell.edu/cuha-insights/display?id=23 in csv format
    rename it to anesthesia appointments.csv
    and return it as a pandas dataframe
    
    TODO: Implement this function to automate CUHA Insights data download.
    Currently, users must manually download the file from CUHA Insights.
    
    Args:
        None
    Returns:
        pd.DataFrame: The main dataset as a DataFrame
    '''
    # https://vetapp.vet.cornell.edu/cuha-insights/display?id=23
    raise NotImplementedError(
        "Automated download from CUHA Insights not yet implemented. "
        "Please manually download the Excel file from the link above and place it in data/files/"
    )


def get_pdfs(case_numbers: list[str], _dir: str, browser: str = "chromium", fast_mode: bool = True, max_workers: int = 6) -> None:
    '''
    Download PDFs for given case_numbers.
    fast_mode:
        1. Single navigation to Hospitalizations / Archive.
        2. Scrape anesthetic API hrefs directly from dropdowns per row.
        3. Concurrent requests.Session downloads.
    Falls back to existing slower per-case flow if href scrape fails.
    '''
    user = getattr(conf, "SMARTFLOW_USERNAME", "")
    password = getattr(conf, "SMARTFLOW_PASSWORD", "")
    login_url = getattr(conf, "SMARTFLOW_LOGIN_URL", "")
    if not (user and password and login_url):
        logger.error("Missing credentials or login URL.")
        return

    os.makedirs(_dir, exist_ok=True)

    with sync_playwright() as p:
        engine = {"firefox": p.firefox, "chromium": p.chromium, "webkit": p.webkit}.get(browser.lower(), p.firefox)
        # Launch with longer timeout settings
        browser_obj = engine.launch(
            headless=True,
            timeout=60000  # 60 second launch timeout
        )
        context = browser_obj.new_context(
            accept_downloads=True,
            ignore_https_errors=True
        )
        # Set longer default timeouts for the page
        page = context.new_page()
        page.set_default_timeout(60000)  # 60 seconds for page operations

        # Login (lighter waits)
        try:
            page.goto(login_url, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_selector(getattr(conf, "SMARTFLOW_EMAIL_SELECTOR", "input[placeholder*='email' i]"), timeout=10000)
            page.fill(getattr(conf, "SMARTFLOW_EMAIL_SELECTOR", "input[placeholder*='email' i]"), user)
            page.fill(getattr(conf, "SMARTFLOW_PASSWORD_SELECTOR", "input[type='password']"), password)
            
            # Click submit and wait for navigation
            with page.expect_navigation(timeout=60000):
                page.click(getattr(conf, "SMARTFLOW_SUBMIT_SELECTOR", "input[type='submit']"))
            
            # Additional wait for page to stabilize after login
            page.wait_for_timeout(2000)
            logger.debug(f"Login successful. Current URL: {page.url}")
        except PlaywrightTimeout as e:
            logger.error(f"Login failed: {e}")
            logger.error(f"Current URL after timeout: {page.url}")
            # Try to capture page content for debugging
            try:
                page.screenshot(path=os.path.join(_dir, "login_error.png"))
                logger.error(f"Screenshot saved to: {os.path.join(_dir, 'login_error.png')}")
            except Exception as screenshot_err:
                logger.debug(f"Could not save screenshot: {screenshot_err}")
            return
        except Exception as e:
            logger.error(f"Unexpected error during login: {e}")
            return

        # Build requests session once (safe access to optional cookie keys)
        session = requests.Session()
        for c in context.cookies():
            name = c.get("name")
            value = c.get("value")
            if not name or not value:
                continue
            domain = c.get("domain")
            path = c.get("path", "/")
            try:
                session.cookies.set(name, value, domain=domain, path=path)
            except (TypeError, ValueError) as e:
                logger.debug(f"Failed to set cookie {name}: {e}")
                continue

        # Fast mode path
        if fast_mode:
            logger.info("Fast mode enabled: single-page scrape + concurrent downloads.")
            # Navigate to Hospitalizations / Archive page once
            hosp_url = getattr(conf, "SMARTFLOW_ARCHIVE_URL", "") or getattr(conf, "SMARTFLOW_HOSPITALIZATIONS_URL", "")
            if hosp_url:
                try:
                    page.goto(hosp_url, wait_until="domcontentloaded", timeout=60000)
                    logger.debug(f"Navigated to: {hosp_url}")
                    page.wait_for_timeout(3000)  # Wait for page to stabilize
                except PlaywrightTimeout as e:
                    logger.error(f"Timeout navigating to hospitalizations page: {e}")
                    return
            else:
                logger.warning("Hospitalizations URL not configured; falling back to slow mode.")
            
            # Wait for search selector to be available
            search_selector = getattr(conf, "SMARTFLOW_SEARCH_SELECTOR", "input[type='search']")
            try:
                page.wait_for_selector(search_selector, timeout=30000, state="visible")
                logger.debug(f"Search input found: {search_selector}")
            except PlaywrightTimeout:
                logger.error(f"Search input not found: {search_selector}. Page might not have loaded correctly.")
                logger.error(f"Current URL: {page.url}")
                # Try to save a screenshot for debugging
                try:
                    screenshot_path = os.path.join(_dir, "debug_page_load_error.png")
                    page.screenshot(path=screenshot_path)
                    logger.error(f"Screenshot saved to: {screenshot_path}")
                except Exception:
                    pass
                return
            
            # For each case: search, open row dropdown, scrape href (avoid export click)
            api_targets: dict[str, str] = {}
            for case in case_numbers:
                try:
                    # Clear search
                    page.locator(search_selector).click(timeout=10000)
                    page.locator(search_selector).press("Control+A")
                    page.locator(search_selector).press("Delete")
                    page.fill(search_selector, str(case), timeout=10000)
                    page.keyboard.press("Enter")
                    page.wait_for_timeout(800)  # Increased wait time

                    row = page.locator("table tbody tr", has_text=str(case)).first
                    if row.count() == 0:
                        logger.warning(f"No row for case {case}")
                        continue
                    # Open reports dropdown (reuse helper logic minimal)
                    try:
                        trigger = row.locator(".search-download-reports").first
                        if trigger.count() == 0:
                            # fallback: last cell click
                            row.locator("td").last.click(timeout=5000)
                        else:
                            trigger.click(timeout=5000)
                        page.wait_for_timeout(300)  # Increased wait
                    except (PlaywrightError, PlaywrightTimeout) as e:
                        logger.debug(f"Failed to open dropdown for case {case}: {e}")
                        continue

                    # Find anesthetic anchor without initiating browser download
                    href_loc = page.locator("a[href*='/api/'][href*='anesthetic' i]").first
                    if href_loc.count() == 0:
                        logger.warning(f"No anesthetic link for case {case}")
                        continue
                    href = href_loc.get_attribute("href")
                    if href:
                        if href.startswith("/") and hosp_url.startswith("http"):
                            parsed = urlparse(hosp_url)
                            href = f"{parsed.scheme}://{parsed.netloc}{href}"
                        api_targets[case] = href
                        logger.debug(f"Scraped URL for {case}: {href}")
                except PlaywrightTimeout as e:
                    logger.warning(f"Timeout during scrape for case {case}: {e}")
                    continue
                except Exception as e:
                    logger.debug(f"Scrape failed for {case}: {e}")
                    continue

            # Concurrent downloads
            def _download(case: str, url: str) -> tuple[str, bool, str]:
                target = os.path.join(_dir, f"{case}.pdf")
                try:
                    r = session.get(url, stream=True, timeout=60)  # Increased timeout
                    r.raise_for_status()
                    with open(target, "wb") as f:
                        for chunk in r.iter_content(8192):
                            if chunk:
                                f.write(chunk)
                    return case, True, target
                except requests.exceptions.Timeout as e:
                    return case, False, f"Timeout: {str(e)}"
                except requests.exceptions.RequestException as e:
                    return case, False, f"Request error: {str(e)}"
                except Exception as e:
                    return case, False, f"Unexpected error: {str(e)}"

            results = []
            logger.info(f"Starting concurrent downloads for {len(api_targets)} cases...")
            with ThreadPoolExecutor(max_workers=max_workers) as ex:
                fut_map = {ex.submit(_download, c, u): c for c, u in api_targets.items()}
                completed = 0
                for fut in as_completed(fut_map):
                    case = fut_map[fut]
                    try:
                        ok_case, ok, info = fut.result()
                        completed += 1
                        if ok:
                            logger.info(f"[{completed}/{len(api_targets)}] Downloaded (fast): {info}")
                        else:
                            logger.warning(f"[{completed}/{len(api_targets)}] Fast download failed for {case}: {info}")
                        results.append((case, ok))
                    except Exception as e:
                        logger.error(f"Error processing result for {case}: {e}")
                        results.append((case, False))

            # Any failures fall back to slow single-case export
            fallback_cases = [c for c, ok in results if not ok]
            remaining_cases = [c for c in case_numbers if c not in api_targets] + fallback_cases
            if remaining_cases:
                logger.info(f"Falling back to slow mode for {len(remaining_cases)} cases.")
                # Call original slow path for remaining cases
                for c in remaining_cases:
                    try:
                        _slow_download_single(page, session, c, _dir)
                    except Exception as e:
                        logger.error(f"Slow download failed for case {c}: {e}")
        else:
            # Slow mode (original approach) per case
            for c in case_numbers:
                try:
                    _slow_download_single(page, session, c, _dir)
                except Exception as e:
                    logger.error(f"Slow download failed for case {c}: {e}")

        try:
            context.close()
            browser_obj.close()
        except Exception as e:
            logger.warning(f"Error closing browser/context: {e}")

def _slow_download_single(page, session: requests.Session | None, case: str, _dir: str) -> None:
    """
    Minimal slower fallback path: search → open row → export → capture API or browser download.
    """
    try:
        search_selector = getattr(conf, "SMARTFLOW_SEARCH_SELECTOR", "input[type='search']")
        page.locator(search_selector).click(timeout=10000)
        page.locator(search_selector).press("Control+A")
        page.locator(search_selector).press("Delete")
        page.fill(search_selector, str(case), timeout=10000)
        page.keyboard.press("Enter")
        page.wait_for_timeout(800)
        row = page.locator("table tbody tr", has_text=str(case)).first
        if row.count() == 0:
            logger.warning(f"Slow mode: case {case} not found.")
            return
        # Open dropdown
        try:
            trigger = row.locator(".search-download-reports").first
            if trigger.count() > 0:
                trigger.click(timeout=5000)
            else:
                row.locator("td").last.click(timeout=5000)
            page.wait_for_timeout(300)
        except (PlaywrightError, PlaywrightTimeout) as e:
            logger.debug(f"Failed to open dropdown for case {case}: {e}")
        href_loc = page.locator("a[href*='/api/'][href*='anesthetic' i]").first
        api_url = href_loc.get_attribute("href") if href_loc.count() > 0 else None
        target = os.path.join(_dir, f"{case}.pdf")
        if api_url and session:
            try:
                r = session.get(api_url, stream=True, timeout=60)
                r.raise_for_status()
                with open(target, "wb") as f:
                    for chunk in r.iter_content(8192):
                        if chunk:
                            f.write(chunk)
                logger.info(f"Downloaded (slow API): {target}")
                return
            except Exception as e:
                logger.warning(f"Slow API download failed for {case}: {e}")
        # Browser fallback
        try:
            with page.expect_download(timeout=30000) as dl_info:
                href_loc.click(timeout=5000)
            dl_info.value.save_as(target)
            logger.info(f"Downloaded (browser): {target}")
        except Exception as e:
            logger.error(f"Browser download failed for {case}: {e}")
    except PlaywrightTimeout:
        logger.warning(f"Slow download navigation timeout for case {case}")
    except PlaywrightError as e:
        logger.warning(f"Slow download Playwright error for case {case}: {e}")
    except Exception as e:
        logger.exception(f"Unexpected error in slow download for case {case}: {e}")