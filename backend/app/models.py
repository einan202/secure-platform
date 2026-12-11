from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role in ('admin', 'analyst', 'viewer')", name="users_role"),
        CheckConstraint("status in ('active', 'disabled')", name="users_status"),
        CheckConstraint("email = lower(email)", name="users_email_lowercase"),
    )

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    role: Mapped[str] = mapped_column(String(10))
    status: Mapped[str] = mapped_column(String(10), default="active")
    password_hash: Mapped[str] = mapped_column(Text)
    # Raised on logout and status change; tokens carrying an older value are rejected.
    token_version: Mapped[int] = mapped_column(default=0)
    # Set for admin-created accounts until the user chooses their own password.
    must_change_password: Mapped[bool] = mapped_column(default=False)

    @property
    def mustChangePassword(self) -> bool:  # the name used in responses
        return self.must_change_password


class Event(Base):
    __tablename__ = "events"
    __table_args__ = (CheckConstraint("severity in ('HIGH', 'MEDIUM', 'LOW')", name="events_severity"),)

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    severity: Mapped[str] = mapped_column(String(6))
    title: Mapped[str] = mapped_column(Text)
    description: Mapped[str] = mapped_column(Text)
    asset_hostname: Mapped[str] = mapped_column(Text)
    asset_ip: Mapped[str] = mapped_column(Text)
    source_ip: Mapped[str] = mapped_column(Text)
    tags: Mapped[list[str]] = mapped_column(ARRAY(Text))
    user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), index=True)
