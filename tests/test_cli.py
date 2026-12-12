import contextlib
import json
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select

from due_soon import cli
from due_soon.api.main import create_app
from due_soon.core.security import hash_invite_code
from due_soon.db.models import InviteCode


def test_create_invite_saves_only_a_hash_of_the_code(db):
    code = cli.create_invite(db, days=3)

    invite = db.scalars(select(InviteCode)).one()
    assert invite.code_hash == hash_invite_code(code)
    assert code not in invite.code_hash
    remaining = invite.expires_at - datetime.now(UTC)
    assert timedelta(days=2, hours=23) < remaining <= timedelta(days=3)


def test_create_invite_command_prints_a_working_code(monkeypatch, capsys, db):
    monkeypatch.setattr(cli, "get_session_factory", lambda: lambda: contextlib.nullcontext(db))

    assert cli.main(["create-invite", "--days", "2"]) == 0

    code = capsys.readouterr().out.split("Invite code: ")[1].split()[0]
    stored = select(InviteCode).where(InviteCode.code_hash == hash_invite_code(code))
    assert db.scalars(stored).one()


@pytest.mark.parametrize("days", ["0", "400", "soon"])
def test_create_invite_refuses_an_invalid_number_of_days(days):
    with pytest.raises(SystemExit):
        cli.main(["create-invite", "--days", days])


def test_export_openapi_writes_the_current_description(tmp_path, capsys):
    target = tmp_path / "openapi.json"

    assert cli.main(["export-openapi", str(target)]) == 0

    assert json.loads(target.read_text(encoding="utf-8")) == create_app().openapi()
