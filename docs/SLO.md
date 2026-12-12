# Service level objectives

DUE-SOON has two objectives. Both are measured from the app's own JSON request logs over a rolling
30-day window. Health checks (`GET /v1/health`, called by Docker every 30 seconds) and the web pages
are not counted: the objectives are about the API that the pages and scripts use.

| Objective | Target | Measured as |
| --- | --- | --- |
| Availability | 99.5 % of API requests succeed | requests under `/v1/` answered with a status below 500, divided by all such requests |
| Latency | 95 % of API requests finish within 300 ms | the 95th percentile of `duration_ms`, the time a request spends in the app |

## Why these targets

**Availability 99.5 %.** The service runs as one container with one PostgreSQL database and no
standby, on a small host. 99.5 % allows about 3.6 hours of failures in 30 days, enough for
restarts, updates and a short host problem, while real faults still show up. Deadlines are known
days in advance, so a short outage does not make anyone miss one; a higher target would need
redundancy that a personal tool does not justify.

**Latency 300 ms for 95 % of requests.** Each page makes one or two API calls, and under about
300 ms a page still feels immediate. Requests read one user's deadlines through an index and
usually take a few milliseconds; the target leaves room for slower moments such as sign-in, where
Argon2 hashing is slow on purpose, and a busy database.

## How to measure

Every request is logged as one JSON line with its path, status and `duration_ms`. The `slo-report`
command reads these lines and checks both targets:

```bash
docker compose logs --no-log-prefix api | docker compose exec -T api python -m due_soon.cli slo-report
```

```text
API requests: 1532 (health checks not counted)
Availability: 99.93% (target 99.5%): met
95th percentile latency: 38.4 ms (target 300 ms): met
```

`docker compose logs` covers the life of the current container; for a full 30-day window keep the
logs in a file and pass its path: `python -m due_soon.cli slo-report api.log`.

## When an objective is missed

The next work goes to reliability before new features: find the 5xx answers or the slow paths in
the logs, fix the cause and add a test for it.

## Resilience measures

- Rate limiting: 5 sign-in attempts per minute and 5 registrations per hour from one address.
- Database connections time out after 5 seconds, and broken pooled connections are replaced
  before use, so a database restart does not leave the API stuck.
- `GET /v1/health` checks the database and answers 503 when it is unavailable; Docker marks the
  container unhealthy and restarts the API if it stops.
- Migrations run in their own service before the API starts, so the API never runs against an old
  schema.
- Unexpected errors are caught, logged and answered with 500; the process keeps running.
