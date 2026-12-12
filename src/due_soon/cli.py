"""Admin commands. In Docker: docker compose exec api python -m due_soon.cli --help"""

import argparse
import json
import sys
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path

from sqlalchemy.orm import Session

from due_soon.core import slo
from due_soon.core.security import hash_invite_code, new_invite_code
from due_soon.db.models import InviteCode
from due_soon.db.session import get_session_factory


def create_invite(db: Session, days: int) -> str:
    """Store a new single-use invite and return its code. Only a hash of the code is saved."""
    code = new_invite_code()
    expires_at = datetime.now(UTC) + timedelta(days=days)
    db.add(InviteCode(code_hash=hash_invite_code(code), expires_at=expires_at))
    db.flush()
    return code


def export_openapi(path: Path) -> None:
    from due_soon.api.main import create_app  # only this command needs the API

    path.write_text(json.dumps(create_app().openapi(), indent=2) + "\n", encoding="utf-8")


def _days(value: str) -> int:
    days = int(value)
    if not 1 <= days <= 365:
        raise argparse.ArgumentTypeError("must be between 1 and 365")
    return days


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m due_soon.cli", description="Admin commands")
    commands = parser.add_subparsers(dest="command", required=True)

    invite = commands.add_parser("create-invite", help="create a single-use invite code")
    invite.add_argument("--days", type=_days, default=7, help="days until it expires (default 7)")

    openapi = commands.add_parser("export-openapi", help="write the OpenAPI description to a file")
    openapi.add_argument("path", nargs="?", type=Path, default=Path("docs/openapi.json"))

    report = commands.add_parser("slo-report", help="check the SLOs against JSON request logs")
    report.add_argument("logs", nargs="?", type=Path, help="log file (default: standard input)")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "create-invite":
        with get_session_factory()() as db:
            code = create_invite(db, args.days)
            db.commit()
        print(f"Invite code: {code}")
        print(f"It works once and expires in {args.days} days. It is not stored, copy it now.")
    elif args.command == "export-openapi":
        export_openapi(args.path)
        print(f"OpenAPI description written to {args.path}")
    elif args.logs is None:
        print(slo.describe(slo.measure(sys.stdin)))
    else:
        with args.logs.open(encoding="utf-8") as logs:
            print(slo.describe(slo.measure(logs)))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
