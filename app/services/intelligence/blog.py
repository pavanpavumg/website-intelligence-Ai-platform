"""
Blog Discovery & Analysis Service.
"""

from __future__ import annotations

import re
import json
import datetime
from urllib.parse import urljoin, urlparse
from typing import Any
import httpx
from bs4 import BeautifulSoup
from loguru import logger

from app.services.crawler.manager import crawler_manager
from app.ai.providers.factory import AIProviderFactory


class BlogDiscoveryService:
    """
    Service responsible for discovering, extracting, and analyzing own-site blog posts.
    """

    def __init__(self):
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }

    def _is_blog_post_url(self, url: str, base_url: str) -> bool:
        """
        Determines if a URL represents a blog post page on the target domain.
        """
        try:
            parsed_base = urlparse(base_url)
            parsed_url = urlparse(url)

            resolved = urljoin(base_url, url)
            parsed_resolved = urlparse(resolved)

            base_netloc = parsed_base.netloc.lower().removeprefix("www.")
            resolved_netloc = parsed_resolved.netloc.lower().removeprefix("www.")

            if base_netloc != resolved_netloc:
                return False

            path = parsed_resolved.path
            if not path.startswith("/blog/"):
                return False

            clean_path = path.rstrip("/")
            if clean_path == "/blog":
                return False

            exclude_patterns = [
                r"/blog/page/\d+",
                r"/blog/category/.*",
                r"/blog/tag/.*",
                r"/blog/author/.*",
                r"/blog/archive/.*",
            ]

            if any(
                re.match(pattern, clean_path, re.IGNORECASE)
                for pattern in exclude_patterns
            ):
                return False

            return True
        except Exception:
            return False

    def _extract_sitemap_entries(self, xml_content: str) -> list[dict[str, str | None]]:
        """
        Extracts loc entries alongside lastmod dates from sitemap XML content.
        Works for both urlset and sitemapindex.
        """
        soup = BeautifulSoup(xml_content, "xml")
        entries = []
        for loc in soup.find_all("loc"):
            parent = loc.parent
            lastmod = parent.find("lastmod") if parent else None
            entries.append({
                "url": loc.text.strip(),
                "lastmod": lastmod.text.strip() if lastmod else None
            })
        return entries

    def _parse_date_to_date_obj(self, date_str: str | None) -> datetime.date | None:
        """
        Parses a date string in various common formats into a datetime.date object.
        Supports:
          - 2026-03-15
          - 2026/03/15
          - 15 Mar 2026
          - March 15, 2026
          - Tue, 15 Mar 2026
          - 2026-03-15T10:15:00Z
        """
        if not date_str or not isinstance(date_str, str):
            return None
            
        date_str = date_str.strip()
        if "T" in date_str and date_str[0].isdigit():
            date_str = date_str.split("T")[0]
            
        # Clean common delimiters
        cleaned = date_str.replace(",", " ").replace("/", "-").strip()
        
        # Try YYYY-MM-DD
        try:
            return datetime.datetime.strptime(cleaned, "%Y-%m-%d").date()
        except ValueError:
            pass

        # Try M-D-YYYY
        try:
            return datetime.datetime.strptime(cleaned, "%m-%d-%Y").date()
        except ValueError:
            pass
            
        tokens = cleaned.split()
        if len(tokens) >= 3:
            # Strip day-of-week header
            if len(tokens[0]) <= 4 and tokens[0].isalpha() and tokens[0].title() in ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]:
                tokens = tokens[1:]
                
            months = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
            months_full = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"]
            
            month_idx = None
            day = None
            year = None
            
            for t in tokens:
                t_lower = t.lower()
                if t_lower[:3] in months:
                    month_idx = months.index(t_lower[:3]) + 1
                elif t_lower in months_full:
                    month_idx = months_full.index(t_lower) + 1
                else:
                    # Check if token contains a 4-digit year starting with 19 or 20
                    year_match = re.search(r'(19|20)\d{2}', t)
                    if year_match:
                        year = int(year_match.group(0))
                    else:
                        # Extract digits to see if they make a valid day
                        digits = "".join(c for c in t if c.isdigit())
                        if digits:
                            val = int(digits)
                            if val <= 31:
                                day = val
                        
            if month_idx is not None and day is not None and year is not None:
                try:
                    return datetime.date(year, month_idx, day)
                except ValueError:
                    pass
                    
        return None

    def _is_within_date_range(self, lastmod: str | datetime.date | None, start_date: str | None, end_date: str | None) -> bool:
        """
        Helper that filters dates against a YYYY-MM-DD window using exact datetime.date comparison.
        """
        if not start_date and not end_date:
            return True
            
        # Parse start and end date objects
        start_obj = self._parse_date_to_date_obj(start_date)
        end_obj = self._parse_date_to_date_obj(end_date)
        
        # Parse lastmod to date object
        if isinstance(lastmod, datetime.date):
            lastmod_obj = lastmod
        else:
            lastmod_obj = self._parse_date_to_date_obj(lastmod)
            
        if not lastmod_obj:
            return False
            
        if start_obj and lastmod_obj < start_obj:
            return False
        if end_obj and lastmod_obj > end_obj:
            return False
            
        return True

    def _extract_rss_entries(self, xml_content: str) -> list[dict[str, str | None]]:
        """
        Parses standard RSS XML feed elements to extract links and dates.
        """
        soup = BeautifulSoup(xml_content, "xml")
        entries = []
        for item in soup.find_all("item"):
            link = item.find("link")
            pub_date = item.find("pubDate")
            date_str = None
            if pub_date:
                try:
                    from email.utils import parsedate_to_datetime
                    dt = parsedate_to_datetime(pub_date.text.strip())
                    date_str = dt.strftime("%Y-%m-%d")
                except Exception:
                    pass
            if link:
                entries.append({
                    "url": link.text.strip(),
                    "lastmod": date_str
                })
        return entries

    def _detect_pagination_template(self, soup: BeautifulSoup, index_url: str) -> str | None:
        """
        Inspects links on page 1 to detect the URL pattern for pagination.
        Returns a formatting template string like 'https://example.com/blog/page/{}/'
        """
        # Dynamic search: look for pagination keywords, extract the digits right after
        for a_tag in soup.find_all("a", href=True):
            href = a_tag["href"]
            resolved = urljoin(index_url, href)
            if urlparse(resolved).netloc == urlparse(index_url).netloc:
                for keyword in ["/page/", "page=", "p=", "pageNumber=", "pageIndex=", "start=", "/archive/page/"]:
                    if keyword in resolved:
                        m = re.search(rf'{re.escape(keyword)}(\d+)', resolved)
                        if m:
                            digit = m.group(1)
                            if digit != "1":
                                return resolved.replace(f"{keyword}{digit}", f"{keyword}{{}}")
        return None

    async def _parse_sitemap_recursive(
        self, sitemap_url: str, client: httpx.AsyncClient, depth: int = 1
    ) -> dict[str, dict[str, Any]]:
        """
        Layer 1 Recursive helper: parses XML sitemaps up to depth 3.
        """
        if depth > 3:
            return {}
        results = {}
        try:
            logger.info("Parsing sitemap XML: {} (depth={})", sitemap_url, depth)
            resp = await client.get(sitemap_url)
            if resp.status_code != 200:
                return {}
            
            soup = BeautifulSoup(resp.text, "xml")
            
            # 1. Check for nested sitemaps
            for sitemap_tag in soup.find_all("sitemap"):
                loc = sitemap_tag.find("loc")
                if loc:
                    nested_url = loc.text.strip()
                    nested_results = await self._parse_sitemap_recursive(nested_url, client, depth + 1)
                    results.update(nested_results)
            
            # 2. Check for url locations
            for url_tag in soup.find_all("url"):
                loc = url_tag.find("loc")
                if loc:
                    url = loc.text.strip()
                    lastmod = url_tag.find("lastmod")
                    changefreq = url_tag.find("changefreq")
                    priority = url_tag.find("priority")
                    
                    results[url] = {
                        "source": f"Layer 1 (Sitemap: {sitemap_url})",
                        "lastmod": lastmod.text.strip() if lastmod else None,
                        "changefreq": changefreq.text.strip() if changefreq else None,
                        "priority": priority.text.strip() if priority else None,
                    }
        except Exception as e:
            logger.warning("Error parsing sitemap {}: {}", sitemap_url, e)
        return results

    async def _discover_via_sitemaps(
        self, base_url: str, start_date: str | None, end_date: str | None, client: httpx.AsyncClient
    ) -> dict[str, dict[str, Any]]:
        """
        Layer 1 Sitemap Probing.
        """
        blog_sitemaps = [
            f"{base_url}/blog-sitemap.xml",
            f"{base_url}/sitemap-blog.xml",
            f"{base_url}/sitemap_blog.xml",
            f"{base_url}/sitemap.xml",
            f"{base_url}/sitemap_index.xml",
        ]
        results = {}
        for s_url in blog_sitemaps:
            sitemap_data = await self._parse_sitemap_recursive(s_url, client)
            for url, info in sitemap_data.items():
                if self._classify_url_as_blog(url, base_url):
                    # Check pre-crawl date window ONLY if lastmod is present
                    if info["lastmod"]:
                        if not self._is_within_date_range(info["lastmod"], start_date, end_date):
                            continue
                    results[url] = info
        return results

    async def _discover_via_feeds(
        self, base_url: str, start_date: str | None, end_date: str | None, client: httpx.AsyncClient
    ) -> dict[str, dict[str, Any]]:
        """
        Layer 2 RSS and Atom Feed Probing.
        """
        feeds = [
            f"{base_url}/feed/",
            f"{base_url}/rss/",
            f"{base_url}/rss.xml",
            f"{base_url}/atom.xml",
            f"{base_url}/blog/feed/",
            f"{base_url}/blog/rss.xml",
        ]
        results = {}
        for f_url in feeds:
            try:
                logger.info("Checking feed: {}", f_url)
                resp = await client.get(f_url)
                if resp.status_code != 200:
                    continue
                soup = BeautifulSoup(resp.text, "xml")
                
                # Check RSS
                for item in soup.find_all("item"):
                    link_tag = item.find("link")
                    pub_date = item.find("pubDate")
                    title_tag = item.find("title")
                    
                    url = link_tag.text.strip() if link_tag else None
                    if not url:
                        guid = item.find("guid")
                        if guid and guid.text.strip().startswith("http"):
                            url = guid.text.strip()
                    
                    if url:
                        date_str = None
                        if pub_date:
                            try:
                                from email.utils import parsedate_to_datetime
                                dt = parsedate_to_datetime(pub_date.text.strip())
                                date_str = dt.strftime("%Y-%m-%d")
                            except Exception:
                                pass
                        
                        # Pre-filter RSS entries before crawling
                        if date_str:
                            if not self._is_within_date_range(date_str, start_date, end_date):
                                continue
                                
                        results[url] = {
                            "source": f"Layer 2 (RSS: {f_url})",
                            "lastmod": date_str,
                            "title": title_tag.text.strip() if title_tag else None
                        }
                        
                # Check Atom
                for entry in soup.find_all("entry"):
                    link_tag = entry.find("link")
                    url = None
                    if link_tag:
                        url = link_tag.get("href") or link_tag.text.strip()
                    
                    pub_date = entry.find("published") or entry.find("updated")
                    title_tag = entry.find("title")
                    
                    if url:
                        date_str = None
                        if pub_date:
                            try:
                                date_str = pub_date.text.strip().split("T")[0]
                            except Exception:
                                pass
                        
                        # Pre-filter Atom entries before crawling
                        if date_str:
                            if not self._is_within_date_range(date_str, start_date, end_date):
                                continue
                                
                        results[url] = {
                            "source": f"Layer 2 (Atom: {f_url})",
                            "lastmod": date_str,
                            "title": title_tag.text.strip() if title_tag else None
                        }
            except Exception as e:
                logger.warning("Error checking feed {}: {}", f_url, e)
        return results

    def _extract_posts_from_index(self, soup: BeautifulSoup, base_url: str) -> list[tuple[str, str | None]]:
        """
        Extracts blog post links along with their visible card-level dates.
        """
        results = []
        seen = set()
        
        # 1. Search in article tags
        articles = soup.find_all("article")
        for art in articles:
            a_tag = art.find("a", href=True)
            if a_tag:
                url = urljoin(base_url, a_tag["href"])
                if self._classify_url_as_blog(url, base_url) and url not in seen:
                    # Find a date inside the same article tag
                    date_text = None
                    date_tag = art.find(["time", "span", "div", "p"], class_=lambda c: c and any(w in c.lower() for w in ["date", "time", "meta", "publish"]))
                    if not date_tag:
                        date_tag = art.find("time")
                    if date_tag:
                        date_text = date_tag.get_text(strip=True)
                    results.append((url, date_text))
                    seen.add(url)
                    
        # 2. Search in list items or div elements with post classes
        post_divs = soup.find_all(["div", "li", "section"], class_=lambda c: c and any(w in c.lower() for w in ["post-", "blog-", "entry-", "card-"]))
        for div in post_divs:
            a_tag = div.find("a", href=True)
            if a_tag:
                url = urljoin(base_url, a_tag["href"])
                if self._classify_url_as_blog(url, base_url) and url not in seen:
                    date_text = None
                    date_tag = div.find(["time", "span", "div", "p"], class_=lambda c: c and any(w in c.lower() for w in ["date", "time", "meta", "publish"]))
                    if not date_tag:
                        date_tag = div.find("time")
                    if date_tag:
                        date_text = date_tag.get_text(strip=True)
                    results.append((url, date_text))
                    seen.add(url)
                    
        # 3. Fallback: all anchor links on the page
        for a_tag in soup.find_all("a", href=True):
            url = urljoin(base_url, a_tag["href"])
            if self._classify_url_as_blog(url, base_url) and url not in seen:
                results.append((url, None))
                seen.add(url)
                
        return results

    async def _probe_blog_indices(self, base_url: str, client: httpx.AsyncClient) -> tuple[str, BeautifulSoup] | tuple[None, None]:
        """
        Layer 3 Blog Index Probing.
        """
        paths = ["/blog", "/blog/", "/articles", "/news", "/insights", "/resources", "/knowledge", "/learn"]
        for p in paths:
            url = f"{base_url.rstrip('/')}{p}"
            try:
                logger.info("Probing blog index candidate: {}", url)
                resp = await client.get(url)
                if resp.status_code == 200:
                    soup = BeautifulSoup(resp.text, "html.parser")
                    if len(soup.find_all("a")) > 5:
                        logger.success("Discovered active blog root: {}", url)
                        return url, soup
            except Exception as e:
                logger.warning("Failed probing path {}: {}", url, e)
        return None, None

    def _detect_infinite_scroll(self, soup: BeautifulSoup) -> dict[str, Any] | None:
        """
        Layer 5 Infinite Scroll Heuristic checking.
        """
        html_str = str(soup).lower()
        markers = ["load-more", "infinite-scroll", "data-next-page", "cursor=", "offset=", "next-page"]
        found = [m for m in markers if m in html_str]
        if found:
            return {
                "detected": True,
                "markers": found,
                "context": "Dynamic infinite scroll or AJAX pagination indicator found on page."
            }
        return None

    def _classify_url_as_blog(self, url: str, base_url: str) -> bool:
        """
        Layer 6 URL Classification heuristics.
        """
        if not self._is_blog_post_url(url, base_url):
            return False
            
        parsed = urlparse(url)
        path = parsed.path.lower()
        
        # Negative exclusions
        negatives = ["/privacy", "/contact", "/about", "/cart", "/login", "/service", "/category", "/tag", "/author/", "/page/", "/faq", "/terms", "/wp-content", "/wp-includes"]
        for neg in negatives:
            if neg in path:
                return False
                
        # Positive inclusions
        positives = ["/blog/", "/article/", "/news/", "/resources/", "/guides/", "/knowledge/", "/insights/"]
        for pos in positives:
            if pos in path:
                return True
                
        # Fallback: if it matches the domain and has standard path slugging, accept it
        return True

    def _extract_publish_date(self, soup: BeautifulSoup) -> str:
        """
        Extracts the article publish date from metadata or markup tags.
        """
        date_meta_tags = [
            {"name": "article:published_time"},
            {"property": "article:published_time"},
            {"name": "pubdate"},
            {"name": "publish-date"},
            {"name": "date"},
            {"property": "og:article:published_time"},
        ]
        for attrs in date_meta_tags:
            tag = soup.find("meta", attrs=attrs)
            if tag and tag.get("content"):
                return tag.get("content").strip()

        time_tag = soup.find("time")
        if time_tag:
            val = time_tag.get("datetime") or time_tag.text.strip()
            if val:
                return val

        return "not_available"

    def _clean_json_response(self, text: str) -> str:
        """
        Strips markdown code fences from LLM responses to ensure clean JSON load.
        """
        text = text.strip()
        if text.startswith("```"):
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]
        return text.strip().strip("`").strip()

    async def _extract_core_offerings_via_ai(self, homepage_text: str) -> list[str]:
        """
        Gemini call to dynamically extract the target's core service/product offerings.
        """
        prompt = f"""You are analyzing a target company website's homepage text.
Identify the top 4-8 core product categories or service offerings actively marketed on this page.
Be highly specific to their industry (e.g. "Gaming Laptops", "Physiotherapy Care", "IV Drips" instead of "Products" or "Services").

HOMEPAGE CONTENT:
{homepage_text[:5000]}

Respond with ONLY a JSON array of strings. Do not include markdown code block syntax or extra conversational text outside the array.
Example response: ["Laptops", "Enterprise Servers", "Support Plans"]"""

        try:
            provider = AIProviderFactory.create()
            resp = await provider.generate(prompt, temperature=0.0)
            cleaned = self._clean_json_response(resp.text)
            data = json.loads(cleaned)
            if isinstance(data, list):
                return [str(item) for item in data if item]
        except Exception as e:
            logger.warning(
                "Gemini core offerings extraction failed: {} - falling back to heuristics",
                e,
            )

        # Standard fallback values if AI fails
        return ["Products", "Services", "Solutions", "Support"]

    async def discover(
        self,
        target_url: str,
        max_blog_posts: int = 20,
        start_date: str | None = None,
        end_date: str | None = None,
        include_unknown_dates: bool = False,
    ) -> dict[str, Any]:
        """
        Phase 1: Discovers blog post URLs for a given target domain with optional date range filters.
        Executes a 6-layer discovery pipeline:
          Layer 1: Recursive Sitemap Parser
          Layer 2: RSS / Atom Feed Parser
          Layer 3: Blog Root Index Prober
          Layer 4: Pattern-Driven Pagination Crawler
          Layer 5: Infinite Scroll / AJAX Detector
          Layer 6: URL Classifier
        """
        parsed_target = urlparse(target_url)
        base_url = f"{parsed_target.scheme}://{parsed_target.netloc}"

        logger.info("Starting enterprise blog discovery for {}", base_url)

        discovered_posts_dates = {} # url -> lastmod_str
        discovery_evidence = {}     # url -> metadata dict
        total_pages_fetched = 0

        start_date_obj = self._parse_date_to_date_obj(start_date)
        end_date_obj = self._parse_date_to_date_obj(end_date)
        is_date_filtered = bool(start_date or end_date)

        async with httpx.AsyncClient(
            headers=self.headers, timeout=10.0, follow_redirects=True
        ) as client:
            # Stage 1: Try Layer 1 (Recursive XML Sitemaps)
            sitemap_results = await self._discover_via_sitemaps(base_url, start_date, end_date, client)
            if sitemap_results:
                logger.success("Layer 1 (Sitemap) discovered {} blog posts.", len(sitemap_results))
                for url, info in sitemap_results.items():
                    discovered_posts_dates[url] = info["lastmod"]
                    discovery_evidence[url] = info

            # Stage 2: Try Layer 2 (RSS/Atom Feeds)
            if not discovered_posts_dates:
                feed_results = await self._discover_via_feeds(base_url, start_date, end_date, client)
                if feed_results:
                    logger.success("Layer 2 (Feed) discovered {} blog posts.", len(feed_results))
                    for url, info in feed_results.items():
                        if self._classify_url_as_blog(url, base_url):
                            discovered_posts_dates[url] = info["lastmod"]
                            discovery_evidence[url] = info

            # Stage 3: Try Layer 3 (Blog Root Index Probing) & Layer 4 (Pagination) & Layer 5 (Infinite Scroll)
            if not discovered_posts_dates:
                index_url, index_soup = await self._probe_blog_indices(base_url, client)
                if index_url and index_soup:
                    # Layer 5: Detect infinite scroll markers
                    infinite_scroll_info = self._detect_infinite_scroll(index_soup)
                    if infinite_scroll_info:
                        logger.info("Layer 5 (Infinite Scroll) check: {}", infinite_scroll_info)
                    
                    # Extract root page (Page 1) links and card dates
                    root_entries = self._extract_posts_from_index(index_soup, base_url)
                    for url, card_date in root_entries:
                        discovered_posts_dates[url] = card_date
                        discovery_evidence[url] = {
                            "source": f"Layer 3 (Index Root: {index_url})",
                            "lastmod": card_date,
                            "infinite_scroll": infinite_scroll_info
                        }
                    
                    # Layer 4: Detect pagination template pattern
                    template = self._detect_pagination_template(index_soup, index_url)
                    if template:
                        logger.success("Layer 4 (Pagination) detected template: {}", template)
                        p = 2
                        max_pages = 35 # safety threshold
                        stop_pagination = False
                        while p <= max_pages and not stop_pagination:
                            page_url = template.format(p)
                            logger.info("Crawling fallback paginated index page {}: {}", p, page_url)
                            p_resp = await client.get(page_url)
                            total_pages_fetched += 1
                            if p_resp.status_code != 200:
                                break
                                
                            p_soup = BeautifulSoup(p_resp.text, "html.parser")
                            page_entries = self._extract_posts_from_index(p_soup, base_url)
                            page_posts_found = 0
                            page_dates = []
                            
                            for url, card_date in page_entries:
                                # Track parsed card date if present
                                parsed_card_date = self._parse_date_to_date_obj(card_date)
                                if parsed_card_date:
                                    page_dates.append(parsed_card_date)
                                
                                if url not in discovered_posts_dates:
                                    discovered_posts_dates[url] = card_date
                                    discovery_evidence[url] = {
                                        "source": f"Layer 4 (Pagination page {p}: {page_url})",
                                        "lastmod": card_date
                                    }
                                    page_posts_found += 1
                                    
                            # Check pagination stop condition
                            # "Stop pagination immediately once oldest_date_on_page < start_date"
                            if start_date_obj and page_dates:
                                oldest_date_on_page = min(page_dates)
                                if oldest_date_on_page < start_date_obj:
                                    logger.info("Oldest date on page {} ({}) is older than start_date {}. Stopping pagination.", p, oldest_date_on_page, start_date)
                                    stop_pagination = True

                            if page_posts_found == 0:
                                break
                            p += 1

        # Strict Date Range Filtering, Normalization & Accounting
        all_discovered = set(discovered_posts_dates.keys())
        valid_dates_count = 0
        inside_range_count = 0
        excluded_before_count = 0
        excluded_after_count = 0
        
        filtered_discover_urls = []
        for url in discovered_posts_dates:
            date_str = discovered_posts_dates[url]
            date_obj = self._parse_date_to_date_obj(date_str)
            if date_obj:
                valid_dates_count += 1
                is_valid = True
                if start_date_obj and date_obj < start_date_obj:
                    excluded_before_count += 1
                    is_valid = False
                if end_date_obj and date_obj > end_date_obj:
                    excluded_after_count += 1
                    is_valid = False
                    
                if is_valid:
                    # Verification assertion
                    if start_date_obj and date_obj < start_date_obj:
                        logger.warning("Validation warning: Post {} date {} is before start_date {}. Exclude.", url, date_obj, start_date)
                        continue
                    if end_date_obj and date_obj > end_date_obj:
                        logger.warning("Validation warning: Post {} date {} is after end_date {}. Exclude.", url, date_obj, end_date)
                        continue
                    inside_range_count += 1
                    filtered_discover_urls.append(url)
            else:
                # Date is unknown
                if include_unknown_dates:
                    filtered_discover_urls.append(url)
                elif not is_date_filtered:
                    filtered_discover_urls.append(url)

        # Sorting: Newest -> Oldest within range
        def get_discover_sort_key(u):
            d_obj = self._parse_date_to_date_obj(discovered_posts_dates[u])
            return d_obj if d_obj else datetime.date.min
            
        sorted_discover_urls = sorted(filtered_discover_urls, key=get_discover_sort_key, reverse=True)
        
        # Capping by max_blog_posts
        final_discover_urls = sorted_discover_urls[:max_blog_posts]
        
        # Log counts
        logger.info("Blog URLs discovered: {}", len(all_discovered))
        logger.info("URLs with valid dates: {}", valid_dates_count)
        logger.info("URLs inside requested range: {}", inside_range_count)
        logger.info("URLs excluded (before range): {}", excluded_before_count)
        logger.info("URLs excluded (after range): {}", excluded_after_count)
        logger.info("Final returned URLs: {}", len(final_discover_urls))

        status = "blog_found" if final_discover_urls else "no_blog_found"
        capped_dates = {url: discovered_posts_dates[url] for url in final_discover_urls}

        return {
            "target_url": target_url,
            "blog_discovery_status": status,
            "discovered_urls": final_discover_urls,
            "discovered_dates": capped_dates,
            "discovery_evidence": {url: discovery_evidence.get(url, {}) for url in final_discover_urls},
            "total_pages_fetched": total_pages_fetched,
            "max_blog_posts_limit": max_blog_posts,
        }

    async def analyze(
        self,
        target_url: str,
        max_blog_posts: int = 20,
        start_date: str | None = None,
        end_date: str | None = None,
        include_unknown_dates: bool = False,
    ) -> dict[str, Any]:
        """
        Executes Phase 1 (Discovery), Phase 2 (Content Extraction), and Phase 3 (Suggestions) dynamically for any domain.
        """
        # Phase 1: Run discovery
        discovery = await self.discover(
            target_url=target_url,
            max_blog_posts=max_blog_posts,
            start_date=start_date,
            end_date=end_date,
            include_unknown_dates=True, # Always include unknown dates in discovery so analyze can crawl and verify them
        )
        status = discovery["blog_discovery_status"]
        discovered_urls = discovery["discovered_urls"]
        discovered_dates = discovery.get("discovered_dates", {})
        discovery_evidence = discovery.get("discovery_evidence", {})
        pages_fetched = discovery["total_pages_fetched"]

        # Fetch target homepage to extract core offerings
        logger.info("Fetching target homepage context: {}", target_url)
        homepage_crawl = await crawler_manager.crawl(target_url)
        pages_fetched += 1

        homepage_text = ""
        if homepage_crawl.pages:
            homepage_text = (
                homepage_crawl.pages[0].markdown or homepage_crawl.pages[0].text or ""
            )

        # Extract Core Offerings using Gemini Call 1
        core_offerings = await self._extract_core_offerings_via_ai(homepage_text)
        logger.info("Extracted Target Core Offerings: {}", core_offerings)

        crawled_posts = []
        url_to_date = {}

        # Initialize dates we know from discovery
        for url, date_str in discovered_dates.items():
            if date_str:
                url_to_date[url] = self._parse_date_to_date_obj(date_str)
            else:
                url_to_date[url] = None

        # Phase 2: Blog Content Extraction
        if status == "blog_found":
            for post_url in discovered_urls:
                # Early termination loop-break count check
                valid_inside_range_crawled = [
                    p for p in crawled_posts
                    if self._is_within_date_range(url_to_date.get(p["url"]), start_date, end_date)
                ]
                if len(valid_inside_range_crawled) >= max_blog_posts:
                    logger.info("Reached target limit of {} posts. Early termination.", max_blog_posts)
                    break

                # Pre-crawl out of range skip check
                known_date = url_to_date.get(post_url)
                if known_date:
                    if not self._is_within_date_range(known_date, start_date, end_date):
                        logger.info("Skipping crawl for post already known to be out of range: {}", post_url)
                        continue

                try:
                    logger.info("Extracting blog post: {}", post_url)
                    crawl_res = await crawler_manager.crawl(post_url)
                    pages_fetched += 1

                    if not crawl_res.pages:
                        continue

                    page = crawl_res.pages[0]
                    resolved_url = str(page.url)

                    # Domain identity verification
                    if urlparse(resolved_url).netloc.lower().removeprefix(
                        "www."
                    ) != urlparse(target_url).netloc.lower().removeprefix("www."):
                        continue

                    html_content = page.html or ""
                    markdown_content = page.markdown or ""
                    soup = BeautifulSoup(html_content, "html.parser")

                    headings = {
                        "h1": [
                            h.get_text(strip=True)
                            for h in soup.find_all("h1")
                            if h.get_text(strip=True)
                        ],
                        "h2": [
                            h.get_text(strip=True)
                            for h in soup.find_all("h2")
                            if h.get_text(strip=True)
                        ],
                        "h3": [
                            h.get_text(strip=True)
                            for h in soup.find_all("h3")
                            if h.get_text(strip=True)
                        ],
                    }

                    word_count = len(markdown_content.split())
                    publish_date_str = self._extract_publish_date(soup)
                    publish_date_obj = self._parse_date_to_date_obj(publish_date_str)
                    
                    # Update URL date mapping
                    url_to_date[post_url] = publish_date_obj

                    # Early termination date break check
                    if start_date and publish_date_obj:
                        start_date_obj = self._parse_date_to_date_obj(start_date)
                        if start_date_obj and publish_date_obj < start_date_obj:
                            logger.info("Publish date {} is older than start_date {}. Terminating traversal.", publish_date_obj, start_date)
                            break

                    crawled_posts.append(
                        {
                            "url": post_url,
                            "title": (
                                page.title or soup.title.string.strip()
                                if soup.title
                                else "Untitled Post"
                            ),
                            "publish_date": publish_date_str,
                            "word_count": word_count,
                            "key_topics": [],  # will be filled by batch analysis
                            "headings": headings,
                            "markdown": markdown_content,  # keep for semantic analysis
                        }
                    )
                except Exception as e:
                    logger.error("Failed to extract blog post {}: {}", post_url, e)

        # Strict Date Range Filtering, Normalization & Accounting
        all_discovered = set(discovered_urls)
        valid_dates_count = 0
        inside_range_count = 0
        excluded_before_count = 0
        excluded_after_count = 0
        is_date_filtered = bool(start_date or end_date)
        start_date_obj = self._parse_date_to_date_obj(start_date)
        end_date_obj = self._parse_date_to_date_obj(end_date)

        filtered_posts = []
        seen_urls = set()

        for post in crawled_posts:
            url = post["url"]
            if url in seen_urls:
                continue

            pub_date_obj = url_to_date.get(url)
            if pub_date_obj:
                valid_dates_count += 1
                is_valid = True
                
                if start_date_obj and pub_date_obj < start_date_obj:
                    excluded_before_count += 1
                    is_valid = False
                if end_date_obj and pub_date_obj > end_date_obj:
                    excluded_after_count += 1
                    is_valid = False

                if is_valid:
                    # Assert validation checks
                    if start_date_obj and pub_date_obj < start_date_obj:
                        logger.warning("Validation warning: Post {} date {} is before start_date {}. Exclude.", url, pub_date_obj, start_date)
                        continue
                    if end_date_obj and pub_date_obj > end_date_obj:
                        logger.warning("Validation warning: Post {} date {} is after end_date {}. Exclude.", url, pub_date_obj, end_date)
                        continue
                    
                    inside_range_count += 1
                    filtered_posts.append(post)
                    seen_urls.add(url)
            else:
                # Date is unknown
                if include_unknown_dates:
                    filtered_posts.append(post)
                    seen_urls.add(url)
                elif not is_date_filtered:
                    filtered_posts.append(post)
                    seen_urls.add(url)

        # Sorting: Newest -> Oldest within range
        def get_sort_key(p):
            d_obj = url_to_date.get(p["url"])
            return d_obj if d_obj else datetime.date.min

        sorted_posts = sorted(filtered_posts, key=get_sort_key, reverse=True)

        # Capping by max_blog_posts
        posts_data = sorted_posts[:max_blog_posts]
        final_urls = [p["url"] for p in posts_data]

        # Log counts
        logger.info("Blog URLs discovered: {}", len(all_discovered))
        logger.info("URLs with valid dates: {}", valid_dates_count)
        logger.info("URLs inside requested range: {}", inside_range_count)
        logger.info("URLs excluded (before range): {}", excluded_before_count)
        logger.info("URLs excluded (after range): {}", excluded_after_count)
        logger.info("Final returned URLs: {}", len(final_urls))

        # Phase 3: Suggestions Generation
        suggestions = []
        if not posts_data:
            evidence = (
                f"No blog section was discovered on this domain. "
                f"Given the site's homepage actively markets offerings like {', '.join(core_offerings[:4])}, "
                f"establishing a blog covering these categories will build search authority."
            )
            suggestions.append(
                {
                    "category": "Content Strategy",
                    "suggestion": "Initialize own-site information blog section",
                    "evidence": evidence,
                    "priority": "High",
                }
            )
        else:
            # Phase 3 Gap analysis via Gemini Call 2 (Batch analysis)
            posts_str_list = []
            for i, p in enumerate(posts_data):
                truncated_headings = p["headings"]["h2"][:5]
                posts_str_list.append(
                    f"Post {i+1}:\n"
                    f"- URL: {p['url']}\n"
                    f"- Title: {p['title']}\n"
                    f"- Headers: {', '.join(truncated_headings)}\n"
                )
            posts_str = "\n".join(posts_str_list)

            prompt = f"""You are analyzing a company's own blog section to identify content coverage gaps relative to their primary business offerings.
            
CORE BUSINESS OFFERINGS:
{json.dumps(core_offerings)}

BLOG POSTS:
{posts_str}

Your task:
1. Map each blog post URL to one or more primary topics matching the Core Business Offerings.
2. Identify which Core Business Offerings have zero or low blog coverage.
3. Formulate prioritized suggestions to create blog articles covering the missing offerings. CITE SPECIFIC EVIDENCE (e.g. "Target lists Laptops but blog covers 0 posts about it").

Respond with ONLY a JSON object in this schema:
{{
  "posts_topics": {{
    "post_url_here": ["Topic1", "Topic2"]
  }},
  "suggestions": [
    {{
      "category": "Content Strategy",
      "suggestion": "Publish blog articles covering [Missing Offering]",
      "evidence": "Target offers '[Missing Offering]' on the homepage, but the blog contains 0 posts matching this topic.",
      "priority": "High | Medium | Low"
    }}
  ]
}}"""

            ai_succeeded = False
            try:
                provider = AIProviderFactory.create()
                resp = await provider.generate(prompt, temperature=0.0)
                cleaned = self._clean_json_response(resp.text)
                data = json.loads(cleaned)

                # Apply topics from AI response to posts_data
                topics_map = data.get("posts_topics", {})
                for post in posts_data:
                    post["key_topics"] = topics_map.get(post["url"], ["General"])

                suggestions = data.get("suggestions", [])
                ai_succeeded = True
            except Exception as e:
                logger.warning(
                    "Batch gap analysis Gemini call failed: {} - falling back to heuristics",
                    e,
                )

            # Fallback heuristic loop if Gemini batch tagging fails
            if not ai_succeeded:
                logger.info("Running heuristic fallback for blog analysis gap mapping")
                for post in posts_data:
                    matched = []
                    post_text = (
                        post.get("title", "") + " " + " ".join(post["headings"]["h2"])
                    )
                    post_text_lower = post_text.lower()

                    for offering in core_offerings:
                        # Simple keyword sub-match
                        if offering.lower() in post_text_lower:
                            matched.append(offering)

                    post["key_topics"] = matched if matched else ["General"]

                # Suggest gaps for offerings that are not matched in any post topics
                covered_topics = {t for p in posts_data for t in p["key_topics"]}
                for offering in core_offerings:
                    if offering not in covered_topics:
                        suggestions.append(
                            {
                                "category": "Content Strategy",
                                "suggestion": f"Publish blog articles covering {offering}",
                                "evidence": f"Target offers '{offering}' on the homepage, but the blog contains 0 posts matching this topic.",
                                "priority": "Medium",
                            }
                        )

        # Remove raw markdown fields before serializing
        for post in posts_data:
            post.pop("markdown", None)

        logger.success(
            "Blog analysis run complete for {}. Status: {}. Extracted posts: {}. Created suggestions: {}. Total sitemaps/pages fetched: {}",
            target_url,
            status,
            len(posts_data),
            len(suggestions),
            pages_fetched,
        )

        return {
            "target_url": target_url,
            "blog_discovery_status": status,
            "total_pages_fetched": pages_fetched,
            "extracted_posts": posts_data,
            "suggestions": suggestions,
            "discovery_evidence": discovery_evidence,
        }
