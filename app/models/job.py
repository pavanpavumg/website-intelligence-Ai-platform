from __future__ import annotations

import uuid
from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.mixins import TimestampMixin
from app.db.mixins import UUIDMixin


class JobModel(
    UUIDMixin,
    TimestampMixin,
    Base,
):

    __tablename__ = "jobs"

    analysis_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "analyses.id",
            ondelete="SET NULL",
        ),
        nullable=True,
    )

    status: Mapped[str] = mapped_column(String(50), nullable=False)

    task_id: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)

    job_type: Mapped[str] = mapped_column(String(100), nullable=False)

    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    analysis = relationship(
        "Analysis",
        back_populates="jobs",
    )
