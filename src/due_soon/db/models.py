"""Database tables: users and their deadlines."""

from datetime import datetime, time
from enum import StrEnum

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Identity,
    Index,
    SmallInteger,
    String,
    Text,
    Time,
    false,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from due_soon.core.enums import DeadlineStatus, DeadlineType, Priority
from due_soon.db.base import Base


def _enum_column(enum_class: type[StrEnum], name: str) -> Enum:
    """Store enum values as short strings guarded by a CHECK constraint (easy to extend later)."""
    return Enum(
        enum_class,
        name=name,
        native_enum=False,
        create_constraint=True,
        length=20,
        values_callable=lambda members: [member.value for member in members],
    )


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("email = lower(email)", name="email_lowercase"),
        CheckConstraint("remind_hours_before BETWEEN 0 AND 24", name="remind_hours_before_range"),
    )

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    timezone: Mapped[str] = mapped_column(String(64), server_default="Asia/Baku")
    is_admin: Mapped[bool] = mapped_column(server_default=false())
    # Part of every login token; raised on sign-out, so older tokens stop working
    session_version: Mapped[int] = mapped_column(server_default=text("0"))
    # Reminder settings: the local time of the morning report, and how many hours before a
    # deadline with a time to remind (0 turns it off). Sending through Telegram is planned.
    report_time: Mapped[time] = mapped_column(Time, server_default=text("'09:00'"))
    remind_hours_before: Mapped[int] = mapped_column(SmallInteger, server_default=text("2"))
    # Set when the user links Telegram; linking is not built yet
    telegram_chat_id: Mapped[int | None] = mapped_column(BigInteger, unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    deadlines: Mapped[list["Deadline"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )

    @property
    def telegram_linked(self) -> bool:
        return self.telegram_chat_id is not None


class Deadline(Base):
    __tablename__ = "deadlines"
    __table_args__ = (
        CheckConstraint("char_length(btrim(title)) > 0", name="title_not_blank"),
        CheckConstraint("char_length(notes) <= 2000", name="notes_length"),
        CheckConstraint("prep_days BETWEEN 0 AND 365", name="prep_days_range"),
        # Lists and the agenda read one user's deadlines ordered by date
        Index("ix_deadlines_user_id_due_at", "user_id", "due_at"),
    )

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String(200))
    type: Mapped[DeadlineType] = mapped_column(_enum_column(DeadlineType, "deadline_type"))
    priority: Mapped[Priority] = mapped_column(_enum_column(Priority, "priority"))
    # Stored in UTC; a date without a time is saved as 23:59 in the user's time zone
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    all_day: Mapped[bool] = mapped_column(server_default=false())
    # How many days before the due date preparation should start
    prep_days: Mapped[int] = mapped_column(SmallInteger)
    notes: Mapped[str | None] = mapped_column(Text)
    status: Mapped[DeadlineStatus] = mapped_column(
        _enum_column(DeadlineStatus, "deadline_status"),
        server_default=DeadlineStatus.ACTIVE.value,
    )
    # Set when a deadline is done or cancelled: it moves from the active list to the archive
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Set when a deadline is deleted: it disappears from the app but stays in the database
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    user: Mapped[User] = relationship(back_populates="deadlines")


class InviteCode(Base):
    """Single-use code that allows one registration when REGISTRATION_MODE=invite."""

    __tablename__ = "invite_codes"

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    # SHA-256 of the code: the code itself is shown once and never stored
    code_hash: Mapped[str] = mapped_column(String(64), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    used_by_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
