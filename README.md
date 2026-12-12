# DUE-SOON

Personal tracker of study and career deadlines: exams, coursework, interviews and document submissions. It shows what to work on now, including the moment when it is time to start preparing. Reminders in Telegram are planned.

> **Status:** version 1.0.0: accounts, deadlines, priority zones and the web interface.
> Telegram reminders are planned.

## Team

- Murad Babayev (GitHub: XENOPHIR), group M636i. The project is done by one person.

## Features

- Deadlines with a type, priority, preparation days and status; done and cancelled ones move to the archive
- Priority zones that answer "what now?": overdue, today or tomorrow, time to start, soon, later
- Settings: time zone, morning report time, reminder hours
- Web interface: sign-in, Now (the priority zones), All deadlines (with the archive and filters),
  Deadline (add or edit one) and Settings
- Morning report and reminders in Telegram: planned. The rules for what to send and when are ready
  in `src/due_soon/core/reminders.py`; sending is not built yet

## Tech stack

Python 3.12, FastAPI, PostgreSQL, SQLAlchemy, Alembic, Docker, GitHub Actions.

## Quick start with Docker

```bash
cp .env.example .env        # then set your own POSTGRES_PASSWORD
docker compose up --build
```

Docker Compose builds the image, starts PostgreSQL, applies the database migrations with a one-off
`migrate` service and then starts the API. To build only the image: `docker build -t due-soon .`;
to stop everything: `docker compose down` (add `-v` to delete the database as well).
Then open the web app at <http://localhost:8000>, the interactive API docs at
<http://localhost:8000/docs> and the health check at <http://localhost:8000/v1/health>.

## Configuration

All settings come from environment variables. Docker Compose reads them from `.env` (see `.env.example`).

| Variable | Default | Meaning |
| --- | --- | --- |
| `APP_ENV` | `development` | `production` refuses to start without `SECRET_KEY` |
| `SECRET_KEY` | temporary random key | Signs login tokens, at least 32 random characters |
| `REGISTRATION_MODE` | `open` | `open`, `invite` (an invite code is needed) or `closed` |
| `TOKEN_LIFETIME_DAYS` | `7` | How long a sign-in lasts |
| `COOKIE_SECURE` | `true` | Send cookies over HTTPS only; `false` for local HTTP |
| `DATABASE_URL` | local PostgreSQL | Database for the API and migrations run outside Docker |
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `POSTGRES_PORT` | see `.env.example` | Database started by Docker Compose |
| `LOG_LEVEL` | `INFO` | Level of the JSON logs |
| `PORT` | `8000` | Port of the API |

## Authentication

1. **Create an account:** `POST /v1/auth/register` with `{"email": ..., "password": ...}` (8 to 128 characters).
   With `REGISTRATION_MODE=invite` also send `invite_code`. An administrator creates one with
   `docker compose exec api python -m due_soon.cli create-invite`.
2. **Sign in:** `POST /v1/auth/token` with the form fields `username` (your email) and `password`.
   The answer contains a Bearer token that is valid for 7 days.
3. **Use the token:** send `Authorization: Bearer <token>`. In the interactive docs press
   **Authorize** and enter your email and password.
4. **Sign out on every device:** `DELETE /v1/auth/token`.

```bash
curl -X POST http://localhost:8000/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email": "me@example.com", "password": "a-long-password"}'
curl -X POST http://localhost:8000/v1/auth/token -d "username=me@example.com&password=a-long-password"
curl http://localhost:8000/v1/me -H "Authorization: Bearer <access_token>"
```

The web app uses the same sign-in and keeps the token in an HttpOnly cookie. Requests that change
data with that cookie must also send the `X-CSRF-Token` header with the value of the `due_soon_csrf`
cookie. Sign-in is limited to 5 attempts per minute and registration to 5 per hour from one address.

## Web interface

Open <http://localhost:8000>, create an account and sign in. The pages:

