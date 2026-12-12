from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from due_soon.api.deps import get_now
from due_soon.core.agenda import Zone, build_agenda, zone_of
from due_soon.core.enums import Priority

BAKU = ZoneInfo("Asia/Baku")
NOW = datetime(2027, 1, 10, 10, 0, tzinfo=BAKU)  # Sunday 10:00 in Baku
PASSWORD = "correct-horse-battery"


@dataclass
class Item:
    due_at: datetime
    prep_days: int = 3
    priority: Priority = Priority.MEDIUM
    created_at: datetime = NOW


def due(days: int, hour: int = 23, minute: int = 59) -> datetime:
    return datetime(2027, 1, 10, hour, minute, tzinfo=BAKU) + timedelta(days=days)


@pytest.mark.parametrize(
    ("item", "zone"),
    [
        (Item(due(-1)), Zone.OVERDUE),
        (Item(due(0, hour=8)), Zone.OVERDUE),
        (Item(due(0)), Zone.TODAY_OR_TOMORROW),
        (Item(due(1), priority=Priority.HIGH), Zone.TODAY_OR_TOMORROW),
        (Item(due(1), priority=Priority.LOW), Zone.SOON),
        (Item(due(5), prep_days=7), Zone.TIME_TO_START),
        (Item(due(5), prep_days=5), Zone.TIME_TO_START),
        (Item(due(10), prep_days=3), Zone.SOON),
        (Item(due(9), prep_days=1), Zone.LATER),
        (Item(due(40), prep_days=7), Zone.LATER),
    ],
)
def test_each_deadline_lands_in_the_first_matching_zone(item, zone):
    assert zone_of(item, NOW, BAKU) == zone


def test_a_zone_is_sorted_by_priority_then_due_date_then_creation():
    low = Item(due(5), prep_days=7, priority=Priority.LOW)
    high_later = Item(due(6), prep_days=7, priority=Priority.HIGH)
    high_sooner = Item(due(5), prep_days=7, priority=Priority.HIGH)
    high_sooner_newer = Item(due(5), prep_days=7, priority=Priority.HIGH, created_at=due(1))

    zones = build_agenda([low, high_later, high_sooner_newer, high_sooner], NOW, BAKU)

    assert zones[Zone.TIME_TO_START] == [high_sooner, high_sooner_newer, high_later, low]
    assert list(zones) == list(Zone)


def sign_up(client, email="student@example.com"):
    client.post("/v1/auth/register", json={"email": email, "password": PASSWORD})
    form = {"username": email, "password": PASSWORD}
    token = client.post("/v1/auth/token", data=form).json()["access_token"]
    client.cookies.clear()
    return {"Authorization": f"Bearer {token}"}


def add(client, headers, title, due_date, **fields):
    body = {"title": title, "type": "other", "due_date": due_date, **fields}
    return client.post("/v1/deadlines", json=body, headers=headers).json()


def test_the_agenda_groups_my_active_deadlines(client):
    client.app.dependency_overrides[get_now] = lambda: NOW.astimezone(UTC)
    me = sign_up(client)
    add(client, me, "Late essay", "2027-01-09")
    add(client, me, "Interview", "2027-01-11", type="interview")
    add(client, me, "Visa documents", "2027-01-14", type="documents")
    add(client, me, "Exam", "2027-01-24", type="exam")
    add(client, me, "Course project", "2027-03-01", type="independent_work")
    done = add(client, me, "Done already", "2027-01-12")
    client.patch(f"/v1/deadlines/{done['id']}", json={"status": "done"}, headers=me)
    deleted = add(client, me, "Deleted", "2027-01-12")
    client.delete(f"/v1/deadlines/{deleted['id']}", headers=me)
    friend = sign_up(client, "friend@example.com")
    add(client, friend, "Friend's deadline", "2027-01-11")

    agenda = client.get("/v1/agenda", headers=me).json()

    assert agenda["today"] == "2027-01-10"
    titles = {zone["zone"]: [d["title"] for d in zone["items"]] for zone in agenda["zones"]}
    assert titles == {
        "overdue": ["Late essay"],
        "today_or_tomorrow": ["Interview"],
        "time_to_start": ["Visa documents"],
        "soon": ["Exam"],
        "later": ["Course project"],
    }


def test_the_agenda_needs_a_signed_in_user(client):
    assert client.get("/v1/agenda").status_code == 401


def test_the_agenda_uses_the_current_time_by_default(client):
    me = sign_up(client)

    agenda = client.get("/v1/agenda", headers=me).json()

    assert agenda["today"] == datetime.now(BAKU).date().isoformat()
    assert [zone["zone"] for zone in agenda["zones"]] == [zone.value for zone in Zone]
    assert all(zone["items"] == [] for zone in agenda["zones"])
