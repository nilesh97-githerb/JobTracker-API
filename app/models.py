from datetime import date
from enum import Enum
from sqlalchemy import Boolean, Date, String, Text, UniqueConstraint, Index
from sqlalchemy.orm import Mapped, mapped_column
from .database import Base


class Status(str, Enum):
    SAVED = "saved"
    APPLIED = "applied"
    INTERVIEW = "interview"
    OFFER = "offer"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"


class Application(Base):
    __tablename__ = "applications"
    __table_args__ = (
        UniqueConstraint("company_key", "role_key", name="uq_application_company_role"),
        Index("ix_app_status_archived", "status", "archived"),
        Index("ix_app_followup", "follow_up_date"),
    )
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    company: Mapped[str] = mapped_column(String(120))
    role: Mapped[str] = mapped_column(String(160))
    company_key: Mapped[str] = mapped_column(String(360))
    role_key: Mapped[str] = mapped_column(String(480))
    status: Mapped[str] = mapped_column(String(20), default=Status.SAVED.value)
    source_url: Mapped[str | None] = mapped_column(String(2083), nullable=True)
    applied_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    deadline: Mapped[date | None] = mapped_column(Date, nullable=True)
    follow_up_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    archived: Mapped[bool] = mapped_column(Boolean, default=False)
    created_date: Mapped[date] = mapped_column(Date, default=date.today)
