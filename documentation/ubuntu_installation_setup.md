# Ubuntu Installation & Setup Guide
## Case Load Dataset Automation

This guide walks you through setting up the anesthesia case load automation program on an Ubuntu/Linux machine.

---

## Prerequisites

### 1. Update System Packages
```bash
sudo apt update
sudo apt upgrade -y
```

### 2. Install Python 3.12+

Ubuntu 22.04 LTS and later typically include Python 3.10+. Check your version:
```bash
python3 --version
```

**If Python 3.12+ is not installed:**
```bash
sudo apt install software-properties-common -y
sudo add-apt-repository ppa:deadsnakes/ppa -y
sudo apt update
sudo apt install python3.12 python3.12-venv python3.12-dev -y
```

### 3. Install pip (Python Package Manager)
```bash
sudo apt install python3-pip -y
```

### 4. Install Git (if not already installed)
```bash
sudo apt install git -y
```

### 5. Install System Dependencies for Playwright
```bash
sudo apt install -y \
    libnss3 \
    libnspr4 \
    libatk1.0-0 \
    libatk-bridge2.0-0 \
    libcups2 \
    libdrm2 \
    libdbus-1-3 \
    libxkbcommon0 \
    libatspi2.0-0 \
    libxcomposite1 \
    libxdamage1 \
    libxfixes3 \
    libxrandr2 \
    libgbm1 \
    libpango-1.0-0 \
    libcairo2 \
    libasound2
```

---

## Installation Steps

### Step 1: Download/Clone the Project

**Option A - Using Git:**
```bash
cd ~/Documents
git clone <repository-url> case_load_cuha
cd case_load_cuha
```

**Option B - Manual Download:**
```bash
cd ~/Documents
# Extract downloaded ZIP file
unzip case_load_cuha.zip
cd case_load_cuha
```

### Step 2: Create Virtual Environment

```bash
python3 -m venv .venv
```

This creates a `.venv` folder containing an isolated Python environment.

**Alternative (if using Python 3.12 specifically):**
```bash
python3.12 -m venv .venv
```

### Step 3: Activate Virtual Environment

```bash
source .venv/bin/activate
```

Your terminal prompt should now show `(.venv)` at the beginning.

**Note:** You must activate the virtual environment every time you open a new terminal to run the program.

**To deactivate later:**
```bash
deactivate
```

### Step 4: Install Python Dependencies

```bash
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

```bash
pip install -e .
```

To verify:

```bash
python -c "import src; print('src imported OK')"
```

### Step 5: Install Playwright Browsers

```bash
python -m playwright install firefox
```

This downloads the Firefox browser binaries needed for SmartFlow automation (~100 MB).

**If you encounter permission issues:**
```bash
python -m playwright install --force firefox
```

**Optional:** Install Chromium as backup:
```bash
python -m playwright install chromium
```

**Install system dependencies for Playwright (if not done earlier):**
```bash
python -m playwright install-deps firefox
```

---

## Configuration

### Step 6: Update .env File

Edit .env with your credentials:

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
```bash
mkdir -p data/files data/pdf_files data/output
```

### Step 8: Add Initial CSV Data

Place your `anesthesia_appointments.csv` file in:
```bash
cp /path/to/anesthesia_appointments.csv data/files/
```

Or verify it's in place:
```bash
ls -l data/files/anesthesia_appointments.csv
```

---

## Running the Program

### First Run (Initialize Dataset)

```bash
source .venv/bin/activate
python run.py
```

On first run, the program will:
1. Create `dataset.csv` in `data/output/`
2. Process any new cases from your CSV
3. Download PDFs from SmartFlow
4. Extract anesthetic times and populate dataset

### Daily Automated Runs

**Option A - Manual Execution:**
```bash
cd ~/Documents/case_load_cuha
source .venv/bin/activate
python run.py
```

**Option B - Cron Job (Automated Daily Runs):**

1. Open crontab editor:
```bash
crontab -e
```

2. Add the following line to run daily at 8:00 AM:
```cron
0 8 * * * cd /home/yourusername/Documents/case_load_cuha && /home/yourusername/Documents/case_load_cuha/.venv/bin/python entry_point.py >> /home/yourusername/Documents/case_load_cuha/logs/cron.log 2>&1
```

**Replace `yourusername` with your actual username!**

3. Create logs directory:
```bash
mkdir -p ~/Documents/case_load_cuha/logs
```

4. Save and exit (in nano: `Ctrl+O`, `Enter`, `Ctrl+X`)

5. Verify cron job is scheduled:
```bash
crontab -l
```

**Option C - Systemd Timer (Alternative to Cron):**

1. Create service file:
```bash
sudo nano /etc/systemd/system/case-load-update.service
```

Content:
```ini
[Unit]
Description=Case Load Dataset Update
After=network.target

[Service]
Type=oneshot
User=yourusername
WorkingDirectory=/home/yourusername/Documents/case_load_cuha
ExecStart=/home/yourusername/Documents/case_load_cuha/.venv/bin/python entry_point.py
StandardOutput=append:/home/yourusername/Documents/case_load_cuha/logs/systemd.log
StandardError=append:/home/yourusername/Documents/case_load_cuha/logs/systemd.log

[Install]
WantedBy=multi-user.target
```

2. Create timer file:
```bash
sudo nano /etc/systemd/system/case-load-update.timer
```

Content:
```ini
[Unit]
Description=Run Case Load Update Daily
Requires=case-load-update.service

[Timer]
OnCalendar=daily
OnCalendar=*-*-* 08:00:00
Persistent=true

