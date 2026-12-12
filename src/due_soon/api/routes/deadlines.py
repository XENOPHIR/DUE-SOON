"""Deadlines of the signed-in user. Nobody can see or change another user's deadlines."""

from datetime import UTC, datetime
from typing import Annotated, Literal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Path, Query, status
from sqlalchemy import func, select

from due_soon.api.deps import CurrentUser, DbSession
from due_soon.api.errors import AppError, error_doc
from due_soon.api.schemas import DeadlineCreate, DeadlineList, DeadlineOut, DeadlineUpdate
from due_soon.core.deadlines import TYPE_DEFAULTS, due_at_from
from due_soon.core.enums import DeadlineStatus, DeadlineType, Priority
from due_soon.db.models import Deadline, User

router = APIRouter(prefix="/deadlines", tags=["deadlines"])

UNAUTHORIZED = error_doc(401, "Not signed in")
CSRF_FAILED = error_doc(403, "CSRF check failed (cookie sign-in only)")
NOT_FOUND = error_doc(404, "The user has no such deadline")
INVALID = error_doc(422, "Validation error")

DeadlineId = Annotated[int, Path(ge=1, description="Deadline id")]


def _timezone(user: User) -> ZoneInfo:
    return ZoneInfo(user.timezone)


def _own_deadline(db: DbSession, user: User, deadline_id: int) -> Deadline:
    deadline = db.scalar(
        select(Deadline).where(
            Deadline.id == deadline_id,
            Deadline.user_id == user.id,
            Deadline.deleted_at.is_(None),
        )
    )
    if deadline is None:
        # The same answer whether it belongs to someone else or never existed
        raise AppError(404, "deadline_not_found", "There is no such deadline")
    return deadline


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    summary="Add a deadline",
    description=(
        "Without `due_time` the deadline is due at 23:59 in the user's time zone. Without "
        "`priority` or `prep_days` the defaults of its type are used: exam and documents high/7, "
        "interview high/3, independent work medium/3, other low/1."
    ),
    responses={**UNAUTHORIZED, **CSRF_FAILED, **INVALID},
)
def create_deadline(payload: DeadlineCreate, user: CurrentUser, db: DbSession) -> DeadlineOut:
    timezone = _timezone(user)
    defaults = TYPE_DEFAULTS[payload.type]
    deadline = Deadline(
        user_id=user.id,
        title=payload.title,
        type=payload.type,
        priority=payload.priority or defaults.priority,
        prep_days=defaults.prep_days if payload.prep_days is None else payload.prep_days,
        due_at=due_at_from(payload.due_date, payload.due_time, timezone),
        all_day=payload.due_time is None,
        notes=payload.notes,
    )
    db.add(deadline)
    db.commit()
    return DeadlineOut.from_model(deadline, timezone)


@router.get(
    "",
    summary="List deadlines",
    description=(
        "`active` lists what is still to do, nearest due date first. `archive` lists done and "
        "cancelled deadlines, most recent first."
    ),
    responses={**UNAUTHORIZED, **INVALID},
)
def list_deadlines(
    user: CurrentUser,
    db: DbSession,
    view: Literal["active", "archive"] = "active",
    deadline_type: Annotated[DeadlineType | None, Query(alias="type")] = None,
    priority: Priority | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> DeadlineList:
    conditions = [Deadline.user_id == user.id, Deadline.deleted_at.is_(None)]
    if view == "active":
        conditions.append(Deadline.archived_at.is_(None))
        order = (Deadline.due_at, Deadline.id)
    else:
        conditions.append(Deadline.archived_at.is_not(None))
        order = (Deadline.archived_at.desc(), Deadline.id.desc())
    if deadline_type is not None:
        conditions.append(Deadline.type == deadline_type)
    if priority is not None:
        conditions.append(Deadline.priority == priority)

    total = db.scalar(select(func.count()).select_from(Deadline).where(*conditions))
    found = db.scalars(
        select(Deadline).where(*conditions).order_by(*order).limit(limit).offset(offset)
    )
    timezone = _timezone(user)
    items = [DeadlineOut.from_model(deadline, timezone) for deadline in found]
    return DeadlineList(items=items, total=total or 0, limit=limit, offset=offset)


@router.get(
    "/{deadline_id}",
    summary="Show one deadline",
    responses={**UNAUTHORIZED, **NOT_FOUND, **INVALID},
)
def read_deadline(deadline_id: DeadlineId, user: CurrentUser, db: DbSession) -> DeadlineOut:
    return DeadlineOut.from_model(_own_deadline(db, user, deadline_id), _timezone(user))


@router.patch(
    "/{deadline_id}",
    summary="Change a deadline",
    description=(
        "Send only the fields to change. `due_time: null` makes it due at 23:59. Setting `status` "
        "to `done` or `cancelled` moves the deadline to the archive; `active` brings it back."
    ),
    responses={**UNAUTHORIZED, **CSRF_FAILED, **NOT_FOUND, **INVALID},
)
def update_deadline(
    deadline_id: DeadlineId, payload: DeadlineUpdate, user: CurrentUser, db: DbSession
) -> DeadlineOut:
    deadline = _own_deadline(db, user, deadline_id)
    timezone = _timezone(user)
    changed = payload.model_fields_set

    for field in ("title", "type", "priority", "prep_days", "notes"):
        if field in changed:
            setattr(deadline, field, getattr(payload, field))

    if changed & {"due_date", "due_time"}:
        due_local = deadline.due_at.astimezone(timezone)
        due_date = payload.due_date if "due_date" in changed else due_local.date()
        if "due_time" in changed:
            due_time = payload.due_time
        else:
            due_time = None if deadline.all_day else due_local.time()
        deadline.due_at = due_at_from(due_date, due_time, timezone)
        deadline.all_day = due_time is None

    if "status" in changed and payload.status != deadline.status:
        deadline.status = payload.status
        moved_to_archive = payload.status != DeadlineStatus.ACTIVE
        deadline.archived_at = datetime.now(UTC) if moved_to_archive else None

    db.commit()
    return DeadlineOut.from_model(deadline, timezone)


@router.delete(
    "/{deadline_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a deadline",
    description="The deadline disappears from the app; it is kept in the database.",
    responses={**UNAUTHORIZED, **CSRF_FAILED, **NOT_FOUND, **INVALID},
)
def delete_deadline(deadline_id: DeadlineId, user: CurrentUser, db: DbSession) -> None:
    deadline = _own_deadline(db, user, deadline_id)
    deadline.deleted_at = datetime.now(UTC)
    db.commit()
