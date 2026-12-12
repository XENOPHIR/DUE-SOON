"""The signed-in user."""

from fastapi import APIRouter

from due_soon.api.deps import CurrentUser
from due_soon.api.errors import error_doc
from due_soon.api.schemas import UserOut

router = APIRouter(tags=["account"])


@router.get(
    "/me",
    summary="Show the signed-in user",
    responses=error_doc(401, "Not signed in"),
)
def read_me(user: CurrentUser) -> UserOut:
    return UserOut.model_validate(user)
