import pytest

from app.services.intelligence.models import WebsiteSnapshot
from app.services.intelligence.technology_detector import TechnologyDetector


@pytest.mark.asyncio
async def test_detect_react_and_next():

    snapshot = WebsiteSnapshot(
        url="https://example.com",
        domain="example.com",
        raw_content="""
        __NEXT_DATA__
        react-dom
        /_next/static
        tailwindcss
        """,
    )

    detector = TechnologyDetector()

    result = await detector.detect(snapshot)

    names = {tech.name for tech in result.technologies}

    assert "Next.js" in names
    assert "React" in names
    assert "Tailwind CSS" in names