- **Now**: the priority zones, with a button to mark a deadline done
- **All deadlines**: active deadlines or the archive, filtered by type and priority
- **Deadline**: add a deadline, or change, finish, cancel, restore or delete one
- **Settings**: time zone, morning report time, reminder hours, and signing out on every device

The pages call the same JSON API with the session cookie and the CSRF header. Over local HTTP keep
`COOKIE_SECURE=false` (as in `.env.example`); behind HTTPS set it to `true`.

## API

| Method and path | What it does |
| --- | --- |
| `GET /v1/health` | Status of the service and its database |
| `POST /v1/auth/register` | Create an account |
| `POST /v1/auth/token` | Sign in |
| `DELETE /v1/auth/token` | Sign out on every device |
| `GET /v1/me` | The signed-in user and their settings |
| `PATCH /v1/me` | Change the time zone, morning report time and reminder hours |
| `GET /v1/agenda` | What to work on now: active deadlines in five priority zones |
| `GET /v1/deadlines` | List deadlines: `view=active` (default) or `archive`, filters `type` and `priority`, `limit` and `offset` |
| `POST /v1/deadlines` | Add a deadline |
| `GET /v1/deadlines/{id}` | Show one deadline |
| `PATCH /v1/deadlines/{id}` | Change a deadline, or mark it done or cancelled |
| `DELETE /v1/deadlines/{id}` | Delete a deadline (it stays in the database) |

Each user sees and changes only their own deadlines. A new deadline needs a title, a type (`exam`, `independent_work`, `interview`, `documents` or `other`) and a due date:

```bash
curl -X POST http://localhost:8000/v1/deadlines \
  -H "Authorization: Bearer <access_token>" -H "Content-Type: application/json" \
  -d '{"title": "Databases exam", "type": "exam", "due_date": "2027-01-20"}'
```

Without `due_time` it is due at 23:59 in your time zone (Asia/Baku by default). Without `priority` and `prep_days` the type decides: exam and documents high and 7 days, interview high and 3, independent work medium and 3, other low and 1. The answer includes `start_on`, the day to start preparing.

`GET /v1/agenda` puts every active deadline into the first zone that matches: **overdue**; **today or tomorrow** (a low-priority deadline due tomorrow goes to *soon*); **time to start** (the preparation days have begun); **soon** (preparation starts within 7 days); **later**. Inside a zone the order is priority, then due date.

Every error has the same shape: `{"error": {"code": "...", "message": "...", "details": [...]}}`.
The OpenAPI description is in [docs/openapi.json](docs/openapi.json). After changing the API,
regenerate it with `python -m due_soon.cli export-openapi`; a test checks that it is up to date.

## Local development

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
pip install --no-deps -e .
pytest
ruff check . && ruff format --check .
```

### Tests and the database

Database tests need an empty PostgreSQL database whose name ends in `_test`; without one they are skipped.
With the Docker stack running, create it once and point the tests at it:

```bash
docker compose exec db createdb -U due_soon due_soon_test
export TEST_DATABASE_URL=postgresql+psycopg://due_soon:<password>@localhost:5432/due_soon_test
pytest
```

In PowerShell, set the variable with `$env:TEST_DATABASE_URL = "..."`.

### Migrations

```bash
alembic upgrade head                                     # apply migrations to DATABASE_URL
alembic revision --autogenerate -m "describe the change"  # after editing src/due_soon/db/models.py
```

## Documents

- [OpenAPI description](docs/openapi.json)
- [Security notes](docs/SECURITY.md)
- [Service level objectives](docs/SLO.md)
- [Dependency scan](docs/DEPENDENCY-SCAN.md)
- [Changelog](docs/CHANGELOG.md)

## Project structure

```text
src/due_soon/   application code: API routes, web pages, settings, security, database models,
                admin commands
migrations/     database migrations (Alembic)
tests/          automated tests
docs/           OpenAPI description, security notes, SLOs, dependency scan, changelog
.github/        CI pipeline and pull request template
```

