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
cp .env.example .env
docker compose up --build
```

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

## Project structure

```text
src/due_soon/   application code
tests/          automated tests
docs/           changelog and project documents
.github/        CI pipeline and pull request template
```

## Author

Murad Babayev (XENOPHIR)
