"""Priority zones: what to work on now. Zones are checked in order and the first match wins."""

from collections.abc import Iterable
from datetime import datetime, timedelta
from enum import StrEnum
from typing import Protocol
from zoneinfo import ZoneInfo

from due_soon.core.deadlines import start_on
from due_soon.core.enums import Priority

# Preparation that starts within this many days is "soon"
SOON_DAYS = 7
PRIORITY_RANK = {Priority.HIGH: 0, Priority.MEDIUM: 1, Priority.LOW: 2}


class Zone(StrEnum):
    OVERDUE = "overdue"
    TODAY_OR_TOMORROW = "today_or_tomorrow"
    TIME_TO_START = "time_to_start"
    SOON = "soon"
    LATER = "later"


class Schedulable(Protocol):
    due_at: datetime
    prep_days: int
    priority: Priority
    created_at: datetime


def zone_of(item: Schedulable, now: datetime, timezone: ZoneInfo) -> Zone:
    if item.due_at <= now:
        return Zone.OVERDUE
    today = now.astimezone(timezone).date()
    tomorrow = today + timedelta(days=1)
    due_date = item.due_at.astimezone(timezone).date()
    if due_date == today or (due_date == tomorrow and item.priority != Priority.LOW):
        return Zone.TODAY_OR_TOMORROW
    if due_date == tomorrow:
        return Zone.SOON  # a low-priority deadline due tomorrow can wait until the others
    start = start_on(due_date, item.prep_days)
    if start <= today:
        return Zone.TIME_TO_START
    if (start - today).days <= SOON_DAYS:
        return Zone.SOON
    return Zone.LATER


def _within_zone(item: Schedulable) -> tuple[int, datetime, datetime]:
    return PRIORITY_RANK[item.priority], item.due_at, item.created_at


def build_agenda[T: Schedulable](
    items: Iterable[T], now: datetime, timezone: ZoneInfo
) -> dict[Zone, list[T]]:
    """Every zone in order; inside a zone by priority, then due date, then creation time."""
    zones: dict[Zone, list[T]] = {zone: [] for zone in Zone}
    for item in items:
        zones[zone_of(item, now, timezone)].append(item)
    for zone_items in zones.values():
        zone_items.sort(key=_within_zone)
    return zones
