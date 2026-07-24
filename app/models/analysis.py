from __future__ import annotations

from sqlalchemy import Enum
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.db.mixins import TimestampMixin
from app.db.mixins import UUIDMixin

from .enums import AnalysisStatus


class Analysis(
    UUIDMixin,
    TimestampMixin,
    Base,
):

    __tablename__ = "analyses"

    target_url: Mapped[str] = mapped_column(
        String(2048),
        nullable=False,
        index=True,
    )

    status: Mapped[AnalysisStatus] = mapped_column(
        Enum(AnalysisStatus),
        default=AnalysisStatus.PENDING,
        nullable=False,
    )

    overall_score: Mapped[float | None] = mapped_column(
        nullable=True,
    )

    execution_time: Mapped[float | None] = mapped_column(
        nullable=True,
    )

    snapshot = relationship(
        "WebsiteSnapshot",
        uselist=False,
        back_populates="analysis",
        cascade="all, delete-orphan",
    )

    crawl_results = relationship(
        "CrawlResultModel",
        back_populates="analysis",
        cascade="all, delete-orphan",
    )

    report = relationship(
        "ReportModel",
        uselist=False,
        back_populates="analysis",
        cascade="all, delete-orphan",
    )

    competitors = relationship(
        "CompetitorModel",
        back_populates="analysis",
        cascade="all, delete-orphan",
    )

    jobs = relationship(
        "JobModel",
        back_populates="analysis",
    )

    audit_logs = relationship(
        "AuditLogModel",
        back_populates="analysis",
    )
