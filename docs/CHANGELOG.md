# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [1.0.1] - 2026-12-12

### Changed

- README: a shorter author line.

## [1.0.0] - 2026-12-12

Ready for the course submission: documents and SLO measurement.

### Added

- Security notes (`docs/SECURITY.md`): the main risks and the measures against them.
- Service level objectives (`docs/SLO.md`): 99.5 % availability and 300 ms latency for 95 % of API requests, checked from the JSON logs with `python -m due_soon.cli slo-report`.
- Dependency scan report (`docs/DEPENDENCY-SCAN.md`): pip-audit results and how findings are handled.
- README: the team and group, the documents, and how to build and stop the containers.

## [0.2.0] - 2026-12-12

Priority zones, settings and the web interface.

### Added

- `GET /v1/agenda`: active deadlines in five priority zones (overdue, today or tomorrow, time to start, soon, later), sorted by priority and due date.
- `PATCH /v1/me` to change the time zone, the morning report time and the reminder hours; `GET /v1/me` shows them.
- Reminder rules for the coming Telegram reminders: morning report, day before, due day and hours before. Sending is not built yet.
- Web interface: sign-in page and four pages (Now with the priority zones, All deadlines with the archive and filters, Deadline to add or edit one, Settings). It uses the JSON API with the session cookie and the CSRF header.
- Security headers on every response: Content-Security-Policy (except the API docs page), X-Frame-Options, X-Content-Type-Options and Referrer-Policy.

## [0.1.0] - 2026-12-12

First version: accounts and deadlines through the API.

### Added

- Project structure with settings read from environment variables.
- Structured JSON logs with the method, path, status and duration of every request.
- `GET /v1/health` endpoint and the OpenAPI description at `/v1/openapi.json`. The health check also queries the database and answers 503 when it is unavailable.
- PostgreSQL database with `users` and `deadlines` tables, managed by Alembic migrations.
- Accounts: `POST /v1/auth/register`, sign-in with `POST /v1/auth/token` (a Bearer token, or an HttpOnly session cookie with CSRF protection for the web app), `DELETE /v1/auth/token` to sign out on every device, and `GET /v1/me`.
- Passwords hashed with Argon2. Registration can be open, by invite or closed (`REGISTRATION_MODE`); invite codes are created with `python -m due_soon.cli create-invite` and stored only as hashes.
- Deadlines API: `POST /v1/deadlines`, `GET /v1/deadlines` (active list or archive, filters and paging), `GET`, `PATCH` and `DELETE /v1/deadlines/{id}`. Each user sees only their own deadlines. Priority and preparation days default by type, a date without a time means 23:59 in the user's time zone, done and cancelled deadlines move to the archive, and deleted ones stay in the database.
- Rate limits: 5 sign-in attempts per minute and 5 registrations per hour from one address.
- One JSON format for every error response; unexpected errors are logged and answered with 500 without internal details.
- OpenAPI description published in `docs/openapi.json` and checked by a test.
- CI pipeline on every push and pull request: linter, tests with coverage against PostgreSQL, dependency vulnerability scan and a smoke test of the whole Docker Compose stack.
- Dockerfile and Docker Compose setup that starts PostgreSQL, applies migrations and runs the API with one command.

[Unreleased]: https://github.com/XENOPHIR/DUE-SOON/compare/v1.0.1...HEAD
[1.0.1]: https://github.com/XENOPHIR/DUE-SOON/compare/v1.0.0...v1.0.1
[1.0.0]: https://github.com/XENOPHIR/DUE-SOON/compare/v0.2.0...v1.0.0
[0.2.0]: https://github.com/XENOPHIR/DUE-SOON/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/XENOPHIR/DUE-SOON/releases/tag/v0.1.0
