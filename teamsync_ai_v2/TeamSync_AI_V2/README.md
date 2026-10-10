# TeamSync AI — Version 2: Company Accounts

Local Streamlit prototype for multi-company accounts and voluntary collaboration preferences.

## Setup

```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Create a company administrator account in **Register company**, then sign in, generate one-time invitations, and register manager/employee accounts in **Accept invitation**. Invite managers before employees if you want manager assignments. The SQLite database is created locally at `teamsync.sqlite3` and should **not** be committed to Git.

## Security and privacy

- Passwords use PBKDF2-HMAC-SHA256 with random salts; invite codes are stored as hashes and expire after 48 hours.
- Every account is associated with a company; company member lists and preferences are scoped to that company.
- Managers see only their assigned employees' *opted-in* collaboration preferences.
- This is a learning prototype, **not production-ready**. Public company registration and company selection are for development convenience.
- Never enter real HR records, private employee information, or actual performance reviews until authentication, authorization, privacy, and compliance have been independently reviewed.
- Personality preferences are voluntary and are not evidence of employee competence or performance.

## Files

- `app.py`: login, registration, invitations, role-specific dashboards
- `database.py`: SQLite schema, company isolation, password hashing, invitation handling
- `demo_analytics.py`: original independent fictional-data dashboard (run separately with `python -m streamlit run demo_analytics.py`)
- `requirements.txt`: dependencies

## Future improvements

Admin-managed company creation, company-domain verification, manager assignment UI, MFA, proper server-side session management, audit trails, and team analytics based on job-relevant KPIs.
