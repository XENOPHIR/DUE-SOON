# Security notes

DUE-SOON stores personal study and career deadlines. What needs protecting: the accounts (email
and password) and each user's deadlines and settings. This page lists the main risks and what the
service does about them.

## Risks and measures

| Risk | What the service does |
| --- | --- |
| Stolen or guessed passwords | Passwords are hashed with Argon2 and never stored or logged in plain text; 8 to 128 characters. Sign-in is limited to 5 attempts per minute and registration to 5 per hour from one address. A wrong email and a wrong password get the same answer and take the same time. |
| Reading or changing another user's data | Every deadline query is filtered by the signed-in user. Another user's deadline answers 404, so its existence is not revealed. |
| Stolen tokens | Tokens are signed JWTs (HS256) that expire after 7 days. Signing out raises the user's session version, so every token issued before stops working. The web app keeps the token in an HttpOnly cookie that scripts cannot read, with SameSite=Lax, and Secure over HTTPS. |
| Cross-site request forgery | Requests that change data with the session cookie must send the `X-CSRF-Token` header equal to a separate cookie (double-submit). Bearer-token requests use no cookies. |
| Cross-site scripting, clickjacking | Pages put user data on screen with `textContent` only and templates escape their output. Content-Security-Policy allows scripts, styles and requests to this site only, without inline scripts, and forbids framing; X-Frame-Options and X-Content-Type-Options are set as well. |
| Bad input and injection | Every body, query and path parameter is validated (types, lengths, ranges, known values; unknown fields are rejected). The database is reached through SQLAlchemy with bound parameters, and PostgreSQL CHECK constraints repeat the key rules. |
| Leaking internal details | Errors share one format. An unexpected error answers 500 with a generic message and the details go to the logs. Validation errors never repeat the submitted values. The database URL and the secret key are kept as secret values and never printed. |
| Secrets in the repository | The repository holds no secrets. `SECRET_KEY`, database credentials and ports come from environment variables; `.env` is ignored by Git and `.env.example` has placeholders only. In production the app refuses to start without a `SECRET_KEY` of at least 32 characters. |
| Unwanted accounts | `REGISTRATION_MODE` can be `open`, `invite` (single-use codes, stored only as SHA-256 hashes) or `closed`. |
| Vulnerable dependencies | Versions are pinned. pip-audit runs in CI on every push and pull request and fails the pipeline on a known vulnerability; see [DEPENDENCY-SCAN.md](DEPENDENCY-SCAN.md). |
| Container and network | The API runs as an unprivileged user. PostgreSQL is published only on 127.0.0.1 of the host. |

## Remaining risks

- Rate limits live in the memory of one process: they reset on restart and do not cover several
  instances. A shared store such as Redis would be needed for that.
- A token stays valid until it expires or the user signs out; signing out ends every session at
  once, there is no sign-out for a single device.
- Registration tells whether an email is already used (409), so emails can be checked one by one.
- There is no email verification and no password reset yet.
- HTTPS is not part of the container. A public deployment needs a reverse proxy with TLS and
  `COOKIE_SECURE=true`.
- pip-audit checks Python packages only; the base image `python:3.12-slim` is not scanned.
