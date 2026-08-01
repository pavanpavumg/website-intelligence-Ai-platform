"""
SEO Analysis Engine.
"""

from __future__ import annotations

import json
import re
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup
import httpx
from loguru import logger

from app.services.intelligence.models import WebsiteSnapshot
from .seo_models import SEOAudit, SEOIssue


class SEOAnalyzer:
    """
    Performs technical SEO analysis.
    """

    async def analyze(self, snapshot: WebsiteSnapshot) -> SEOAudit:
        logger.info("Analyzing SEO for {}", snapshot.domain)

        current_url = str(snapshot.url)
        parsed_url = urlparse(current_url)
        base_url = f"{parsed_url.scheme}://{parsed_url.netloc}"

        html = snapshot.metadata.get("html") if (snapshot.metadata and isinstance(snapshot.metadata, dict)) else ""
        if not html:
            html = ""
        
        soup = BeautifulSoup(html, "html.parser")

        # 1. Title Check
        title = soup.title.string.strip() if soup.title and soup.title.string else None
        if not title and hasattr(snapshot, "title") and snapshot.title:
            title = snapshot.title
        title_tag = soup.title
        title_evidence = str(title_tag) if title_tag else (f"<title>{title}</title>" if title else None)

        # 2. Description Check
        meta_desc_tag = soup.find("meta", attrs={"name": re.compile(r"^description$", re.I)})
        meta_desc = meta_desc_tag.get("content") if meta_desc_tag else None
        if not meta_desc and hasattr(snapshot, "description") and snapshot.description:
            meta_desc = snapshot.description
        desc_evidence = str(meta_desc_tag) if meta_desc_tag else None

        # 3. Heading check
        h1_count = len(soup.find_all("h1"))
        h2_count = len(soup.find_all("h2"))

        # 4. Canonical Audit
        canon_info = self._detect_canonical(soup, current_url)

        # 5. Structured Data Audit
        struct_info = self._detect_structured_data(soup)

        # 6. Robots.txt Audit
        robots_info = await self._check_robots_txt(base_url)

        # 7. Sitemap Audit (Separated from HTML sitemap tags)
        sitemap_info = await self._validate_sitemap(robots_info["sitemap_urls"], base_url)

        # Print debug logging as requested in Task 2
        logger.info(
            f"\nWebsite: {current_url}\n"
            f"HTML received: {'Yes' if html else 'No'}\n"
            f"Head found: {'Yes' if soup.head else 'No'}\n"
            f"Canonical found: {'Yes' if canon_info['exists'] else 'No'}\n"
            f"Canonical URL: {canon_info['url']}\n"
            f"Structured Data Count: {struct_info['count']}\n"
            f"Robots: {'Found' if robots_info['exists'] else 'Not Found'}\n"
            f"Sitemap: {'Found' if sitemap_info['exists'] else 'Not Found'}"
        )

        # 8. Score Calculation (Unified scoring checklist)
        score = 100
        issues = []
        recommendations = []

        if not title:
            score -= 20
            issues.append(SEOIssue(title="Missing title", description="No HTML title tag detected.", severity="high"))
        elif len(title) < 30 or len(title) > 60:
            score -= 5
            recommendations.append("Keep title length between 50-60 characters.")

        if not meta_desc:
            score -= 15
            issues.append(SEOIssue(title="Missing meta description", description="No meta description tag detected.", severity="medium"))
        elif len(meta_desc) < 120 or len(meta_desc) > 160:
            score -= 5
            recommendations.append("Ensure descriptions remain under 160 characters.")

        if not canon_info["exists"]:
            score -= 15
            issues.append(SEOIssue(title="Missing canonical URL", description="No canonical link tag detected in head.", severity="high"))
            recommendations.append("Add a unique rel=canonical tag referencing the main page URL.")

        if not struct_info["count"]:
            score -= 15
            issues.append(SEOIssue(title="Missing Structured Data", description="No application/ld+json schema scripts found.", severity="medium"))
            recommendations.append("Inject LocalBusiness schema detailing corporate contact numbers and clinic address.")

        if not robots_info["exists"]:
            score -= 10
            issues.append(SEOIssue(title="Missing robots.txt", description="robots.txt configuration file is not present.", severity="medium"))
            recommendations.append("Maintain open indexing permissions.")
        elif not robots_info["allows_crawling"]:
            score -= 15
            issues.append(SEOIssue(title="Crawling Disallowed", description="robots.txt file disallows search engine indexing.", severity="high"))
            recommendations.append("Fix robots.txt Disallow rule to allow crawler access.")

        if not sitemap_info["exists"]:
            score -= 10
            issues.append(SEOIssue(title="Missing sitemap", description="Sitemap XML file is not available or registered in robots.txt.", severity="medium"))
            recommendations.append("Generate sitemap.xml listing all services routes and submit to search consoles.")

        score = max(0, score)

        # Build SEOAudit payload
        audit = SEOAudit(
            score=score,
            issues=issues,
            recommendations=recommendations,
            canonical=canon_info,
            structured_data=struct_info,
            robots=robots_info,
            sitemap=sitemap_info,
            title_evidence=title_evidence,
            desc_evidence=desc_evidence
        )

        return audit

    def _detect_canonical(self, soup: BeautifulSoup, current_url: str) -> dict:
        for link in soup.find_all("link"):
            rel = link.get("rel")
            if not rel:
                continue
            rel_list = [r.strip().lower() for r in (rel if isinstance(rel, list) else [rel])]
            if "canonical" in rel_list:
                href = link.get("href")
                if href:
                    href_trimmed = href.strip()
                    if href_trimmed:
                        # Validate and join url
                        resolved = urljoin(current_url, href_trimmed)
                        return {
                            "exists": True,
                            "url": resolved,
                            "source": "head",
                            "evidence": str(link)
                        }
        return {
            "exists": False,
            "url": None,
            "source": "head",
            "evidence": None
        }

    def _detect_structured_data(self, soup: BeautifulSoup) -> dict:
        types = []
        count = 0
        scripts = soup.find_all("script", attrs={"type": "application/ld+json"})
        for script in scripts:
            try:
                content = script.string
                if content:
                    data = json.loads(content.strip())
                    count += 1
                    
                    def extract_types(obj):
                        if isinstance(obj, dict):
                            t = obj.get("@type")
                            if isinstance(t, str):
                                types.append(t)
                            elif isinstance(t, list):
                                types.extend(t)
                            for v in obj.values():
                                extract_types(v)
                        elif isinstance(obj, list):
                            for item in obj:
                                extract_types(item)

                    extract_types(data)
            except Exception:
                pass

        evidence = None
        if scripts:
            evidence = str(scripts[0])
            if len(scripts) > 1:
                evidence += f" (+ {len(scripts)-1} other schemas)"

        return {
            "status": "PASS" if count > 0 else "FAIL",
            "count": count,
            "types": list(set(types)),
            "evidence": evidence
        }

    async def _check_robots_txt(self, base_url: str) -> dict:
        robots_url = f"{base_url}/robots.txt"
        exists = False
        allows_crawling = True
        sitemap_urls = []
        crawl_delay = None
        user_agents = []

        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(robots_url, follow_redirects=True)
                if resp.status_code == 200:
                    exists = True
                    lines = resp.text.splitlines()
                    current_agent = None
                    for line in lines:
                        line = line.strip()
                        if not line or line.startswith("#"):
                            continue
                        parts = line.split(":", 1)
                        if len(parts) < 2:
                            continue
                        key = parts[0].strip().lower()
                        val = parts[1].strip()

                        if key == "user-agent":
                            current_agent = val.lower()
                            user_agents.append(val)
                        elif key == "sitemap":
                            sitemap_urls.append(val)
                        elif key == "crawl-delay":
                            try:
                                crawl_delay = float(val)
                            except ValueError:
                                pass
                        elif key == "disallow":
                            if (current_agent == "*" or not current_agent) and val == "/":
                                allows_crawling = False
        except Exception as e:
            logger.warning(f"Error checking robots.txt from {robots_url}: {e}")

        return {
            "status": "PASS" if exists else "FAIL",
            "exists": exists,
            "url": robots_url if exists else None,
            "allows_crawling": allows_crawling,
            "contains_sitemap": len(sitemap_urls) > 0,
            "crawl_delay": crawl_delay,
            "user_agents": list(set(user_agents)),
            "sitemap_urls": sitemap_urls
        }

    async def _validate_sitemap(self, sitemap_urls: list[str], base_url: str) -> dict:
        urls_to_try = list(sitemap_urls)
        if not urls_to_try:
            urls_to_try = [f"{base_url}/sitemap.xml", f"{base_url}/sitemap_index.xml"]

        for s_url in urls_to_try:
            try:
                async with httpx.AsyncClient(timeout=5.0) as client:
                    resp = await client.get(s_url, follow_redirects=True)
                    if resp.status_code == 200:
                        last_modified = None
                        if "Last-Modified" in resp.headers:
                            last_modified = resp.headers["Last-Modified"]
                        else:
                            match = re.search(r"<lastmod>(.*?)</lastmod>", resp.text, re.IGNORECASE)
                            if match:
                                last_modified = match.group(1).strip()
                        return {
                            "status": "PASS",
                            "exists": True,
                            "url": s_url,
                            "last_modified": last_modified
                        }
            except Exception as e:
                logger.warning(f"Error validating sitemap at {s_url}: {e}")

        return {
            "status": "FAIL",
            "exists": False,
            "url": None,
            "last_modified": None
        }
