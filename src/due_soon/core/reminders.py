"""When to remind about deadlines.

Groundwork for Telegram reminders: this module decides what to send and when. Sending, linking a
Telegram chat and the background worker are not built yet.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from enum import StrEnum
from typing import Protocol
from zoneinfo import ZoneInfo

from due_soon.core.deadlines import start_on


class ReminderKind(StrEnum):
    MORNING_REPORT = "morning_report"  # preparation starts today
    DAY_BEFORE = "day_before"  # due tomorrow
    DUE_DAY = "due_day"  # due today
    HOURS_BEFORE = "hours_before"  # a deadline with a time is a few hours away


class Remindable(Protocol):
    id: int
    due_at: datetime
    all_day: bool
    prep_days: int


@dataclass(frozen=True)
class Reminder:
    kind: ReminderKind
    send_at: datetime  # UTC
    deadline_ids: tuple[int, ...]


def plan_reminders(
    deadlines: Iterable[Remindable],
    day: date,
    timezone: ZoneInfo,
    report_time: time,
    hours_before: int,
) -> list[Reminder]:
    """Reminders to send on one local day, in time order. Pass only active deadlines.

    The morning report, the day-before and the due-day reminders go out at the report time;
    a deadline with a time also gets a reminder `hours_before` hours earlier (0 turns it off).
    """
    report_at = datetime.combine(day, report_time, tzinfo=timezone).astimezone(UTC)
    starting: list[int] = []
    due_tomorrow: list[int] = []
    due_today: list[int] = []
    reminders: list[Reminder] = []

    for deadline in deadlines:
        due_date = deadline.due_at.astimezone(timezone).date()
        if start_on(due_date, deadline.prep_days) == day and due_date != day:
            starting.append(deadline.id)
        if due_date == day + timedelta(days=1):
            due_tomorrow.append(deadline.id)
        if due_date == day and report_at < deadline.due_at:
            due_today.append(deadline.id)
        if not deadline.all_day and hours_before > 0:
            send_at = (deadline.due_at - timedelta(hours=hours_before)).astimezone(UTC)
            if send_at.astimezone(timezone).date() == day:
                reminders.append(Reminder(ReminderKind.HOURS_BEFORE, send_at, (deadline.id,)))

    grouped = (
        (ReminderKind.MORNING_REPORT, starting),
        (ReminderKind.DAY_BEFORE, due_tomorrow),
        (ReminderKind.DUE_DAY, due_today),
    )
    for kind, ids in grouped:
        if ids:
            reminders.append(Reminder(kind, report_at, tuple(sorted(ids))))

    order = list(ReminderKind)
    return sorted(reminders, key=lambda reminder: (reminder.send_at, order.index(reminder.kind)))
