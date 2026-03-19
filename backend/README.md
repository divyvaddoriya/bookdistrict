# BOOKDISTRICT Backend

Initial FastAPI backend for the actor and approval model defined in [agents.md](../agents.md).

## Stack

- FastAPI
- PostgreSQL for persistence
- Signed bearer tokens via stdlib HMAC
- OTP and approval flows in the API layer
- SMTP email delivery for OTPs

Production note:

- This scaffold now targets PostgreSQL directly through `psycopg`.
- Email OTP delivery uses Python's stdlib `smtplib`, configured through environment variables.
- `bcrypt`, `redis`, `psycopg`, and `uvicorn` are listed in `requirements.txt`.

## Implemented Routes

- `GET /health`
- `POST /auth/send-otp`
- `POST /auth/verify-otp`
- `POST /auth/register`
- `POST /auth/login`
- `GET /auth/me`
- `GET /admin/pending-users`
- `POST /admin/approve-user`
- `POST /admin/reject-user`
- `POST /host/event`
- `POST /multiplex/create`

## Local Run

1. Copy `.env.example` to `.env` and adjust values.
2. Make sure PostgreSQL is running and the target database exists.
3. Add valid SMTP credentials if you want real email OTP delivery.
4. Install dependencies into a virtual environment.
5. Run:

```bash
uvicorn app.main:app --app-dir backend --reload
```

## Default Approval Behavior

- `USER` and `ADMIN` are active immediately.
- `HOST` and `MULTIPLEX_OWNER` are created with `PENDING`.
- Admin approval is required before host or multiplex mutation routes succeed.

## OTP Email Delivery

- `POST /auth/send-otp` now expects `identifier` to be an email address.
- If `OTP_EMAIL_ENABLED=true` and SMTP is configured, the OTP is sent by email.
- If `EXPOSE_TEST_OTPS=true`, the OTP is also returned in the API response for development/testing.
- For production, set `EXPOSE_TEST_OTPS=false`.

## Smoke Test

Run from the repo root:

```bash
$env:PYTHONPATH="backend"
.\.venv\Scripts\python.exe backend\scripts\smoke_test.py
```

The smoke test expects `psycopg` to be installed and a PostgreSQL database to be reachable.
