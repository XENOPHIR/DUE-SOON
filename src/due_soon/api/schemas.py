"""Request and response bodies of the API."""

from datetime import date, datetime, time
from typing import Annotated, Literal, Self
from zoneinfo import ZoneInfo

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    field_validator,
)

from due_soon.core.agenda import Zone
from due_soon.core.deadlines import start_on
from due_soon.core.enums import DeadlineStatus, DeadlineType, Priority
from due_soon.core.timezones import known_timezones
from due_soon.db.models import Deadline


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    invite_code: str | None = Field(
        default=None, max_length=64, description="Needed when registration is by invite"
    )

    @field_validator("email")
    @classmethod
    def lowercase_email(cls, value: str) -> str:
        return value.lower()


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    timezone: str
    report_time: time = Field(description="Local time of the morning report")
    remind_hours_before: int = Field(description="Hours before a timed deadline to remind")
    telegram_linked: bool = Field(description="Telegram reminders are planned, not built yet")
    created_at: datetime


class SettingsUpdate(BaseModel):
    """Only the fields that are sent change."""

    model_config = ConfigDict(extra="forbid")

    timezone: str | None = Field(default=None, description="IANA time zone, for example Asia/Baku")
    report_time: time | None = Field(
        default=None, description="Local time of the morning report, for example 09:00"
    )
    remind_hours_before: int | None = Field(
        default=None, ge=0, le=24, description="Hours before a timed deadline; 0 turns it off"
    )

    @field_validator("timezone", "report_time", "remind_hours_before")
    @classmethod
    def not_null(cls, value):
        if value is None:
            raise ValueError("cannot be null")
        return value

    @field_validator("timezone")
    @classmethod
    def known_timezone(cls, value: str) -> str:
        if value not in known_timezones():
            raise ValueError("unknown time zone, use a name like Asia/Baku or Europe/Rome")
        return value

    @field_validator("report_time")
    @classmethod
    def report_time_is_local(cls, value: time) -> time:
        return _check_time(value)


class TokenResponse(BaseModel):
    access_token: str
    # The OAuth2 token type, not a secret
    token_type: Literal["bearer"] = "bearer"  # noqa: S105
    expires_in: int = Field(description="Seconds until the token expires")


Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Notes = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]
EARLIEST_DATE = date(2000, 1, 1)
LATEST_DATE = date(2100, 12, 31)


def _check_date(value: date) -> date:
    if not EARLIEST_DATE <= value <= LATEST_DATE:
        raise ValueError(f"must be between {EARLIEST_DATE} and {LATEST_DATE}")
    return value


def _check_time(value: time) -> time:
    if value.tzinfo is not None:
        raise ValueError("use local time without a UTC offset, for example 09:30")
    return value.replace(second=0, microsecond=0)


class DeadlineCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: Title
    type: DeadlineType
    due_date: date = Field(description="Date in the user's time zone")
    due_time: time | None = Field(
        default=None, description="Local time, for example 09:30. Leave out for 23:59 that day"
    )
    priority: Priority | None = Field(default=None, description="Default depends on the type")
    prep_days: int | None = Field(
        default=None,
        ge=0,
        le=365,
        description="Days before the due date to start preparing; default depends on the type",
    )
    notes: Notes | None = None

    @field_validator("due_date")
    @classmethod
    def due_date_in_range(cls, value: date) -> date:
        return _check_date(value)

    @field_validator("due_time")
    @classmethod
    def due_time_is_local(cls, value: time | None) -> time | None:
        return None if value is None else _check_time(value)

    @field_validator("notes")
    @classmethod
    def empty_notes_are_none(cls, value: str | None) -> str | None:
        return value or None


class DeadlineUpdate(BaseModel):
    """Only the fields that are sent change. `due_time: null` makes it due at the end of the day."""

    model_config = ConfigDict(extra="forbid")

    title: Title | None = None
    type: DeadlineType | None = None
    due_date: date | None = None
    due_time: time | None = None
    priority: Priority | None = None
    prep_days: int | None = Field(default=None, ge=0, le=365)
    notes: Notes | None = None
    status: DeadlineStatus | None = Field(
        default=None, description="done or cancelled moves it to the archive, active brings it back"
    )

    @field_validator("title", "type", "due_date", "priority", "prep_days", "status")
    @classmethod
    def not_null(cls, value):
        if value is None:
            raise ValueError("cannot be null")
        return value

    @field_validator("due_date")
    @classmethod
    def due_date_in_range(cls, value: date) -> date:
        return _check_date(value)

    @field_validator("due_time")
    @classmethod
    def due_time_is_local(cls, value: time | None) -> time | None:
        return None if value is None else _check_time(value)

    @field_validator("notes")
    @classmethod
    def empty_notes_are_none(cls, value: str | None) -> str | None:
        return value or None


class DeadlineOut(BaseModel):
    id: int
    title: str
    type: DeadlineType
    priority: Priority
    due_at: datetime = Field(description="When it is due, with the user's UTC offset")
    due_date: date
    due_time: time | None = Field(description="null when it is due by the end of the day")
    all_day: bool
    prep_days: int
    start_on: date = Field(description="Day to start preparing: due date minus preparation days")
    notes: str | None
    status: DeadlineStatus
    archived_at: datetime | None
    created_at: datetime
    updated_at: datetime

    @classmethod
    def from_model(cls, deadline: Deadline, timezone: ZoneInfo) -> Self:
        due_local = deadline.due_at.astimezone(timezone)

        def local(moment: datetime | None) -> datetime | None:
            return moment.astimezone(timezone) if moment else None

        return cls(
            id=deadline.id,
            title=deadline.title,
            type=deadline.type,
            priority=deadline.priority,
            due_at=due_local,
            due_date=due_local.date(),
            due_time=None if deadline.all_day else due_local.time(),
            all_day=deadline.all_day,
            prep_days=deadline.prep_days,
            start_on=start_on(due_local.date(), deadline.prep_days),
            notes=deadline.notes,
            status=deadline.status,
            archived_at=local(deadline.archived_at),
            created_at=local(deadline.created_at),
            updated_at=local(deadline.updated_at),
        )


class DeadlineList(BaseModel):
    items: list[DeadlineOut]
    total: int = Field(description="How many deadlines match, before limit and offset")
    limit: int
    offset: int


class AgendaZone(BaseModel):
    zone: Zone
    items: list[DeadlineOut]


class Agenda(BaseModel):
    today: date = Field(description="Today in the user's time zone")
    zones: list[AgendaZone] = Field(
        description="overdue, today_or_tomorrow, time_to_start, soon, later; always all five"
    )
