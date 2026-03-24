# Config script for the project
# Script created on 10/21/2025
# Last updated 03/24/2026

import os
from dotenv import load_dotenv
from datetime import datetime

# Get the project root directory (two levels up from this file)
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Define file paths relative to project root
DATA_DIR = os.path.join(PROJECT_ROOT, 'data')

# Path to data file (relative to project root)
IMPORTED_FILES_DIR = os.path.join(DATA_DIR, 'files')
OUTPUT_DIR = os.path.join(DATA_DIR, 'output')
IMPORTED_PDF_DIR = os.path.join(DATA_DIR, 'pdf_files')
DATASET_ANALYSIS_DIR = os.path.join(DATA_DIR, 'dataset_analysis')
PLOTS_DIR = os.path.join(DATA_DIR, 'plots')

# Input/Output files
MONTH: int = datetime.now().month
FILENAME: str = os.path.join(IMPORTED_FILES_DIR, 'Anesthesia_Appointme.xlsx')
DATASET: str = os.path.join(OUTPUT_DIR, 'dataset.csv')
DATASET_ANALYSIS_MONTH: str = os.path.join(DATASET_ANALYSIS_DIR, f'analysis_results_monthly_{MONTH}.csv')
DATASET_ANALYSIS_MONTH_PIVOT: str = os.path.join(DATASET_ANALYSIS_DIR, f'analysis_results_monthly_pivot_{MONTH}.csv')
CASELOAD_PLOT: str = os.path.join(PLOTS_DIR, f'caseload_monthly_{MONTH}.png')
CASELOAD_PLOT_PIVOT: str = os.path.join(PLOTS_DIR, f'caseload_monthly_pivot_{MONTH}.png')

load_dotenv()

SMARTFLOW_USERNAME: str = os.getenv('SMARTFLOW_USERNAME', '')
SMARTFLOW_PASSWORD: str = os.getenv('SMARTFLOW_PASSWORD', '')

CUHA_INSIGHTS_USERNAME: str = os.getenv('CUHA_INSIGHTS_USERNAME', '')
CUHA_INSIGHTS_PASSWORD: str = os.getenv('CUHA_INSIGHTS_PASSWORD', '')

# Debug mode - set to True to save intermediate debug files
DEBUG_MODE: bool = os.getenv('DEBUG_MODE', 'False').lower() in ('true', '1', 'yes')

if not SMARTFLOW_USERNAME or not SMARTFLOW_PASSWORD:
    raise ValueError("SmartFlow credentials not configured. Set SMARTFLOW_USERNAME and SMARTFLOW_PASSWORD environment variables.")

if not CUHA_INSIGHTS_USERNAME or not CUHA_INSIGHTS_PASSWORD:
    raise ValueError("CUHA Insights credentials not configured. Set CUHA_INSIGHTS_USERNAME and CUHA_INSIGHTS_PASSWORD environment variables.")

# Data for downloading PDFs from SmartFlow and CUHA insights
# Credentials are loaded from environment variables at the top of this file
SMARTFLOW_LOGIN_URL: str = "https://www.smartflowsheet.com/Account/Login?ReturnUrl=%2Fwhiteboard"
CUHA_INSIGHTS_LOGIN_URL: str = "https://vetapp.vet.cornell.edu/cuha-insights/login"
CUHA_INSIGHTS_URL: str = "https://vetapp.vet.cornell.edu/cuha-insights/display?id=23"

# Use search-based navigation by default (leave blank unless you have stable IDs)
SMARTFLOW_CASE_URL_TEMPLATE: str = ""

TIMEOUT_LOGIN: int = 15000        # wait for login page to load
TIMEOUT_SELECTOR: int = 5000
TIMEOUT_JAVA: int = 200           # small wait for validation
# Page selectors
SMARTFLOW_PDF_BUTTON_SELECTOR: str = "text=Anesthetic"
SMARTFLOW_EMAIL_SELECTOR: str = "input[placeholder*='email' i]"
SMARTFLOW_PASSWORD_SELECTOR: str = "input[type='password']"
SMARTFLOW_SUBMIT_SELECTOR: str = "input[type='submit']"

