from datetime import UTC, datetime

import pytest
from sqlalchemy import select

from due_soon.db.models import Deadline, User

PASSWORD = "correct-horse-battery"
EXAM = {"title": "Databases exam", "type": "exam", "due_date": "2027-01-20"}


def sign_up(client, email="student@example.com"):
    """Register and sign in; returns the Bearer header of this user."""
    client.post("/v1/auth/register", json={"email": email, "password": PASSWORD})
    form = {"username": email, "password": PASSWORD}
    token = client.post("/v1/auth/token", data=form).json()["access_token"]
    client.cookies.clear()
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def me(client):
    return sign_up(client)


def add(client, headers, **fields):
    response = client.post("/v1/deadlines", json={**EXAM, **fields}, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def change(client, headers, deadline, **fields):
    return client.patch(f"/v1/deadlines/{deadline['id']}", json=fields, headers=headers)


# Creating


def test_a_new_deadline_is_due_at_the_end_of_the_day_with_the_defaults_of_its_type(client, me):
    deadline = add(client, me)

    assert deadline["due_at"] == "2027-01-20T23:59:00+04:00"
    assert deadline["all_day"] is True
    assert deadline["due_time"] is None
    assert (deadline["priority"], deadline["prep_days"]) == ("high", 7)
    assert deadline["start_on"] == "2027-01-13"
    assert deadline["status"] == "active"
    assert deadline["archived_at"] is None


@pytest.mark.parametrize(
    ("deadline_type", "priority", "prep_days"),
    [
        ("exam", "high", 7),
        ("documents", "high", 7),
        ("interview", "high", 3),
        ("independent_work", "medium", 3),
        ("other", "low", 1),
    ],
)
def test_each_type_has_its_own_defaults(client, me, deadline_type, priority, prep_days):
    deadline = add(client, me, type=deadline_type)

    assert (deadline["priority"], deadline["prep_days"]) == (priority, prep_days)


def test_given_time_priority_and_notes_are_kept(client, me):
    deadline = add(
        client,
        me,
        type="interview",
        due_time="09:30:45",
        priority="low",
        prep_days=0,
        notes="  Bring the ID card  ",
    )

    assert deadline["due_at"] == "2027-01-20T09:30:00+04:00"
    assert (deadline["due_time"], deadline["all_day"]) == ("09:30:00", False)
    assert (deadline["priority"], deadline["prep_days"]) == ("low", 0)
    assert deadline["notes"] == "Bring the ID card"


def test_due_time_is_stored_in_utc(client, me, db):
    deadline = add(client, me, due_time="09:30")

    assert db.get(Deadline, deadline["id"]).due_at == datetime(2027, 1, 20, 5, 30, tzinfo=UTC)


def test_the_users_time_zone_decides_when_the_day_ends(client, me, db):
    db.scalar(select(User)).timezone = "Europe/London"

    deadline = add(client, me)

    assert datetime.fromisoformat(deadline["due_at"]) == datetime(2027, 1, 20, 23, 59, tzinfo=UTC)


@pytest.mark.parametrize(
    ("fields", "invalid_field"),
    [
        ({"title": "   "}, "title"),
        ({"title": "x" * 201}, "title"),
        ({"type": "party"}, "type"),
        ({"due_date": "2027-02-30"}, "due_date"),
        ({"due_date": "1999-12-31"}, "due_date"),
        ({"due_time": "25:00"}, "due_time"),
        ({"due_time": "09:30+04:00"}, "due_time"),
        ({"priority": "urgent"}, "priority"),
        ({"prep_days": 366}, "prep_days"),
        ({"notes": "x" * 2001}, "notes"),
        ({"colour": "red"}, "colour"),
    ],
)
def test_invalid_fields_are_rejected(client, me, fields, invalid_field):
    response = client.post("/v1/deadlines", json={**EXAM, **fields}, headers=me)

    assert response.status_code == 422
    assert [d["field"] for d in response.json()["error"]["details"]] == [invalid_field]


def test_deadlines_need_a_signed_in_user(client):
    assert client.post("/v1/deadlines", json=EXAM).status_code == 401
    assert client.get("/v1/deadlines").status_code == 401


def test_a_cookie_session_needs_the_csrf_header_to_add_a_deadline(client):
    client.post("/v1/auth/register", json={"email": "web@example.com", "password": PASSWORD})
    client.post("/v1/auth/token", data={"username": "web@example.com", "password": PASSWORD})

    refused = client.post("/v1/deadlines", json=EXAM)
    accepted = client.post(
        "/v1/deadlines", json=EXAM, headers={"X-CSRF-Token": client.cookies["due_soon_csrf"]}
    )

    assert (refused.status_code, accepted.status_code) == (403, 201)


# Reading


def test_the_list_shows_only_my_active_deadlines_nearest_first(client, me):
    later = add(client, me, title="Visa documents", type="documents", due_date="2027-03-01")
    sooner = add(client, me, due_date="2027-01-20")
    friend = sign_up(client, "friend@example.com")
    add(client, friend, title="Friend's exam")

    body = client.get("/v1/deadlines", headers=me).json()

    assert [d["id"] for d in body["items"]] == [sooner["id"], later["id"]]
    assert body["total"] == 2


def test_the_list_can_be_filtered_and_paged(client, me):
    for day in range(1, 6):
        add(client, me, title=f"Exam {day}", due_date=f"2027-01-0{day}")
    add(client, me, title="Interview", type="interview", priority="low", due_date="2027-01-10")

    page = client.get("/v1/deadlines?type=exam&limit=2&offset=2", headers=me).json()
    low = client.get("/v1/deadlines?priority=low", headers=me).json()

    assert [d["title"] for d in page["items"]] == ["Exam 3", "Exam 4"]
    assert (page["total"], page["limit"], page["offset"]) == (5, 2, 2)
    assert [d["title"] for d in low["items"]] == ["Interview"]
    assert client.get("/v1/deadlines?limit=500", headers=me).status_code == 422


def test_one_deadline_can_be_read(client, me):
    deadline = add(client, me)

    response = client.get(f"/v1/deadlines/{deadline['id']}", headers=me)

    assert response.json() == deadline
    assert client.get("/v1/deadlines/0", headers=me).status_code == 422


def test_other_users_cannot_see_or_change_my_deadlines(client, me):
    deadline = add(client, me)
    path = f"/v1/deadlines/{deadline['id']}"
    stranger = sign_up(client, "stranger@example.com")

    answers = [
        client.get(path, headers=stranger),
        client.patch(path, json={"title": "Hacked"}, headers=stranger),
        client.delete(path, headers=stranger),
    ]

    assert [a.status_code for a in answers] == [404, 404, 404]
    assert {a.json()["error"]["code"] for a in answers} == {"deadline_not_found"}
    assert client.get("/v1/deadlines", headers=stranger).json()["items"] == []
    assert client.get(path, headers=me).json()["title"] == "Databases exam"


# Changing


def test_only_the_sent_fields_change(client, me):
    deadline = add(client, me, due_time="09:30", notes="Room 101")

    changed = change(client, me, deadline, title="Final exam", due_date="2027-01-22").json()

    assert changed["title"] == "Final exam"
    assert changed["due_at"] == "2027-01-22T09:30:00+04:00"
    assert changed["notes"] == "Room 101"
    assert change(client, me, deadline).json()["title"] == "Final exam"


def test_a_time_can_be_set_and_removed(client, me):
    deadline = add(client, me)

    timed = change(client, me, deadline, due_time="14:00").json()
    all_day = change(client, me, deadline, due_time=None).json()

    assert (timed["due_at"], timed["all_day"]) == ("2027-01-20T14:00:00+04:00", False)
    assert (all_day["due_at"], all_day["all_day"]) == ("2027-01-20T23:59:00+04:00", True)


def test_done_moves_a_deadline_to_the_archive_and_active_brings_it_back(client, me):
    deadline = add(client, me)

    done = change(client, me, deadline, status="done").json()
    active_list = client.get("/v1/deadlines", headers=me).json()
    archive = client.get("/v1/deadlines?view=archive", headers=me).json()
    restored = change(client, me, deadline, status="active").json()
    unchanged = change(client, me, deadline, status="active").json()

    assert (done["status"], done["archived_at"] is not None) == ("done", True)
    assert active_list["total"] == 0
    assert [d["id"] for d in archive["items"]] == [deadline["id"]]
    assert (restored["status"], restored["archived_at"]) == ("active", None)
    assert unchanged["archived_at"] is None


@pytest.mark.parametrize(
    ("fields", "invalid_field"),
    [
        ({"title": None}, "title"),
        ({"status": "finished"}, "status"),
        ({"prep_days": -1}, "prep_days"),
        ({"due_date": "2101-01-01"}, "due_date"),
        ({"due_time": "09:30Z"}, "due_time"),
        ({"user_id": 2}, "user_id"),
    ],
)
def test_invalid_changes_are_rejected(client, me, fields, invalid_field):
    deadline = add(client, me)

    response = change(client, me, deadline, **fields)

    assert response.status_code == 422
    assert [d["field"] for d in response.json()["error"]["details"]] == [invalid_field]


def test_other_fields_can_be_changed_and_notes_cleared(client, me):
    deadline = add(client, me, notes="Room 101")

    changed = change(
        client, me, deadline, type="other", priority="medium", prep_days=2, notes=""
    ).json()

    assert (changed["type"], changed["priority"], changed["prep_days"]) == ("other", "medium", 2)
    assert changed["notes"] is None
    assert changed["start_on"] == "2027-01-18"


# Deleting


def test_a_deleted_deadline_disappears_but_stays_in_the_database(client, me, db):
    deadline = add(client, me)
    path = f"/v1/deadlines/{deadline['id']}"

    assert client.delete(path, headers=me).status_code == 204

    assert client.get(path, headers=me).status_code == 404
    assert client.get("/v1/deadlines", headers=me).json()["total"] == 0
    assert client.get("/v1/deadlines?view=archive", headers=me).json()["total"] == 0
    assert db.get(Deadline, deadline["id"]).deleted_at is not None
