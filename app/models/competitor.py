from __future__ import annotations

import uuid
from sqlalchemy import ForeignKey, String, Float, Text, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.mixins import TimestampMixin
from app.db.mixins import UUIDMixin


class CompetitorModel(
    UUIDMixin,
    TimestampMixin,
    Base,
):

    __tablename__ = "competitors"

    analysis_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "analyses.id",
            ondelete="CASCADE",
        ),
        nullable=False,
    )

    domain: Mapped[str] = mapped_column(String(2048), nullable=False)

    name: Mapped[str] = mapped_column(String(255), nullable=False)

    competitor_type: Mapped[str] = mapped_column(String(50), nullable=False)

    confidence: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)

    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    feature_score: Mapped[float | None] = mapped_column(Float, nullable=True)

    technology_score: Mapped[float | None] = mapped_column(Float, nullable=True)

    seo_score: Mapped[float | None] = mapped_column(Float, nullable=True)

    overall_score: Mapped[float | None] = mapped_column(Float, nullable=True)

    missing_features: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)

    analysis = relationship(
        "Analysis",
        back_populates="competitors",
    )
