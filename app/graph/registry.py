from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class NodeSpec:
    name: str
    description: str
    depends_on: tuple[str, ...]
    optional: bool  # True if this node can meaningfully produce an empty/skipped result


NODE_REGISTRY: dict[str, NodeSpec] = {
    "crawl": NodeSpec("crawl", "Crawl the target website", depends_on=(), optional=False),
    "content": NodeSpec("content", "Normalize crawled content", depends_on=("crawl",), optional=False),
    "feature": NodeSpec("feature", "Detect business capabilities", depends_on=("content",), optional=True),
    "technology": NodeSpec("technology", "Detect frameworks/services", depends_on=("content",), optional=True),
    "seo": NodeSpec("seo", "Score technical SEO", depends_on=("content",), optional=True),
    "performance": NodeSpec("performance", "Benchmark page performance", depends_on=(), optional=True),
    "competitor_discovery": NodeSpec("competitor_discovery", "Find competitor domains", depends_on=(), optional=True),
    "competitor_crawl": NodeSpec(
        "competitor_crawl", "Crawl discovered competitors", depends_on=("competitor_discovery",), optional=True
    ),
    "comparison": NodeSpec(
        "comparison",
        "Compare target against competitors",
        depends_on=("feature", "technology", "seo", "performance", "competitor_crawl"),
        optional=True,
    ),
    "ai_insight": NodeSpec("ai_insight", "Generate AI-written summary", depends_on=("comparison",), optional=True),
    "report": NodeSpec("report", "Produce the final structured report", depends_on=(), optional=False),
}
