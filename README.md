# Tomato Live

Starter backend for the Tomato Live order dispatch and live tracking project.

## Requirements
- Python 3.11 or newer
- VS Code

## Windows setup
```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs.

## Current starter features
- FastAPI application and health endpoint
- SQLite development database
- Order creation with Idempotency-Key
- Order lookup
- Basic legal order status transitions
- Initial pytest health test

## Not implemented yet
Authentication and roles, PostgreSQL/Redis, async dispatch worker, rider locations,
offers and acceptance, SSE tracking, payment webhook, AI support, and evaluation actors.
These will be added in subsequent steps. Do not deploy this starter as a finished submission.
