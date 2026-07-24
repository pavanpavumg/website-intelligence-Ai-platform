import pytest
from datetime import datetime, timezone
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.base import Base
from app.models import (
    Analysis,
    WebsiteSnapshot,
    CompetitorModel,
    ReportModel,
    CrawlResultModel,
    JobModel,
    UserModel,
    AuditLogModel,
)
from app.models.enums import AnalysisStatus


def test_metadata_compiles():
    # SQLite in-memory test setup
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    
    Session = sessionmaker(bind=engine)
    session = Session()

    # 1. Create analysis
    analysis = Analysis(
        target_url="https://example.com",
        status=AnalysisStatus.COMPLETED,
        overall_score=95.5
    )
    session.add(analysis)
    session.commit()

    # 2. Link snapshot
    snapshot = WebsiteSnapshot(
        analysis_id=analysis.id,
        title="Example title",
        description="Demo",
        html="<html><body>Demo</body></html>",
        markdown="Demo"
    )
    session.add(snapshot)

    # 3. Add Crawl Result
    crawl_res = CrawlResultModel(
        analysis_id=analysis.id,
        status="success",
        provider="firecrawl",
        root_url="https://example.com",
        total_pages=5,
        started_at=datetime.now(timezone.utc),
        completed_at=datetime.now(timezone.utc)
    )
    session.add(crawl_res)

    # 4. Add Report
    report = ReportModel(
        analysis_id=analysis.id,
        summary="Summary text",
        strengths=["SEO"],
        weaknesses=[],
        recommendations=[]
    )
    session.add(report)

    # 5. Add Competitor
    competitor = CompetitorModel(
        analysis_id=analysis.id,
        domain="competitor.com",
        name="Competitor",
        competitor_type="direct",
        confidence=0.9
    )
    session.add(competitor)

    # 6. Add Job
    job = JobModel(
        analysis_id=analysis.id,
        status="completed",
        task_id="task-123",
        job_type="analysis"
    )
    session.add(job)

    # 7. Add Audit Log
    audit = AuditLogModel(
        analysis_id=analysis.id,
        actor="system",
        action="create"
    )
    session.add(audit)

    # 8. Add User
    user = UserModel(
        email="test@user.com",
        hashed_password="password123"
    )
    session.add(user)

    session.commit()

    # Refresh and assert relationship mappings
    session.refresh(analysis)
    assert analysis.snapshot is not None
    assert analysis.snapshot.title == "Example title"
    assert len(analysis.crawl_results) == 1
    assert analysis.report.summary == "Summary text"
    assert len(analysis.competitors) == 1
    assert len(analysis.jobs) == 1
    assert len(analysis.audit_logs) == 1
    
    # Assert user
    queried_user = session.query(UserModel).filter_by(email="test@user.com").first()
    assert queried_user is not None
    assert queried_user.hashed_password == "password123"

    # Test Cascade Delete
    session.delete(analysis)
    session.commit()

    # Ensure related models are deleted (or set null for jobs/audit_logs)
    assert session.query(WebsiteSnapshot).filter_by(analysis_id=analysis.id).first() is None
    assert session.query(ReportModel).filter_by(analysis_id=analysis.id).first() is None
    assert session.query(CompetitorModel).filter_by(analysis_id=analysis.id).first() is None
    
    # Jobs and audit logs should set analysis_id to None due to ON DELETE SET NULL
    db_job = session.query(JobModel).filter_by(task_id="task-123").first()
    assert db_job is not None
    assert db_job.analysis_id is None
