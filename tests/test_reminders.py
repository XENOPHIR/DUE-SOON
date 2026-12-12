from dataclasses import dataclass
from datetime import UTC, date, datetime, time
from zoneinfo import ZoneInfo

from due_soon.core.reminders import Reminder, ReminderKind, plan_reminders

BAKU = ZoneInfo("Asia/Baku")


@dataclass
class Item:
    id: int
    due_at: datetime
    all_day: bool = True
    prep_days: int = 3


def baku(day: int, hour: int = 23, minute: int = 59) -> datetime:
    return datetime(2027, 1, day, hour, minute, tzinfo=BAKU)


def utc(day: int, hour: int, minute: int = 0) -> datetime:
    return datetime(2027, 1, day, hour, minute, tzinfo=UTC)


EXAM = Item(1, baku(20), prep_days=7)  # preparation starts on 13 January
INTERVIEW = Item(2, baku(14, 10, 0), all_day=False)  # 14 January 10:00
FORM = Item(3, baku(13), prep_days=0)  # due on 13 January, no preparation


def plan(day: int, items=(EXAM, INTERVIEW, FORM), report=time(9, 0), hours=2):
    return plan_reminders(items, date(2027, 1, day), BAKU, report, hours)


def test_report_time_reminders_for_one_day():
    assert plan(13) == [
        Reminder(ReminderKind.MORNING_REPORT, utc(13, 5), (1,)),
        Reminder(ReminderKind.DAY_BEFORE, utc(13, 5), (2,)),
        Reminder(ReminderKind.DUE_DAY, utc(13, 5), (3,)),
    ]


def test_a_deadline_with_a_time_also_gets_a_reminder_hours_before():
    assert plan(14) == [
        Reminder(ReminderKind.HOURS_BEFORE, utc(14, 4), (2,)),
        Reminder(ReminderKind.DUE_DAY, utc(14, 5), (2,)),
    ]


def test_no_due_day_reminder_after_the_deadline_has_passed():
    early = Item(4, baku(14, 8, 30), all_day=False)

    reminders = plan(14, items=[early])

    assert [r.kind for r in reminders] == [ReminderKind.HOURS_BEFORE]
    assert reminders[0].send_at == utc(14, 2, 30)


def test_hours_before_can_be_turned_off_and_quiet_days_have_nothing():
    assert [r.kind for r in plan(14, hours=0)] == [ReminderKind.DUE_DAY]
    assert plan(25) == []
