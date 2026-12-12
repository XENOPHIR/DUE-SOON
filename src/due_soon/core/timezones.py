"""IANA time zones the app accepts."""

from functools import lru_cache
from zoneinfo import available_timezones


@lru_cache
def known_timezones() -> frozenset[str]:
    return frozenset(available_timezones())
