# FinAI – CA Office Management System (Starter MVP)

A Flask + MySQL web application starter for one CA office with a CA administrator and team-member accounts. It includes team management, client assignment, compliance task tracking, report submission/approval, CSV export, audit logs and WhatsApp reminder integration hooks.

## Important scope notes
- This is a working **starter MVP**, not a production-certified accounting or tax filing system.
- It does not file GST/ITR/TDS returns with government portals. It tracks tasks and due dates entered by authorized staff.
- WhatsApp sending requires an official WhatsApp Business Platform account, phone number ID, access token, approved template and recipient consent. Without credentials, the system logs a failed/unconfigured attempt; it does not fake a successful send.
- The reminder template in WhatsApp Manager must have four body variables in this order: client name, task title, due date, assigned team name. Change the code if your approved template differs.
- Team reports are submitted for CA review. CSV export is available; PDF report layout and richer financial modules can be added in later phases.
- Additions such as investment analysis, portfolio valuation, risk profiling, trained ML predictions, document upload, client login and WhatsApp-to-client notifications are not implemented in this starter.
- Use fictional test data until security, access control, backups and deployment have been reviewed by the CA office.

## 1. Install prerequisites
1. Install Python 3.10+ and MySQL Server.
2. Open MySQL Command Line Client and run:

```sql
CREATE DATABASE finai_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'finai_user'@'localhost' IDENTIFIED BY 'Choose_A_Strong_Password';
GRANT ALL PRIVILEGES ON finai_db.* TO 'finai_user'@'localhost';
FLUSH PRIVILEGES;
```

3. Open this folder in VS Code. In PowerShell, run:

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If `python` is not recognized, locate Python from Windows Start menu or install it from python.org and tick **Add Python to PATH**. You can also use the full path to `python.exe`.

## 2. Configure environment
Copy `.env.example` to `.env`. Update `DATABASE_URL` with the MySQL username and password you created. Change `SECRET_KEY` to a long random value. Do not share `.env` or commit it to GitHub.

For initial local testing you may temporarily leave the MySQL URL unset and the app uses SQLite. For the CA office, configure MySQL before entering real records.

## 3. Create database tables and CA admin
In PowerShell (virtual environment active):

```powershell
$env:FLASK_APP="app.py"
flask init-db
flask create-admin
```

Choose a unique CA username and a password of at least 12 characters. There is no default admin password.

## 4. Run the application
```powershell
flask run --debug
```
Open `http://127.0.0.1:5000` in your browser and sign in with the CA admin account.

CA setup sequence:
1. Create office teams.
2. Create staff accounts and assign each staff member to a team.
3. Add client records and assign each client to a team and employee.
4. Create compliance tasks and set due dates/reminder window.
5. Staff sign in, update assigned task status and submit reports.
6. CA reviews submitted reports and approves or requests changes.

## 5. WhatsApp setup
1. Set up the official WhatsApp Business Platform / Cloud API or an authorized provider.
2. Create and get approval for a WhatsApp message template named as configured in `.env` (default `finai_compliance_reminder`). It must contain four body placeholders matching the code.
3. Add `WHATSAPP_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, template name and language to `.env`.
4. Save staff phone numbers in international format using digits only (India example: `9198XXXXXXXX`). Add CA/admin numbers to `CA_WHATSAPP_NUMBERS`, comma-separated.
5. Make sure recipients have provided the required opt-in. Do not send tax/financial secrets in reminder text.

Test the reminder command manually:
```powershell
flask send-reminders
```

To automate it on Windows, use **Task Scheduler** to run daily. Program/script: the Python executable inside `.venv\Scripts\python.exe`. Add arguments:

```text
-m flask --app app.py send-reminders
```

Start in: the FinAI project folder. Configure the task to run at a suitable daily time. Review the WhatsApp Logs page for attempts and errors. The command avoids sending a second reminder for the same task on the same day.

## 6. Security before real deployment
- Replace the secret key and use HTTPS.
- Run behind a production WSGI server; do not use Flask debug server in production.
- Restrict server/network access and configure firewall rules.
- Enable MySQL backups and test restore procedures.
- Add password reset/change, MFA, session timeout, CSRF protection, stronger audit controls and security testing before production use.
- Confirm employee permissions and data retention with the CA.
- Never put PAN, Aadhaar, bank details, passwords or client documents in WhatsApp reminder templates.

## Troubleshooting
- **`python` not recognized:** install Python with PATH enabled or use the full `python.exe` path.
- **MySQL access denied:** verify database username/password and host in `.env`.
- **No WhatsApp message:** check API token, phone number ID, template approval/language, recipient format/opt-in and Reminder Logs.
- **Staff cannot see a client:** confirm the client's team and assigned employee are correct.

## Project files
- `app.py` – routes, access checks and CLI commands
- `models.py` – database models
- `whatsapp.py` – WhatsApp template sender and logging
- `config.py` – environment configuration
- `templates/` – HTML pages
- `static/style.css` – interface styling
