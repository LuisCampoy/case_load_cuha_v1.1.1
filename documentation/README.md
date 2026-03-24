# Case Load CUHA

Automates:
- Downloading SmartFlow PDFs
- Extracting case / anesthesia / extubation data
- Building caseload datasets and summaries
- Generating analysis outputs

## 1. Requirements
- Python 3.10+
- Git
- (Optional) Firefox or Chromium (Playwright managed)
- SmartFlow credentials

## 2. Clone
```bash
git clone https://github.com/yourusername/case_load_cuha.git
cd case_load_cuha
```

## 3. Environment Setup

### Linux / macOS
```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install --upgrade pip
pip install -e .            # editable install (reflects src/ changes immediately)
pip install -e .[dev]       # optional dev tools (pytest, linters, etc.)
python3 -m playwright install firefox
```

### Windows (PowerShell)
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e .
pip install -e .[dev]
python -m playwright install firefox
```

(Use `chromium` instead of `firefox` if desired.)

## 4. Environment Variables (.env)
Create `.env` in project root:
```
SMARTFLOW_USERNAME=your_email
SMARTFLOW_PASSWORD=your_password
TIMEZONE=America/New_York
```

Never commit `.env` (already ignored).

## 5. Data Directories
Structure (empty, tracked via `.gitkeep`):
```
data/
  files/
  pdf_files/
  output/
  plots/
  dataset_analysis/
logs/
```

## 6. Running
### Activate venv then:
```bash
python3 -m src.main
```
Or (after editable install):
```bash
case-load
```

## 7. SmartFlow PDF Download
Navigation sequence:
1. Login
2. Hover profile icon → open menu
3. Select ARCHIVE (Hospitalizations)
4. Search each case (file/custom number)
5. Open hospitalization → export “Anesthetic” → capture API URL
6. Download saved to `data/pdf_files/<case>.pdf`

Adjust selectors / URLs in:
```
src/utils/config.py
```

## 8. Dataset Creation
Key functions:
- `create_dataset(...)` combines imported CSV + PDF extracted fields.
- `create_caseload_dataset(month, hospital)` builds daily pivot with columns from `conf.SERVICE` + `total`.

## 9. Updating Dependencies
Add library to `pyproject.toml` then:
```bash
pip install -e .
```

### Why use editable installs?
- Lets you import the package (`src`) without re-installing after code changes.
- Keeps tests and scripts in sync with the latest code automatically.
- Ideal for local development; for deployment, prefer a versioned wheel.

To verify import works:
```bash
python3 -c "import src; print('src imported OK')"
```

## 10. Common Commands

| Task | Linux/macOS | Windows |
|------|-------------|---------|
| Activate venv | `source .venv/bin/activate` | `.\.venv\Scripts\Activate.ps1` |
| Deactivate | `deactivate` | `deactivate` |
| Freeze (optional) | `pip freeze > requirements.txt` | same |
| Install browsers | `python -m playwright install firefox` | same |

## 11. Logging
Change level in `src/utils/logger.py`. Use `logger.debug` for detailed diagnostics; `logger.info` for high-level progress.

## 12. Testing
```bash
pytest
```
Configured via `[tool.pytest.ini_options]` in `pyproject.toml`.

## 13. Troubleshooting
| Issue | Fix |
|-------|-----|
| Login fails | Verify `.env` values; check selectors. |
| Menu not opening | Adjust `SMARTFLOW_PROFILE_ICON_SELECTOR` or hover logic. |
| Missing service column | Update `conf.SERVICE` list; pivot auto-fills with zeros. |
| PDF wrong | Ensure search finds correct hospitalization first. |

## 14. Adding Services
Edit:
```python
# src/utils/config.py
SERVICE = ["soft tissue", "anesthesia", ...]
```
Re-run scripts; columns appear automatically.

## 15. License
MIT (adjust if needed).

## 16. Contributing
Fork → branch → PR. Keep changes small; include tests for data logic.

## 17. Security
Do not commit PDFs, logs, or credentials. Confirm `.gitignore` is effective after changes.

---
Minimal, cross-platform setup complete.
