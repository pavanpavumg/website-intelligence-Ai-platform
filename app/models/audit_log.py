from __future__ import annotations

import uuid
from sqlalchemy import ForeignKey, String, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.mixins import TimestampMixin
from app.db.mixins import UUIDMixin


class AuditLogModel(
    UUIDMixin,
    TimestampMixin,
    Base,
):

    __tablename__ = "audit_logs"

    analysis_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey(
            "analyses.id",
            ondelete="SET NULL",
        ),
        nullable=True,
    )

    actor: Mapped[str] = mapped_column(String(255), nullable=False)

    action: Mapped[str] = mapped_column(String(100), nullable=False)

    details: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    analysis = relationship(
        "Analysis",
        back_populates="audit_logs",
    )
