# Document Expiry Reminder System — Local Version

This version is for local use only. It has dashboard expiry alerts and does not send email or require email credentials.

## Windows Command Prompt setup

Open Command Prompt inside this folder and run:

```cmd
python -m venv .venv
.venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5000 in your browser.

The `documents.db` database is created automatically the first time the app runs.

## Features
- Add, edit, delete, search and filter documents
- Dashboard counts for total, valid, expiring soon and expired documents
- Expiry status calculated automatically from today's date
- Local SQLite storage
- Responsive Bootstrap interface
- No SMTP, `.env` file, email password or email configuration required

## Project structure

```text
document_expiry_reminder_local/
├── app.py
├── requirements.txt
├── README.md
├── documents.db       # created automatically
├── templates/
│   ├── base.html
│   ├── dashboard.html
│   └── document_form.html
└── static/
    └── css/
        └── style.css
```

## Notes
This is a local learning/demo application. It does not include login or role-based access. Do not store confidential documents or expose the development server to the internet. Bootstrap is loaded from a CDN, so the styling needs an internet connection.
