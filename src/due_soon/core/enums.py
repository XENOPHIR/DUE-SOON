"""Values shared by the database models and the API."""

from enum import StrEnum


class DeadlineType(StrEnum):
    EXAM = "exam"
    INDEPENDENT_WORK = "independent_work"
    INTERVIEW = "interview"
    DOCUMENTS = "documents"
    OTHER = "other"


class Priority(StrEnum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class DeadlineStatus(StrEnum):
    ACTIVE = "active"
    DONE = "done"
    CANCELLED = "cancelled"
