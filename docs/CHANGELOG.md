# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- Project structure with settings read from environment variables.
- Structured JSON logs with the method, path, status and duration of every request.
- `GET /v1/health` endpoint and the OpenAPI description at `/v1/openapi.json`.
- CI pipeline on every push and pull request: linter, tests with coverage, dependency vulnerability scan and a Docker image smoke test.
- Dockerfile and docker-compose to run the service with one command.