[Install]
WantedBy=timers.target
```

3. Enable and start:
```bash
sudo systemctl daemon-reload
sudo systemctl enable case-load-update.timer
sudo systemctl start case-load-update.timer
```

4. Check status:
```bash
systemctl status case-load-update.timer
```

---

## Troubleshooting

### Issue: "python3: command not found"
**Solution:** Install Python:
```bash
sudo apt install python3 python3-pip python3-venv
```

### Issue: "No module named 'playwright'"
**Solution:** Activate virtual environment and install dependencies:
```bash
source .venv/bin/activate
pip install -r requirements.txt
```

### Issue: Browser launch fails with "Executable doesn't exist"
**Solution:** Reinstall Playwright browsers:
```bash
python -m playwright install firefox
python -m playwright install-deps firefox
```

### Issue: Permission denied errors
**Solution:** Ensure proper ownership:
```bash
sudo chown -R $USER:$USER ~/Documents/case_load_cuha
chmod -R u+rwX ~/Documents/case_load_cuha
```

### Issue: "ImportError: libXXX.so.X: cannot open shared object file"
**Solution:** Install missing system libraries:
```bash
sudo apt install -y libnss3 libatk1.0-0 libatk-bridge2.0-0 libcups2 libdrm2 libxkbcommon0 libxcomposite1 libxdamage1 libxrandr2 libgbm1 libpango-1.0-0 libcairo2
```

### Issue: SmartFlow login timeout
**Solutions:**
- Check internet connection
- Verify credentials in `src/utils/config.py`
- Increase timeout in config: `TIMEOUT_LOGGIN = 60000` (60 seconds)
- Run with visible browser: Change `headless=False` in `connection_helper.py` line ~331

### Issue: PDF not downloaded
**Solutions:**
- Check `data/pdf_files/` for downloaded files:
  ```bash
  ls -lh data/pdf_files/
  ```
- Verify case number exists in SmartFlow
- Check console output for specific error messages
- Ensure sufficient disk space:
  ```bash
  df -h
  ```

### Issue: "ModuleNotFoundError: No module named 'src'"
**Solution:** Ensure you're running from the project root directory:
```bash
cd ~/Documents/case_load_cuha
source .venv/bin/activate
python entry_point.py
```

### Issue: Display not available (headless server)
**Solution:** Set headless mode to True in `src/connection_helper.py`:
```python
browser_obj = engine.launch(headless=True)
```

Or install virtual display:
```bash
sudo apt install xvfb
xvfb-run python entry_point.py
```

---

## Updating the Program

### Update Python Dependencies
```bash
source .venv/bin/activate
pip install --upgrade -r requirements.txt
```

### Update Playwright Browsers
```bash
python -m playwright install --force firefox
```

### Pull Latest Code (if using Git)
```bash
git pull origin main
```

### Update System Packages
```bash
sudo apt update
sudo apt upgrade
```

---

## File Permissions & Security

### Set Proper Permissions
```bash
# Restrict config file (contains credentials)
chmod 600 src/utils/config.py

# Ensure scripts are not executable (Python modules)
find . -name "*.py" -type f -exec chmod 644 {} \;

# Make entry point executable (optional)
chmod +x entry_point.py
```

### Environment Variables (Recommended for Production)
Instead of hardcoding credentials, use environment variables:

1. Create `.env` file (don't commit this!):
```bash
nano .env
```

Content:
```
SMARTFLOW_USERNAME=your-email@cornell.edu
SMARTFLOW_PASSWORD=your-password
```

2. Install python-dotenv:
```bash
pip install python-dotenv
```

3. Modify `src/utils/config.py`:
```python
from dotenv import load_dotenv
import os

load_dotenv()

SMARTFLOW_USERNAME = os.getenv('SMARTFLOW_USERNAME', 'default@email.com')
SMARTFLOW_PASSWORD = os.getenv('SMARTFLOW_PASSWORD', 'default_password')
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
├── logs/                       # Cron/systemd logs (optional)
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
├── ubuntu_installation_setup.md   # This file
└── windows_installation_setup.md  # Windows guide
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

## Monitoring & Logs

### View Cron Logs
```bash
tail -f ~/Documents/case_load_cuha/logs/cron.log
```

### View Systemd Logs
```bash
journalctl -u case-load-update.service -f
```

### Check Disk Usage
```bash
du -sh ~/Documents/case_load_cuha
du -sh ~/Documents/case_load_cuha/data/pdf_files
```

### Monitor Running Process
```bash
ps aux | grep python
```

---

## Support

For issues or questions:
1. Check console output for error messages
2. Review `logic.md` for program workflow details
3. Verify all prerequisites are installed
4. Ensure SmartFlow credentials are correct
5. Check that CSV file format matches expected structure
6. Review log files in `logs/` directory

---

## System Requirements

- **OS:** Ubuntu 20.04 LTS or later (or Debian-based distributions)
- **Python:** 3.12+
- **RAM:** 4 GB minimum (8 GB recommended)
- **Disk Space:** 1 GB for dependencies + space for PDFs
- **Internet:** Required for SmartFlow access and downloads
- **Display:** Not required if running headless (server)

---

## Quick Reference Commands

```bash
# Activate environment
source .venv/bin/activate

# Run program
python entry_point.py

# Check Python version
python --version

# List installed packages
pip list

# View cron jobs
crontab -l

# Check systemd timer status
systemctl status case-load-update.timer

# View logs (last 50 lines)
tail -n 50 logs/cron.log
```
