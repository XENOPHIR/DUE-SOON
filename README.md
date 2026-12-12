# DUE-SOON

Personal tracker of study and career deadlines: exams, coursework, interviews and document submissions. It shows what to work on now and sends reminders to Telegram, including the moment when it is time to start preparing.

> **Status:** in development, version 0.1 in progress.

## Planned features

- Deadlines with a type, priority, preparation days, status and checklist
- Priority zones: overdue, today or tomorrow, time to start, soon, later
- Morning report and reminders in Telegram
- Simple web interface

## Tech stack

Python 3.12, FastAPI, PostgreSQL, SQLAlchemy, Alembic, Docker, GitHub Actions.

## Quick start with Docker

```bash
cp .env.example .env        # then set your own POSTGRES_PASSWORD
docker compose up --build
```

Docker Compose starts PostgreSQL, applies the database migrations with a one-off `migrate` service and then starts the API.
Then open <http://localhost:8000/v1/health> and the interactive API docs at <http://localhost:8000/docs>.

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

## Project structure

```text
src/due_soon/   application code: api, core settings and logging, db models and sessions
migrations/     database migrations (Alembic)
tests/          automated tests
docs/           changelog and project documents
.github/        CI pipeline and pull request template
```

## Author

Murad Babayev (XENOPHIR)
