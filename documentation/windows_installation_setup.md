# Windows Installation & Setup Guide
## Case Load Dataset Automation

This guide walks you through setting up the anesthesia case load automation program on a Windows machine.

---

## Prerequisites

### 1. Install Python 3.12+
1. Download Python from [python.org](https://www.python.org/downloads/)
2. **During installation:**
   - ✅ Check "Add Python to PATH"
   - ✅ Check "Install pip"
   - Choose "Install Now" or customize install location
3. Verify installation:
   ```cmd
   python --version
   ```
   Should show `Python 3.12.x` or higher

### 2. Install Git (Optional but Recommended)
1. Download from [git-scm.com](https://git-scm.com/download/win)
2. Install with default settings
3. Verify:
   ```cmd
   git --version
   ```

---

## Installation Steps

### Step 1: Download/Clone the Project

**Option A - Using Git:**
```cmd
cd C:\Users\YourUsername\Documents
git clone <repository-url> case_load_cuha
cd case_load_cuha
```

**Option B - Manual Download:**
1. Download project ZIP file
2. Extract to `C:\Users\YourUsername\Documents\case_load_cuha`
3. Open Command Prompt and navigate:
   ```cmd
   cd C:\Users\YourUsername\Documents\case_load_cuha
   ```

### Step 2: Create Virtual Environment

```cmd
python -m venv .venv
```

This creates a `.venv` folder containing an isolated Python environment.

### Step 3: Activate Virtual Environment

```cmd
.venv\Scripts\activate
```

Your command prompt should now show `(.venv)` at the beginning.

**Note:** You must activate the virtual environment every time you open a new terminal to run the program.

### Step 4: Install Python Dependencies

```cmd
pip install --upgrade pip
pip install -r requirements.txt
```

This installs all required packages:
- `pandas` - Data manipulation
- `pdfplumber` - PDF extraction
- `playwright` - Browser automation
- `requests` - HTTP downloads
- `matplotlib`, `seaborn` - Data visualization
- And other dependencies

### Step 4.1: Install the project in editable mode

Editable mode lets you import the `src` package and immediately reflect changes during development without reinstalling.

```cmd
pip install -e .
```

To verify:

```cmd
python -c "import src; print('src imported OK')"
```

### Step 5: Install Playwright Browsers

```cmd
python -m playwright install firefox
```

This downloads the Firefox browser binaries needed for SmartFlow automation (~100 MB).

**Optional:** Install Chromium as backup:
```cmd
python -m playwright install chromium
```

---

## Configuration

### Step 6: Update Config File

Edit `src/utils/config.py` with your credentials:

```python
# SmartFlow credentials
SMARTFLOW_USERNAME: str = "your-email@cornell.edu"
SMARTFLOW_PASSWORD: str = "your-password"
```

⚠️ **Security Note:** Never commit credentials to version control. Consider using environment variables for production.

### Step 7: Set Up Data Directories

The program automatically creates required directories on first run:
- `data/files/` - CSV imports
- `data/pdf_files/` - Downloaded PDFs
- `data/output/` - Final datasets

**Manual setup (optional):**
```cmd
mkdir data\files data\pdf_files data\output
```

### Step 8: Add Initial CSV Data

Place your `anesthesia_appointments_xxxx.xlsx` file in:
```
data/files
```

---

## Running the Program

### First Run (Initialize Dataset)

```cmd
python run.py
```

On first run, the program will:
1. Create `dataset.csv` in `data/output/`
2. Process any new cases from your CSV
3. Download PDFs from SmartFlow
4. Extract anesthetic times and populate dataset

### Daily Automated Runs

**Option A - Manual Execution:**
```cmd
.venv\Scripts\activate
python run.py
```

**Option B - Windows Task Scheduler (Automated):**

1. Open **Task Scheduler** (search in Start menu)
2. Click **Create Basic Task**
3. **Name:** "Case Load Update"
4. **Trigger:** Daily at desired time (e.g., 8:00 AM)
5. **Action:** Start a program
   - **Program/script:** `C:\Users\YourUsername\Documents\case_load_cuha\.venv\Scripts\python.exe`
   - **Add arguments:** `run.py`
   - **Start in:** `C:\Users\YourUsername\Documents\case_load_cuha`
6. **Finish** and test by right-clicking the task → Run

---

## Troubleshooting

### Issue: "Python is not recognized..."
**Solution:** Python not added to PATH. Reinstall Python with "Add Python to PATH" checked.

### Issue: "playwright: command not found"
**Solution:** Virtual environment not activated. Run:
```cmd
.venv\Scripts\activate
```

### Issue: Browser launch fails
**Solution:** Reinstall Playwright browsers:
```cmd
python -m playwright install --force firefox
```

### Issue: "ModuleNotFoundError"
**Solution:** Install dependencies:
```cmd
pip install -r requirements.txt
```

### Issue: SmartFlow login timeout
**Solutions:**
- Check internet connection
- Verify credentials in `src/utils/config.py`
- Increase timeout in config: `TIMEOUT_LOGGIN = 60000` (60 seconds)
- Run with visible browser: Change `headless=False` in `connection_helper.py` line ~331

### Issue: PDF not downloaded
**Solutions:**
- Check `data/pdf_files/` for downloaded files
- Verify case number exists in SmartFlow
- Check console output for specific error messages
- Ensure sufficient disk space

### Issue: Permission errors on data directories
**Solution:** Run Command Prompt as Administrator or adjust folder permissions:
1. Right-click `case_load_cuha` folder → Properties
2. Security tab → Edit → Add "Full control" for your user

---

## Updating the Program

### Update Python Dependencies
```cmd
.venv\Scripts\activate
pip install --upgrade -r requirements.txt
```

### Update Playwright Browsers
```cmd
python -m playwright install --force firefox
```

### Pull Latest Code (if using Git)
```cmd
git pull origin main
```

---

## File Structure Reference

```
case_load_cuha/
├── .venv/                      # Virtual environment (created during setup)
├── data/
│   ├── files/                  # Input CSV files
│   │   └── anesthesia_appointments.csv
│   ├── pdf_files/              # Downloaded anesthetic PDFs
│   └── output/                 # Final datasets
│       └── dataset.csv
├── src/
│   ├── connection_helper.py    # SmartFlow automation
│   ├── csv_helper.py           # CSV operations
│   ├── dataset_helper.py       # Data enrichment
│   ├── file_helper.py          # File utilities
│   ├── pdf_helper.py           # PDF extraction
│   ├── main.py                 # Main workflow
│   └── utils/
│       └── config.py           # Configuration settings
├── entry_point.py              # Program entry point
├── requirements.txt            # Python dependencies
├── logic.md                    # Program documentation
└── windows_installation_setup.md  # This file
```

---

## Daily Workflow Summary

1. Program checks if dataset needs updating (new day)
2. Imports new appointments from CSV
3. Identifies new consult numbers
4. Logs into SmartFlow via Firefox browser
5. Downloads anesthetic PDFs for new cases
6. Extracts times from PDFs (anesthetic start, extubation)
7. Calculates duration and after-hours flags
8. Appends new data to `dataset.csv`

---

## Support

For issues or questions:
1. Check console output for error messages
2. Review `logic.md` for program workflow details
3. Verify all prerequisites are installed
4. Ensure SmartFlow credentials are correct
5. Check that CSV file format matches expected structure

---

## System Requirements

- **OS:** Windows 10 or later
- **Python:** 3.12+
- **RAM:** 4 GB minimum (8 GB recommended)
- **Disk Space:** 500 MB for dependencies + space for PDFs
- **Internet:** Required for SmartFlow access and downloads
