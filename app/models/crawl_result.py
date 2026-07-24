from __future__ import annotations

import uuid
from datetime import datetime
from sqlalchemy import ForeignKey, Integer, String, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.mixins import TimestampMixin
from app.db.mixins import UUIDMixin


class CrawlResultModel(
    UUIDMixin,
    TimestampMixin,
    Base,
):

    __tablename__ = "crawl_results"

    analysis_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "analyses.id",
            ondelete="CASCADE",
        ),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(String(50), nullable=False)

    provider: Mapped[str] = mapped_column(String(50), nullable=False)

    root_url: Mapped[str] = mapped_column(String(2048), nullable=False)

    total_pages: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    successful_pages: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    failed_pages: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    analysis = relationship(
        "Analysis",
        back_populates="crawl_results",
    )
