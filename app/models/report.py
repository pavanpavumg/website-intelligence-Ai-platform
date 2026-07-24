from __future__ import annotations

import uuid
from sqlalchemy import ForeignKey, Text, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.mixins import TimestampMixin
from app.db.mixins import UUIDMixin


class ReportModel(
    UUIDMixin,
    TimestampMixin,
    Base,
):

    __tablename__ = "reports"

    analysis_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "analyses.id",
            ondelete="CASCADE",
        ),
        nullable=False,
    )

    summary: Mapped[str | None] = mapped_column(Text, nullable=True)

    strengths: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)

    weaknesses: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)

    recommendations: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)

    analysis = relationship(
        "Analysis",
        back_populates="report",
    )
