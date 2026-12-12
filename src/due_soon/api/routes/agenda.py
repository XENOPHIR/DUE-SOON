"""What to work on now: active deadlines grouped into priority zones."""

from zoneinfo import ZoneInfo

from fastapi import APIRouter
from sqlalchemy import select

from due_soon.api.deps import CurrentUser, DbSession, Now
from due_soon.api.errors import error_doc
from due_soon.api.schemas import Agenda, AgendaZone, DeadlineOut
from due_soon.core.agenda import build_agenda
from due_soon.db.models import Deadline

router = APIRouter(tags=["agenda"])


@router.get(
    "/agenda",
    summary="What to work on now",
    description=(
        "Active deadlines in five zones, checked in this order: overdue; due today or tomorrow "
        "(a low-priority deadline due tomorrow goes to soon); time to start preparing; "
        "preparation starts within 7 days (soon); later. Inside a zone: priority, then due date."
    ),
    responses=error_doc(401, "Not signed in"),
)
def read_agenda(user: CurrentUser, db: DbSession, now: Now) -> Agenda:
    timezone = ZoneInfo(user.timezone)
    active = db.scalars(
        select(Deadline).where(
            Deadline.user_id == user.id,
            Deadline.archived_at.is_(None),
            Deadline.deleted_at.is_(None),
        )
    )
    zones = build_agenda(active, now, timezone)
    return Agenda(
        today=now.astimezone(timezone).date(),
        zones=[
            AgendaZone(zone=zone, items=[DeadlineOut.from_model(d, timezone) for d in items])
            for zone, items in zones.items()
        ],
    )
