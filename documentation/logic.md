# Case Load Dataset Automation - Logic Overview

## Purpose
Automated daily pipeline to track anesthesia case load by:
- Importing new appointment data from Cornell database (CSV)
- Downloading anesthetic records (PDFs) from SmartFlow
- Extracting anesthetic and extubation times from PDFs
- Merging data into a cumulative dataset
- Computing anesthetic duration and after-hours flags

---

## Daily Workflow

### 1. **Initialization & Directory Setup**
- Ensure required directories exist:
  - `data/files/` - CSV imports
  - `data/pdf_files/` - Downloaded anesthetic PDFs
  - `data/output/` - Final dataset storage
- Check for existing `dataset.csv` in `data/output/`
  - If missing, initialize with predefined columns

### 2. **Daily Update Check**
- Read last entry date from `dataset.csv`
- Compare with current date
- If same day → skip update
- If new day → proceed with update

### 3. **Import New Appointments**
**Module:** `src/connection_helper.py::connect_cornell()`
- Load CSV from `data/files/anesthesia_appointments.csv`
- Skip first 3 header rows
- Returns DataFrame with appointment data (Appt Date, Patient Name, Consult Number, etc.)

### 4. **Identify New Cases**
**Module:** `src/file_helper.py::get_new_case_numbers()`
- Compare imported consult numbers against existing dataset
- Return list of new consult numbers not yet in dataset

### 5. **Download Anesthetic PDFs from SmartFlow**
**Module:** `src/connection_helper.py::get_pdfs()`
- Uses **Playwright** (Firefox) to automate browser interactions
- **Login sequence:**
  - Navigate to SmartFlow login page
  - Fill credentials (from config)
  - Submit and wait for authentication
- **For each new consult number:**
  - Navigate to case page (via search or direct URL)
  - Open row dropdown menu (`.search-download-reports` trigger)
  - Scrape anesthetic PDF API URL from dropdown anchor
  - Download PDF via authenticated `requests.Session` using transferred cookies
  - Save as `{consult_number}.pdf` in `data/pdf_files/`
- **Fallback strategies:**
  - If URL scraping fails → intercept network request
  - If interception fails → use Playwright's `expect_download()` and click export

### 6. **Extract Data from PDFs**
**Module:** `src/pdf_helper.py::extract_case_info_pdf()`
- For each consult number:
  - Search all PDFs in `data/pdf_files/` to find matching consult number
  - **Extract from Page 1:**
    - Custom case number (6-digit, regex: `Custom[:\s]*(\d{6})`)
  - **Extract from Page 3:**
    - Anesthetic time (format: `HH:MM:SS` from table cell containing "anesthetic" + "time")
    - Extubation time (format: `HH:MM` or full datetime from table cell containing "extubation")
- Returns DataFrame: `['case_number', 'anesthetic_time', 'extubation_time']`

### 7. **Create Enriched Dataset**
**Module:** `src/dataset_helper.py::create_dataset()`
- Filter imported appointments to only new case numbers
- Merge with PDF extraction data on consult number
- **Compute additional fields:**
  - **Anesthetic Duration:** Time difference between anesthetic and extubation times
  - **After-Hours Flag:** Check if extubation occurred between 5 PM - 8 AM or on weekends
- Standardize column names and order

### 8. **Update Master Dataset**
**Module:** `src/csv_helper.py::CSV.add_entry()`
- Append new rows to `data/output/dataset.csv`
- Preserve existing data

---

## Key Technologies

- **Pandas:** CSV manipulation, DataFrame operations, date/time parsing
- **Playwright:** Browser automation for SmartFlow login and navigation
- **pdfplumber:** PDF table extraction and text parsing
- **requests:** Authenticated HTTP downloads using session cookies
- **Regex:** Time pattern extraction, consult number validation

---

## Configuration
**File:** `src/utils/config.py`
- SmartFlow credentials and URLs
- Timeout values for Playwright operations
- CSS selectors for login/navigation/export elements
- File paths for all data directories

---

## Error Handling

- **Missing PDFs:** If consult number not found in any PDF, uses consult number as fallback case number
- **Login failures:** Attempts multiple selector strategies for email/password/submit buttons
- **Navigation failures:** Tries direct URL → config function → search-based navigation
- **Export failures:** Scrape URL → intercept request → fallback browser download
- **Invalid times:** `is_afterhours()` safely handles `None`, `NaN`, and malformed time strings

---

## Entry Point
**Run:** `python3 run.py`  
**Main module:** `src/main.py::main()`

---

## Setup Requirements
```bash
# Install Playwright browsers
python3 -m playwright install firefox

# Activate virtual environment
source .venv/bin/activate
```
