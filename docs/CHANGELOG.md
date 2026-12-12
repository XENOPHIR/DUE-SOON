# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- Project structure with settings read from environment variables.
- Structured JSON logs with the method, path, status and duration of every request.
- `GET /v1/health` endpoint and the OpenAPI description at `/v1/openapi.json`. The health check also queries the database and answers 503 when it is unavailable.
- PostgreSQL database with `users` and `deadlines` tables, managed by Alembic migrations.
- CI pipeline on pull requests and pushes to `main`: linter, tests with coverage against PostgreSQL, dependency vulnerability scan and a smoke test of the whole Docker Compose stack.
- Dockerfile and Docker Compose setup that starts PostgreSQL, applies migrations and runs the API with one command.
