# File Integrity Verification System

A complete college project built with **Python 3, Streamlit, SHA-256, Pandas, and JSON/CSV storage**. It records cryptographic fingerprints of files, detects modifications, identifies missing or newly added files, preserves a full scan history, and exports professional CSV reports.

## Features

- Dark-blue professional dashboard with live metrics
- Multi-file upload and bundled sample files
- Real SHA-256 hashing (no hardcoded results)
- Baseline creation with explicit confirmation
- Verification statuses: UNMODIFIED, MODIFIED, NEW FILE, MISSING FILE
- Change documentation with Expected / Unexpected classification and remarks
- Persistent scan history in `data/history.json`
- Downloadable CSV baseline, scan, and history reports
- Modular code, exception-safe JSON storage, and atomic writes

## Project structure

```
File-Integrity-Verification/
├── app.py
├── requirements.txt
├── README.md
├── .streamlit/
│   └── config.toml
├── modules/
│   ├── hashing.py
│   ├── verification.py
│   ├── database.py
│   └── reports.py
├── data/
│   ├── baseline.json
│   └── history.json
├── reports/
└── sample_files/
    ├── sample1.txt
    └── sample2.txt
```

## Requirements

- Windows 10/11 (also works on macOS/Linux)
- Python 3.9 or newer
- VS Code (recommended)
- Internet access for the one-time dependency installation

## Installation on Windows (VS Code)

1. Extract `File_Integrity_Verification_Project.zip`.
2. Open the extracted `File-Integrity-Verification` folder in VS Code.
3. Open **Terminal → New Terminal**.
4. Create a virtual environment:

```bat
python -m venv venv
venv\Scripts\activate
```

5. Install dependencies:

```bat
pip install -r requirements.txt
```

6. Launch the application:

```bat
streamlit run app.py
```

7. The browser opens at `http://localhost:8501`. If it does not, open that URL manually.

### PowerShell alternative

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

If PowerShell blocks activation, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

## How to use

1. Open **Hash Generator**.
2. Click **Load sample files** (or upload your own).
3. Review the SHA-256 values.
4. Tick the confirmation box and click **Save as new baseline**.
5. Open **Integrity Verification** and click **Run verification**.
6. The unchanged samples appear as **UNMODIFIED**.
7. To test change detection, edit `sample_files/sample1.txt` in VS Code, save it, then load the samples again and run verification. It appears as **MODIFIED** with old and new hashes.
8. Open **Change History** to classify the change as Expected or Unexpected and add remarks.
9. Open **Reports** to download CSV files.

> The baseline is never overwritten during verification. It is replaced only when you explicitly confirm a new baseline in the Hash Generator.

## Data storage

- `data/baseline.json` stores filename, SHA-256 hash, size, modification timestamp, and baseline timestamp.
- `data/history.json` stores every scan with old hash, new hash, status, classification, and remarks.
- `reports/` is available for saving exported reports.

The included baseline already contains the real hashes of the two sample files, so you can run a verification immediately.

## Troubleshooting

- **`streamlit` is not recognized:** activate the virtual environment and run `python -m streamlit run app.py`.
- **Port already in use:** run `streamlit run app.py --server.port 8502`.
- **Blank page or stale UI:** press `Ctrl + C`, then start Streamlit again.
- **Permission errors:** avoid running from a protected folder such as `C:\Windows`; use your Documents folder.

## Academic note

This project performs real cryptographic hashing with Python's `hashlib`. It does not simulate or hardcode verification results. It is suitable for a college demonstration of file integrity, hash comparison, and change auditing.
