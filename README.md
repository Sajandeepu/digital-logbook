# Digital Logbook

Simple Flask app for tamper-evident log entries with optional file attachments.

Prerequisites
- Python 3.8+

Setup

1. Create and activate a virtual environment (Windows PowerShell):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Install dependencies:

```powershell
pip install -r requirements.txt
```

3. Run the app:

```powershell
python app.py
```

4. Open http://127.0.0.1:5000 in your browser.

Notes
- The SQLite database file `logbook.db` and the `uploads/` folder are created automatically.
- To avoid committing runtime files, a `.gitignore` is included.