# Built-in search navigation helpers
SMARTFLOW_HOSPITALIZATIONS_URL: str = "https://www.smartflowsheet.com/Hospitalizations"
SMARTFLOW_SEARCH_SELECTOR: str = "input[type='search']"
SMARTFLOW_ARCHIVE_URL: str = "https://www.smartflowsheet.com/Hospitalizations"  # Archive menu routes here
SMARTFLOW_ARCHIVE_BUTTON_SELECTOR: str = "text=ARCHIVE"
SMARTFLOW_SEARCH_SUBMIT_SELECTOR: str = ""

# Whiteboard navigation (some accounts require visiting Whiteboard first)
SMARTFLOW_WHITEBOARD_URL: str = "https://www.smartflowsheet.com/whiteboard"
SMARTFLOW_WHITEBOARD_BUTTON_SELECTOR: str = "text=WHITEBOARD"
SMARTFLOW_USERMENU_SELECTOR: str = "button[aria-haspopup='true']"
SMARTFLOW_MENU_HOVER_SELECTOR: str = "text=WHITEBOARD"
SMARTFLOW_CARET_SELECTOR: str = "span:has-text('v')"
SMARTFLOW_PROFILE_ICON_SELECTOR: str = "img[alt*='user' i]"

EXCLUDED_APPT_TYPES: list[str] = ['AnSA Faculty', 'AnSA Request', 'AnSA Requests', 'AnLA Faculty', 'AnLA Request', 'AnLA Requests', 'No Anesthetist',
                                  'Anes-Planning', 'Anes-HOLD', 'Cancel-No Show Appointment']

# Date format
DATE_FORMAT: str = "%m/%d/%Y"
TIME_FORMAT: str = "%m/%d/%Y %H:%M:%S"
YEAR: str = '2026'

# Afterhours time boundaries
AFTERHOURS_START_TIME: str = "17:00"  # 5:00 PM
AFTERHOURS_END_TIME: str = "08:00"    # 8:00 AM

# Configuration constants
IMPORTED_FILE_COLUMNS: list = ['Appt Date', 'Day of the Week', 'Case Number (Patient)', 'Patient Name', 'Species', 
                               'Last Name', 'Consult Number', 'Calendar Name', 'Appt Type', 'Appt Cancelled?', 'Hospital Name', 'Appointment Reason']

# Dataset columns for the final dataset
DATASET_COLUMNS: list = ['Appt Date', 'Day of the Week', 'Case Number (Patient)', 'Patient Name', 'Species', 
                         'Last Name', 'Consult Number', 'Calendar Name', 'Appt Type', 'Appt Cancelled?', 'Hospital Name', 
                         'Appointment Reason', 'Anesthesia Duration', 'after 5pm-8am', 'scheduling info', 'extubation_time']
# List of hospitals
HOSPITAL: list = ['Companion Animal', 'Equine and Nemo Farm Animal']

WEEKDAYS_ORDER: list = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']  
MONTHS_ORDER: list = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']

# list of services
SERVICE: list[str] = ['Anes-Pain','Anes-Oncology', 'Anes-RadiationTherapy', 'Anes-ECC', 'Anes-SMR',
                      'Anes-Soft Tissue', 'Anes-Orthopedic', 'Anes-Neurology',
                      'Anes-Medicine', 'Anes-Cardiology', 'Anes-Dentistry', 'Anes-Ophthalmology', 'Anes-Research',
                      'Anes-Dermatology', 'Anes-Therio']

# Columns in Anesthesia/hours dataset
ANES_HOURS_COLUMNS: list = ['Appt Date', 'Day of the Week', 'Calendar Name', 'Appt Cancelled?',
                            'Hospital Name', 'Anesthesia Duration', 'after 5pm-8am', 'scheduling info']