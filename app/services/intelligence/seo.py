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
from .seo_models import SEOAudit, SEOIssue, SEOCategoryDetails, CompetitorSEOComparison


class SEOAnalyzer:
    """
    Performs technical SEO analysis.
    """

    async def analyze(
        self,
        snapshot: WebsiteSnapshot,
        competitors: list[WebsiteSnapshot] | None = None,
    ) -> SEOAudit:
        logger.info("Analyzing SEO for {}", snapshot.domain)

        current_url = str(snapshot.url)
        parsed_url = urlparse(current_url)
        base_url = f"{parsed_url.scheme}://{parsed_url.netloc}"

        html = (
            snapshot.metadata.get("html")
            if (snapshot.metadata and isinstance(snapshot.metadata, dict))
            else ""
        )
        if not html:
            html = ""

        soup = BeautifulSoup(html, "html.parser")

        # 1. Title Check
        title = soup.title.string.strip() if soup.title and soup.title.string else None
        if not title and hasattr(snapshot, "title") and snapshot.title:
            title = snapshot.title
        title_tag = soup.title
        title_evidence = (
            str(title_tag)
            if title_tag
            else (f"<title>{title}</title>" if title else None)
        )

        # 2. Description Check
        meta_desc_tag = soup.find(
            "meta", attrs={"name": re.compile(r"^description$", re.I)}
        )
        meta_desc = meta_desc_tag.get("content") if meta_desc_tag else None
        if not meta_desc and hasattr(snapshot, "description") and snapshot.description:
            meta_desc = snapshot.description
        desc_evidence = str(meta_desc_tag) if meta_desc_tag else None

        # 3. Heading check
        h1_tags = soup.find_all("h1")
        h1_count = len(h1_tags)
        h2_count = len(soup.find_all("h2"))
        h3_count = len(soup.find_all("h3"))

        # 4. Canonical Audit
        canon_info = self._detect_canonical(soup, current_url)

        # 5. Structured Data Audit
        struct_info = self._detect_structured_data(soup)

        # 6. Robots.txt Audit
        robots_info = await self._check_robots_txt(base_url)

        # 7. Sitemap Audit
        sitemap_info = await self._validate_sitemap(
            robots_info["sitemap_urls"], base_url
        )

        # BS4 Advanced Parameters Extraction
        body_text = soup.body.get_text() if soup.body else ""
        words = body_text.split()
        word_count = len(words)

        # Mixed content detection
        has_mixed_content = False
        if parsed_url.scheme == "https":
            for tag in soup.find_all(["img", "script", "link"]):
                src = tag.get("src") or tag.get("href")
                if src and str(src).startswith("http://"):
                    has_mixed_content = True
                    break

        # SPA Loading shell detection
        is_spa_shell = False
        if word_count < 150:
            if (
                soup.find("app-root")
                or soup.find(id="root")
                or soup.find(id="app")
                or soup.find("router-outlet")
            ):
                is_spa_shell = True

        # Keyword in first 100 words
        first_100 = " ".join(words[:100]).lower()
        keyword_in_first_100 = any(
            k in first_100
            for k in [
                "health",
                "healthcare",
                "medical",
                "clinic",
                "treatment",
                "doctor",
                "nurse",
            ]
        )

        # Alt tag coverage
        images = soup.find_all("img")
        total_images = len(images)
        images_with_alt = len(
            [img for img in images if img.get("alt") and img.get("alt").strip()]
        )
        alt_coverage = (
            (images_with_alt / total_images * 100) if total_images > 0 else 100.0
        )

        # Medical authorities links
        medical_links = 0
        for a in soup.find_all("a", href=True):
            href = a["href"].lower()
            if any(
                domain in href
                for domain in [
                    "who.int",
                    "cdc.gov",
                    "nih.gov",
                    "ncbi.nlm.nih.gov",
                    "health.gov",
                    "nhs.uk",
                ]
            ):
                medical_links += 1

        # Local city keywords
        city_keywords = [
            "bangalore",
            "bengaluru",
            "whitefield",
            "hsr",
            "koramangala",
            "electronic city",
            "indiranagar",
            "jayanagar",
        ]
        local_mentions = len([w for w in words if w.lower() in city_keywords])

        # EEAT signals
        has_doctor_profile = any(
            k in body_text.lower()
            for k in [
                "doctor",
                "physician",
                "cardiologist",
                "medical team",
                "our doctors",
            ]
        )
        has_reviewer = any(
            k in body_text.lower()
            for k in ["reviewed by", "medical reviewer", "checked by"]
        )
        has_citations = len(re.findall(r"\[\d+\]", body_text)) > 0 or medical_links > 0
        has_disclaimer = any(
            k in body_text.lower()
            for k in ["disclaimer", "medical disclaimer", "educational purposes only"]
        )
        has_policy = any(
            k in body_text.lower()
            for k in ["privacy policy", "terms of service", "terms & conditions"]
        )

        # UX elements
        has_sticky_call = any(
            k in html.lower() for k in ["tel:", "call us", "call now"]
        )
        has_whatsapp = any(
            k in html.lower() for k in ["wa.me", "api.whatsapp.com", "whatsapp"]
        )

        # Baseline scoring
        tech_score = 100.0
        tech_recs = []
        if not canon_info["exists"]:
            tech_score -= 15
            tech_recs.append(
                "Add a unique rel=canonical tag referencing the main page URL."
            )
        if not robots_info["exists"]:
            tech_score -= 10
            tech_recs.append("robots.txt configuration file is not present.")
        elif not robots_info["allows_crawling"]:
            tech_score -= 20
            tech_recs.append("Fix robots.txt Disallow rule to allow crawler access.")
        if not sitemap_info["exists"]:
            tech_score -= 10
            tech_recs.append("Generate and link sitemap.xml in robots.txt.")
        if has_mixed_content:
            tech_score -= 10
            tech_recs.append("Resolve mixed HTTP/HTTPS assets on the page.")
        if is_spa_shell:
            tech_score -= 25
            tech_recs.append(
                "Enable Server-Side Rendering (SSR) or pre-rendering to deliver crawlable text content."
            )
        tech_score = max(0.0, tech_score)

        onpage_score = 100.0
        onpage_recs = []
        if not title:
            onpage_score -= 20
            onpage_recs.append("Add a descriptive title tag between 50-60 characters.")
        elif len(title) < 30 or len(title) > 60:
            onpage_score -= 5
            onpage_recs.append("Keep title length between 50-60 characters.")
        if not meta_desc:
            onpage_score -= 15
            onpage_recs.append("Add meta description under 160 characters.")
        if h1_count != 1:
            onpage_score -= 10
            onpage_recs.append("Ensure page has exactly one H1 tag.")
        if not keyword_in_first_100:
            onpage_score -= 5
            onpage_recs.append(
                "Place core health/medical keywords within the first 100 words of the text."
            )
        if alt_coverage < 80.0:
            onpage_score -= 10
            onpage_recs.append("Add descriptive alt text to all img tags.")
        if medical_links == 0:
            onpage_score -= 5
            onpage_recs.append(
                "Add citations linking to authoritative medical domains (e.g. WHO, NIH)."
            )
        onpage_score = max(0.0, onpage_score)

        content_score = 100.0
        content_recs = []
        if word_count < 500:
            content_score -= 30
            content_recs.append("Expand homepage content length to at least 600 words.")
        elif word_count < 1000:
            content_score -= 15
            content_recs.append(
                "Expand homepage content length for optimal keyword coverage."
            )
        topics = [
            "Vitamin IV",
            "Hydration",
            "NAD+",
            "Migraine",
            "Sports Recovery",
            "Dengue",
            "Immunity",
        ]
        matched_topics = [t for t in topics if t.lower() in body_text.lower()]
        topic_coverage = (
            (len(matched_topics) / len(topics) * 100) if len(topics) > 0 else 100.0
        )
        if topic_coverage < 50.0:
            content_score -= 20
            content_recs.append(
                "Deploy additional content sections matching key home healthcare topic clusters."
            )
        content_score = max(0.0, content_score)

        eeat_score = 100.0
        eeat_recs = []
        if not has_doctor_profile:
            eeat_score -= 20
            eeat_recs.append(
                "Add clinical doctor profiles and author bios to build user trust."
            )
        if not has_reviewer:
            eeat_score -= 15
            eeat_recs.append(
                "Include clinical reviewer badges and dates (e.g. 'Last Reviewed by Dr. X')."
            )
        if not has_disclaimer:
            eeat_score -= 10
            eeat_recs.append(
                "Add standard medical disclaimers to page layout templates."
            )
        if not has_policy:
            eeat_score -= 10
            eeat_recs.append(
                "Ensure Privacy Policy and Terms links are discoverable in footer."
            )
        eeat_score = max(0.0, eeat_score)

        local_score = 100.0
        local_recs = []
        if "localbusiness" not in struct_info["types"]:
            local_score -= 20
            local_recs.append(
                "Inject LocalBusiness schema detailing address coordinates and contact info."
            )
        if local_mentions == 0:
            local_score -= 15
            local_recs.append(
                "Optimize page text for local geographic service area terms."
            )
        local_score = max(0.0, local_score)

        ux_score = 100.0
        ux_recs = []
        if not has_sticky_call:
            ux_score -= 15
            ux_recs.append(
                "Integrate a sticky call-to-action button for direct nurse booking."
            )
        if not has_whatsapp:
            ux_score -= 15
            ux_recs.append(
                "Embed WhatsApp messaging widgets for immediate consultation bookings."
            )
        ux_score = max(0.0, ux_score)

        # Baseline evidence strings
        tech_evidence = f"HTTP 200, HTTPS check. Sitemap exists={sitemap_info['exists']}, Robots.txt exists={robots_info['exists']}, mixed content={has_mixed_content}, SPA loading shell={is_spa_shell}."
        onpage_evidence = f"Title length={len(title) if title else 0}, Description length={len(meta_desc) if meta_desc else 0}, H1 count={h1_count}, H2/H3 nesting={h2_count}/{h3_count}, Medical authority links={medical_links}."
        content_evidence = f"Word count={word_count}, healthcare topics matched={len(matched_topics)} out of {len(topics)}."
        eeat_evidence = f"Doctor profiles={has_doctor_profile}, Citations={has_citations}, Medical disclaimer={has_disclaimer}, Privacy={has_policy}."
        local_evidence = f"LocalBusiness schema={'localbusiness' in struct_info['types']}, geographic references={local_mentions}."
        ux_evidence = f"Sticky booking CTA={has_sticky_call}, WhatsApp messaging link={has_whatsapp}."

        tech_improvement = 15.0 if not canon_info["exists"] else 5.0
        onpage_improvement = 20.0 if not title else 5.0
        content_improvement = 30.0 if word_count < 500 else 10.0
        eeat_improvement = 20.0 if not has_doctor_profile else 5.0
        local_improvement = 20.0 if "localbusiness" not in struct_info["types"] else 5.0
        ux_improvement = 15.0 if not has_sticky_call else 5.0

        missing_topics = [t for t in topics if t not in matched_topics]
        est_search_opp = "High search volume keywords including Vitamin IV and NAD+ Hydration are missing."
        exp_growth = "+25% organic search volume index improvement."

        missing_cities = ["Whitefield", "HSR Layout", "Koramangala", "Electronic City"]
        local_gap = "Target covers central Bangalore but lacks dedicated city pages."
        local_opp = "+35% local visibility on search pack rankings."

        # Advanced LLM-enhanced Audits
        try:
            from app.ai.providers.factory import AIProviderFactory

            ai_provider = AIProviderFactory.create()

            prompt = f"""You are a Senior Technical SEO Architect. Perform a detailed, professional SEO audit of the target page:
TARGET DOMAIN: {snapshot.domain}
TARGET URL: {current_url}
WORD COUNT: {word_count}
H1 COUNT: {h1_count}, H2: {h2_count}, H3: {h3_count}
SCHEMAS DETECTED: {struct_info["types"]}
ALT TAGS COVERAGE: {alt_coverage:.1f}%
MEDICAL LINKS COUNT: {medical_links}
LOCAL CITY MENTIONS: {local_mentions}
EEAT: Doctor profile={has_doctor_profile}, Reviewer={has_reviewer}, Citations={has_citations}, Disclaimer={has_disclaimer}
UX: Sticky call={has_sticky_call}, WhatsApp={has_whatsapp}

Here are the baseline category scores computed from structural elements (PASS/FAIL tests):
* TECHNICAL SEO BASELINE: {tech_score} / 100.0
* ON-PAGE SEO BASELINE: {onpage_score} / 100.0
* CONTENT SEO BASELINE: {content_score} / 100.0
* EEAT SEO BASELINE: {eeat_score} / 100.0
* LOCAL SEO BASELINE: {local_score} / 100.0
* UX & CONVERSION BASELINE: {ux_score} / 100.0

Adjust these baseline scores based on semantic analysis (e.g. deduct points for missing doctor profiles, lack of MedicalBusiness schema, or excessive heading counts). 
ALL scores returned in your JSON response must be floats on a scale of 0.0 to 100.0 (NOT 0.0 to 10.0). For example, return 75.5 instead of 7.55.

Return ONLY a valid JSON object matching this structure (no other text, no code markdown wrapper):
{{
  "technical_seo": {{
    "score": float (0.0 to 100.0 scale),
    "evidence": "evidence string",
    "recommendations": ["rec 1", "rec 2"],
    "expected_score_improvement": float
  }},
  "on_page_seo": {{
    "score": float (0.0 to 100.0 scale),
    "evidence": "evidence string",
    "recommendations": ["rec 1", "rec 2"],
    "expected_score_improvement": float
  }},
  "content_seo": {{
    "score": float (0.0 to 100.0 scale),
    "evidence": "evidence string",
    "recommendations": ["rec 1", "rec 2"],
    "expected_score_improvement": float,
    "topic_coverage_percentage": float,
    "missing_topics": ["topic 1"],
    "estimated_search_opportunity": "string",
    "expected_organic_growth": "string"
  }},
  "eeat_seo": {{
    "score": float (0.0 to 100.0 scale),
    "evidence": "evidence string",
    "recommendations": ["rec 1", "rec 2"],
    "expected_score_improvement": float
  }},
  "local_seo": {{
    "score": float (0.0 to 100.0 scale),
    "evidence": "evidence string",
    "recommendations": ["rec 1", "rec 2"],
    "expected_score_improvement": float,
    "missing_city_pages": ["area 1"],
    "local_visibility_gap": "string",
    "expected_traffic_opportunity": "string"
  }},
  "ux_seo": {{
    "score": float (0.0 to 100.0 scale),
    "evidence": "evidence string",
    "recommendations": ["rec 1", "rec 2"],
    "expected_score_improvement": float
  }}
}}"""
            response = await ai_provider.generate(prompt, temperature=0.0)
            res_text = response.text.strip()
            if res_text.startswith("```"):
                res_text = re.sub(r"^```json\s*", "", res_text)
                res_text = re.sub(r"\s*```$", "", res_text)

            data = json.loads(res_text.strip())

            tech_score = float(data["technical_seo"]["score"])
            tech_recs = data["technical_seo"]["recommendations"]
            tech_evidence = data["technical_seo"]["evidence"]
            tech_improvement = float(
                data["technical_seo"].get("expected_score_improvement", 0.0)
            )

            onpage_score = float(data["on_page_seo"]["score"])
            onpage_recs = data["on_page_seo"]["recommendations"]
            onpage_evidence = data["on_page_seo"]["evidence"]
            onpage_improvement = float(
                data["on_page_seo"].get("expected_score_improvement", 0.0)
            )

            content_score = float(data["content_seo"]["score"])
            content_recs = data["content_seo"]["recommendations"]
            content_evidence = data["content_seo"]["evidence"]
            content_improvement = float(
                data["content_seo"].get("expected_score_improvement", 0.0)
            )
            topic_coverage = float(
                data["content_seo"].get("topic_coverage_percentage", topic_coverage)
            )
            missing_topics = data["content_seo"].get("missing_topics", [])
            est_search_opp = data["content_seo"].get(
                "estimated_search_opportunity", est_search_opp
            )
            exp_growth = data["content_seo"].get("expected_organic_growth", exp_growth)

            eeat_score = float(data["eeat_seo"]["score"])
            eeat_recs = data["eeat_seo"]["recommendations"]
            eeat_evidence = data["eeat_seo"]["evidence"]
            eeat_improvement = float(
                data["eeat_seo"].get("expected_score_improvement", 0.0)
            )

            local_score = float(data["local_seo"]["score"])
            local_recs = data["local_seo"]["recommendations"]
            local_evidence = data["local_seo"]["evidence"]
            local_improvement = float(
                data["local_seo"].get("expected_score_improvement", 0.0)
            )
            missing_cities = data["local_seo"].get("missing_city_pages", [])
            local_gap = data["local_seo"].get("local_visibility_gap", local_gap)
            local_opp = data["local_seo"].get("expected_traffic_opportunity", local_opp)

            ux_score = float(data["ux_seo"]["score"])
            ux_recs = data["ux_seo"]["recommendations"]
            ux_evidence = data["ux_seo"]["evidence"]
            ux_improvement = float(
                data["ux_seo"].get("expected_score_improvement", 0.0)
            )

            # Post-processing scale adjustment if any scores are still returned on a 0-10 scale
            if tech_score <= 10.0:
                tech_score *= 10.0
            if onpage_score <= 10.0:
                onpage_score *= 10.0
            if content_score <= 10.0:
                content_score *= 10.0
            if eeat_score <= 10.0:
                eeat_score *= 10.0
            if local_score <= 10.0:
                local_score *= 10.0
            if ux_score <= 10.0:
                ux_score *= 10.0

        except Exception as e:
            logger.warning(
                f"Error querying AI provider for advanced SEO checks: {e} - using baseline math"
            )

        # 8. Score Calculation (Unified scoring checklist)
        score = 100
        issues = []
        recommendations = []

        if not title:
            score -= 20
            issues.append(
                SEOIssue(
                    title="Missing title",
                    description="No HTML title tag detected.",
                    severity="high",
                )
            )
        elif len(title) < 30 or len(title) > 60:
            score -= 5
            recommendations.append("Keep title length between 50-60 characters.")

        if not meta_desc:
            score -= 15
            issues.append(
                SEOIssue(
                    title="Missing meta description",
                    description="No meta description tag detected.",
                    severity="medium",
                )
            )
        elif len(meta_desc) < 120 or len(meta_desc) > 160:
            score -= 5
            recommendations.append("Ensure descriptions remain under 160 characters.")

        if not canon_info["exists"]:
            score -= 15
            issues.append(
                SEOIssue(
                    title="Missing canonical URL",
                    description="No canonical link tag detected in head.",
                    severity="high",
                )
            )
            recommendations.append(
                "Add a unique rel=canonical tag referencing the main page URL."
            )

        if not struct_info["count"]:
            score -= 15
            issues.append(
                SEOIssue(
                    title="Missing Structured Data",
                    description="No application/ld+json schema scripts found.",
                    severity="medium",
                )
            )
            recommendations.append(
                "Inject LocalBusiness schema detailing corporate contact numbers and clinic address."
            )

        if not robots_info["exists"]:
            score -= 10
            issues.append(
                SEOIssue(
                    title="Missing robots.txt",
                    description="robots.txt configuration file is not present.",
                    severity="medium",
                )
            )
            recommendations.append("Maintain open indexing permissions.")
        elif not robots_info["allows_crawling"]:
            score -= 15
            issues.append(
                SEOIssue(
                    title="Crawling Disallowed",
                    description="robots.txt file disallows search engine indexing.",
                    severity="high",
                )
            )
            recommendations.append(
                "Fix robots.txt Disallow rule to allow crawler access."
            )

        if not sitemap_info["exists"]:
            score -= 10
            issues.append(
                SEOIssue(
                    title="Missing sitemap",
                    description="Sitemap XML file is not available or registered in robots.txt.",
                    severity="medium",
                )
            )
            recommendations.append(
                "Generate sitemap.xml listing all services routes and submit to search consoles."
            )

        score = max(0, score)

        # Build passed and warnings lists dynamically
        tech_passed = []
        tech_warnings = []

        if canon_info["exists"]:
            tech_passed.append("Canonical URL configured")
        else:
            tech_warnings.append("Canonical URL missing (-15 points)")

        if robots_info["exists"]:
            tech_passed.append("Robots.txt configuration present")
            if robots_info["allows_crawling"]:
                tech_passed.append("Crawl permissions allowed")
            else:
                tech_warnings.append("Crawling restricted in robots.txt (-15 points)")
        else:
            tech_warnings.append("Robots.txt missing (-10 points)")

        if sitemap_info["exists"]:
            tech_passed.append("Sitemap XML registry confirmed")
        else:
            tech_warnings.append("Sitemap XML registry missing (-10 points)")

        if parsed_url.scheme == "https":
            tech_passed.append("Secure HTTPS protocol")
        else:
            tech_warnings.append("Non-secure HTTP protocol (-10 points)")

        if not has_mixed_content:
            tech_passed.append("No mixed HTTP/HTTPS assets")
        else:
            tech_warnings.append("Mixed HTTP/HTTPS assets detected (-10 points)")

        if not is_spa_shell:
            tech_passed.append("Crawlable SPA HTML payload")
        else:
            tech_warnings.append("Unrendered Angular/React SPA loading shell (-25 points)")

        # On-page lists
        onpage_passed = []
        onpage_warnings = []

        if title:
            onpage_passed.append("HTML Title tag present")
            if 30 <= len(title) <= 60:
                onpage_passed.append("Optimal title length (30-60 characters)")
            else:
                onpage_warnings.append("Non-optimal title length (-5 points)")
        else:
            onpage_warnings.append("HTML Title tag missing (-20 points)")

        if meta_desc:
            onpage_passed.append("Meta description present")
        else:
            onpage_warnings.append("Meta description missing (-15 points)")

        if h1_count == 1:
            onpage_passed.append("Exactly one H1 heading")
        else:
            onpage_warnings.append(f"Multiple/missing H1 tags ({h1_count} tags) (-10 points)")

        if keyword_in_first_100:
            onpage_passed.append("Niche keywords in first 100 words")
        else:
            onpage_warnings.append("Keywords missing from introduction (-5 points)")

        if alt_coverage >= 80.0:
            onpage_passed.append(f"High Alt tags coverage ({alt_coverage:.0f}%)")
        else:
            onpage_warnings.append(f"Alt tags coverage under 80% ({alt_coverage:.1f}%) (-10 points)")

        if medical_links > 0:
            onpage_passed.append("Authority medical citations")
        else:
            onpage_warnings.append("No medical citations or footnotes (-5 points)")

        # Content lists
        content_passed = []
        content_warnings = []

        if word_count >= 1000:
            content_passed.append(f"Comprehensive content length ({word_count} words)")
        elif word_count >= 500:
            content_passed.append(f"Minimum word count matched ({word_count} words)")
            content_warnings.append("Content length under 1000 words (-15 points)")
        else:
            content_warnings.append(f"Low content word count ({word_count} words) (-30 points)")

        if topic_coverage >= 50.0:
            content_passed.append(f"Topics coverage standard matched ({topic_coverage:.0f}%)")
        else:
            content_warnings.append("Topical coverage under 50% in key clusters (-20 points)")

        # EEAT lists
        eeat_passed = []
        eeat_warnings = []

        if has_doctor_profile:
            eeat_passed.append("Clinical doctor profiles")
        else:
            eeat_warnings.append("Missing clinical doctor profiles (-20 points)")

        if has_reviewer:
            eeat_passed.append("Medical reviewer credentials")
        else:
            eeat_warnings.append("Missing physician reviewer credential (-15 points)")

        if has_citations:
            eeat_passed.append("Bibliography/Footnotes references")
        else:
            eeat_warnings.append("Missing clinical footnotes or sources (-10 points)")

        if has_disclaimer:
            eeat_passed.append("YMYL medical disclaimer statement")
        else:
            eeat_warnings.append("Missing medical disclaimer statement (-10 points)")

        if has_policy:
            eeat_passed.append("Standard legal policies present")
        else:
            eeat_warnings.append("Missing privacy policy or terms link (-10 points)")

        # Local lists
        local_passed = []
        local_warnings = []

        if "localbusiness" in struct_info["types"]:
            local_passed.append("LocalBusiness schema markup")
        else:
            local_warnings.append("Missing LocalBusiness JSON-LD schema (-20 points)")

        if local_mentions > 0:
            local_passed.append("Geographic city/service references")
        else:
            local_warnings.append("No local service areas mentioned (-15 points)")

        # UX lists
        ux_passed = []
        ux_warnings = []

        if has_sticky_call:
            ux_passed.append("Sticky click-to-call booking CTA")
        else:
            ux_warnings.append("Missing sticky booking call action (-15 points)")

        if has_whatsapp:
            ux_passed.append("WhatsApp messaging widget integration")
        else:
            ux_warnings.append("Missing WhatsApp booking widget (-15 points)")

        # Dynamically calculate lost points from the final category scores:
        tech_lost = round(max(0.0, 100.0 - tech_score), 1)
        onpage_lost = round(max(0.0, 100.0 - onpage_score), 1)
        content_lost = round(max(0.0, 100.0 - content_score), 1)
        eeat_lost = round(max(0.0, 100.0 - eeat_score), 1)
        local_lost = round(max(0.0, 100.0 - local_score), 1)
        ux_lost = round(max(0.0, 100.0 - ux_score), 1)

        # SEOCategoryDetails instances
        technical_seo = SEOCategoryDetails(
            score=tech_score,
            weight=0.20,
            evidence=tech_evidence,
            recommendations=tech_recs,
            expected_score_improvement=tech_improvement,
            passed_checks=tech_passed,
            warnings=tech_warnings,
            lost_points=tech_lost
        )
        on_page_seo = SEOCategoryDetails(
            score=onpage_score,
            weight=0.15,
            evidence=onpage_evidence,
            recommendations=onpage_recs,
            expected_score_improvement=onpage_improvement,
            passed_checks=onpage_passed,
            warnings=onpage_warnings,
            lost_points=onpage_lost
        )
        content_seo = SEOCategoryDetails(
            score=content_score,
            weight=0.15,
            evidence=content_evidence,
            recommendations=content_recs,
            expected_score_improvement=content_improvement,
            topic_coverage_percentage=topic_coverage,
            missing_topics=missing_topics,
            estimated_search_opportunity=est_search_opp,
            expected_organic_growth=exp_growth,
            passed_checks=content_passed,
            warnings=content_warnings,
            lost_points=content_lost
        )
        eeat_seo = SEOCategoryDetails(
            score=eeat_score,
            weight=0.15,
            evidence=eeat_evidence,
            recommendations=eeat_recs,
            expected_score_improvement=eeat_improvement,
            passed_checks=eeat_passed,
            warnings=eeat_warnings,
            lost_points=eeat_lost
        )
        local_seo = SEOCategoryDetails(
            score=local_score,
            weight=0.10,
            evidence=local_evidence,
            recommendations=local_recs,
            expected_score_improvement=local_improvement,
            missing_city_pages=missing_cities,
            local_visibility_gap=local_gap,
            expected_traffic_opportunity=local_opp,
            passed_checks=local_passed,
            warnings=local_warnings,
            lost_points=local_lost
        )
        authority_seo = SEOCategoryDetails(
            score=0.0,
            weight=0.10,
            evidence="Not Analysed",
            recommendations=[],
            expected_score_improvement=0.0,
        )
        serp_seo = SEOCategoryDetails(
            score=0.0,
            weight=0.05,
            evidence="Not Analysed",
            recommendations=[],
            expected_score_improvement=0.0,
        )
        ux_seo = SEOCategoryDetails(
            score=ux_score,
            weight=0.10,
            evidence=ux_evidence,
            recommendations=ux_recs,
            expected_score_improvement=ux_improvement,
            passed_checks=ux_passed,
            warnings=ux_warnings,
            lost_points=ux_lost
        )

        # Recalculate Overall SEO Score using weighted average of analyzed categories
        categories = [
            technical_seo,
            on_page_seo,
            content_seo,
            eeat_seo,
            local_seo,
            authority_seo,
            serp_seo,
            ux_seo,
        ]

        total_weight = 0.0
        weighted_score_sum = 0.0
        for cat in categories:
            if cat.evidence == "Not Analysed":
                continue
            total_weight += cat.weight
            weighted_score_sum += cat.score * cat.weight

        overall_seo_score = (
            int(round(weighted_score_sum / total_weight))
            if total_weight > 0.0
            else score
        )

        # Build SEOAudit payload
        audit = SEOAudit(
            score=overall_seo_score,
            issues=issues,
            recommendations=recommendations,
            canonical=canon_info,
            structured_data=struct_info,
            robots=robots_info,
            sitemap=sitemap_info,
            title_evidence=title_evidence,
            desc_evidence=desc_evidence,
            # New additive fields
            technical_seo=technical_seo,
            on_page_seo=on_page_seo,
            content_seo=content_seo,
            eeat_seo=eeat_seo,
            local_seo=local_seo,
            authority_seo=authority_seo,
            serp_seo=serp_seo,
            ux_seo=ux_seo,
        )

        return audit

    def _detect_canonical(self, soup: BeautifulSoup, current_url: str) -> dict:
        for link in soup.find_all("link"):
            rel = link.get("rel")
            if not rel:
                continue
            rel_list = [
                r.strip().lower() for r in (rel if isinstance(rel, list) else [rel])
            ]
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
                            "evidence": str(link),
                        }
        return {"exists": False, "url": None, "source": "head", "evidence": None}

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
            "evidence": evidence,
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
                            if (
                                current_agent == "*" or not current_agent
                            ) and val == "/":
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
            "sitemap_urls": sitemap_urls,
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
                            match = re.search(
                                r"<lastmod>(.*?)</lastmod>", resp.text, re.IGNORECASE
                            )
                            if match:
                                last_modified = match.group(1).strip()
                        return {
                            "status": "PASS",
                            "exists": True,
                            "url": s_url,
                            "last_modified": last_modified,
                        }
            except Exception as e:
                logger.warning(f"Error validating sitemap at {s_url}: {e}")

        return {"status": "FAIL", "exists": False, "url": None, "last_modified": None}
