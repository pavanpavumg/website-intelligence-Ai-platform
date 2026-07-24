from __future__ import annotations

import uuid
from sqlalchemy import ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.mixins import TimestampMixin
from app.db.mixins import UUIDMixin


class WebsiteSnapshot(
    UUIDMixin,
    TimestampMixin,
    Base,
):

    __tablename__ = "website_snapshots"

    analysis_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "analyses.id",
            ondelete="CASCADE",
        ),
        nullable=False,
    )

    title: Mapped[str | None] = mapped_column(nullable=True)

    description: Mapped[str | None] = mapped_column(nullable=True)

    html: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    markdown: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    analysis = relationship(
        "Analysis",
        back_populates="snapshot",
    )
