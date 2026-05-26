# Signal Atlas Workspace

Protected IP geolocation workspace built with FastAPI, Jinja2, MongoDB, and `uv`. The project still combines authentication, server-rendered pages, a JSON API, and persisted lookup history, but the interface is now presented as a darker operations desk with a different page hierarchy and copy.

## Stack

- Python 3.12
- FastAPI
- Jinja2
- Motor / MongoDB
- HTTPX
- PyJWT + bcrypt
- uv

## Quick start

```powershell
uv venv .venv
uv sync --all-groups
Copy-Item .env.example .env
uv run uvicorn app.main:app --reload
```

Open:

- Web UI: `http://127.0.0.1:8000/`
- Swagger UI: `http://127.0.0.1:8000/docs`

## What remains functional

- cookie-backed authentication and logout flow;
- IP lookup form with validation;
- persisted lookup history in MongoDB;
- latest-result session state;
- detailed result and history record pages;
- API routes and smoke tests for session/presenter behavior.

## Manual checks

1. Register or sign in and open the dashboard.
2. Run an IP lookup from the main form.
3. Open `/result` and at least one `/history/{record_id}` page.
4. Confirm copy/prefill actions still work in the browser.
5. Run `uv run pytest`.
