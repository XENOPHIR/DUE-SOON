import pytest

PASSWORD = "correct-horse-battery"


@pytest.fixture
def me(client):
    client.post("/v1/auth/register", json={"email": "student@example.com", "password": PASSWORD})
    form = {"username": "student@example.com", "password": PASSWORD}
    token = client.post("/v1/auth/token", data=form).json()["access_token"]
    client.cookies.clear()
    return {"Authorization": f"Bearer {token}"}


def test_new_accounts_have_default_settings(client, me):
    body = client.get("/v1/me", headers=me).json()

    assert body["timezone"] == "Asia/Baku"
    assert body["report_time"] == "09:00:00"
    assert body["remind_hours_before"] == 2
    assert body["telegram_linked"] is False


def test_settings_can_be_changed_and_apply_to_new_deadlines(client, me):
    changes = {"timezone": "Europe/Rome", "report_time": "07:30", "remind_hours_before": 0}

    body = client.patch("/v1/me", json=changes, headers=me).json()
    deadline = client.post(
        "/v1/deadlines",
        json={"title": "Exam", "type": "exam", "due_date": "2027-01-20"},
        headers=me,
    ).json()

    assert (body["timezone"], body["report_time"], body["remind_hours_before"]) == (
        "Europe/Rome",
        "07:30:00",
        0,
    )
    assert deadline["due_at"] == "2027-01-20T23:59:00+01:00"


@pytest.mark.parametrize(
    ("changes", "invalid_field"),
    [
        ({"timezone": "Mars/Base"}, "timezone"),
        ({"timezone": None}, "timezone"),
        ({"report_time": "07:30+04:00"}, "report_time"),
        ({"remind_hours_before": 25}, "remind_hours_before"),
        ({"email": "new@example.com"}, "email"),
    ],
)
def test_invalid_settings_are_rejected(client, me, changes, invalid_field):
    response = client.patch("/v1/me", json=changes, headers=me)

    assert response.status_code == 422
    assert [d["field"] for d in response.json()["error"]["details"]] == [invalid_field]
