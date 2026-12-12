"""The signed-in user and their settings."""

from fastapi import APIRouter

from due_soon.api.deps import CurrentUser, DbSession
from due_soon.api.errors import error_doc
from due_soon.api.schemas import SettingsUpdate, UserOut

router = APIRouter(tags=["account"])


@router.get(
    "/me",
    summary="Show the signed-in user",
    responses=error_doc(401, "Not signed in"),
)
def read_me(user: CurrentUser) -> UserOut:
    return UserOut.model_validate(user)


@router.patch(
    "/me",
    summary="Change settings",
    description="Time zone, morning report time and reminder hours. Send only what changes.",
    responses={
        **error_doc(401, "Not signed in"),
        **error_doc(403, "CSRF check failed (cookie sign-in only)"),
        **error_doc(422, "Validation error"),
    },
)
def update_settings(payload: SettingsUpdate, user: CurrentUser, db: DbSession) -> UserOut:
    for field in payload.model_fields_set:
        setattr(user, field, getattr(payload, field))
    db.commit()
    return UserOut.model_validate(user)
