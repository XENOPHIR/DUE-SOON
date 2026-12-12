"""Deadline rules that do not depend on the API or the database."""

from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from due_soon.core.enums import DeadlineType, Priority

# A date without a time means "by the end of that day"
END_OF_DAY = time(23, 59)


@dataclass(frozen=True)
class TypeDefaults:
    priority: Priority
    prep_days: int


# Used when a new deadline does not say its priority or preparation days
TYPE_DEFAULTS: dict[DeadlineType, TypeDefaults] = {
    DeadlineType.EXAM: TypeDefaults(Priority.HIGH, 7),
    DeadlineType.DOCUMENTS: TypeDefaults(Priority.HIGH, 7),
    DeadlineType.INTERVIEW: TypeDefaults(Priority.HIGH, 3),
    DeadlineType.INDEPENDENT_WORK: TypeDefaults(Priority.MEDIUM, 3),
    DeadlineType.OTHER: TypeDefaults(Priority.LOW, 1),
}


def due_at_from(due_date: date, due_time: time | None, timezone: ZoneInfo) -> datetime:
    """The moment a deadline is due, in UTC. Without a time it is 23:59 local time."""
    local = datetime.combine(due_date, due_time or END_OF_DAY, tzinfo=timezone)
    return local.astimezone(UTC)


def start_on(due_date: date, prep_days: int) -> date:
    """The day to start preparing."""
    return due_date - timedelta(days=prep_days)
