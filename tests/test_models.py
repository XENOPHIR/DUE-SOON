from datetime import UTC, datetime, time

import pytest
from sqlalchemy import delete, func, select, text
from sqlalchemy.exc import IntegrityError

from due_soon.core.enums import DeadlineStatus, DeadlineType, Priority
from due_soon.db.models import Deadline, User


def make_user(email: str = "student@example.com") -> User:
    return User(email=email, password_hash="not-a-real-hash")


def make_deadline(user: User, **overrides) -> Deadline:
    values = {
        "title": "Databases exam",
        "type": DeadlineType.EXAM,
        "priority": Priority.HIGH,
        "due_at": datetime(2027, 1, 20, 9, 0, tzinfo=UTC),
        "prep_days": 7,
    }
    values.update(overrides)
    return Deadline(user=user, **values)


def test_saved_rows_get_defaults_from_the_database(db):
    user = make_user()
    deadline = make_deadline(user)
    db.add(deadline)
    db.flush()

    assert user.timezone == "Asia/Baku"
    assert user.is_admin is False
    assert user.created_at.tzinfo is not None
    assert deadline.status == DeadlineStatus.ACTIVE
    assert deadline.all_day is False
    assert deadline.archived_at is None
    assert deadline.updated_at is not None


def test_deadline_round_trip_keeps_enums_and_utc_time(db):
    db.add(make_deadline(make_user(), type=DeadlineType.INTERVIEW, priority=Priority.MEDIUM))
    db.flush()
    db.expunge_all()

    stored = db.scalars(select(Deadline)).one()

    assert stored.type is DeadlineType.INTERVIEW
    assert stored.priority is Priority.MEDIUM
    assert stored.due_at == datetime(2027, 1, 20, 9, 0, tzinfo=UTC)
    assert db.scalar(text("SELECT type FROM deadlines")) == "interview"


def test_email_is_unique(db):
    db.add(make_user())
    db.flush()

    db.add(make_user())
    with pytest.raises(IntegrityError, match="uq_users_email"):
        db.flush()


def test_email_is_stored_in_lowercase(db):
    db.add(make_user("Student@Example.com"))

    with pytest.raises(IntegrityError, match="ck_users_email_lowercase"):
        db.flush()


@pytest.mark.parametrize(
    ("field", "value", "constraint"),
    [
        ("title", "   ", "ck_deadlines_title_not_blank"),
        ("notes", "x" * 2001, "ck_deadlines_notes_length"),
        ("prep_days", 366, "ck_deadlines_prep_days_range"),
        ("prep_days", -1, "ck_deadlines_prep_days_range"),
    ],
)
def test_deadline_rejects_invalid_values(db, field, value, constraint):
    db.add(make_deadline(make_user(), **{field: value}))

    with pytest.raises(IntegrityError, match=constraint):
        db.flush()


def test_unknown_deadline_type_is_rejected_by_the_database(db):
    user = make_user()
    db.add(user)
    db.flush()

    with pytest.raises(IntegrityError, match="ck_deadlines_deadline_type"):
        db.execute(
            text(
                "INSERT INTO deadlines (user_id, title, type, priority, due_at, prep_days) "
                "VALUES (:user_id, 'Party', 'party', 'low', now(), 0)"
            ),
            {"user_id": user.id},
        )


def test_deleting_a_user_deletes_their_deadlines(db):
    user = make_user()
    db.add_all([make_deadline(user), make_deadline(user, title="Visa documents")])
    db.flush()

    db.execute(delete(User).where(User.id == user.id))

    assert db.scalar(select(func.count()).select_from(Deadline)) == 0


def test_reminder_hours_must_be_between_0_and_24(db):
    user = make_user()
    user.remind_hours_before = 25
    db.add(user)

    with pytest.raises(IntegrityError, match="ck_users_remind_hours_before_range"):
        db.flush()


def test_new_users_get_default_reminder_settings(db):
    user = make_user()
    db.add(user)
    db.flush()

    assert user.report_time == time(9, 0)
    assert user.remind_hours_before == 2
    assert user.telegram_linked is False
