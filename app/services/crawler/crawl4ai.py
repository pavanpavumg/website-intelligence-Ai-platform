import time
from datetime import datetime, timezone
from urllib.parse import urljoin
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright
from loguru import logger
from pydantic import HttpUrl
from .base import BaseCrawlerProvider
from .enums import CrawlProvider, CrawlStatus
from .models import CrawlRequest, CrawlResult, CrawledPage, CrawlStatistics
from .utils import extract_metadata_from_html, html_to_markdown, clean_url, is_valid_sublink


class Crawl4AIProvider(BaseCrawlerProvider):
    name = "crawl4ai"

    async def crawl(self, request: CrawlRequest) -> CrawlResult:
        started_at = datetime.now(timezone.utc)
        logger.info(f"Crawl4AI (Local Playwright Async) crawling target: {request.url}")
        
        crawled_pages = []
        failed_urls = []
        errors = []
        to_visit = [str(request.url)]
        visited = set()
        
        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                page = await browser.new_page()
                
                while to_visit and len(visited) < request.max_pages:
                    current_url = clean_url(to_visit.pop(0))
                    if current_url in visited:
                        continue
                        
                    visited.add(current_url)
                    logger.info(f"Scraping page ({len(visited)}/{request.max_pages}): {current_url}")
                    
                    try:
                        await page.goto(current_url, timeout=30000)
                        await page.wait_for_load_state("domcontentloaded")
                        
                        html = await page.content()
                        url = page.url
                        
                        # Extract metadata
                        extracted = extract_metadata_from_html(html)
                        
                        # Extract links from page
                        soup = BeautifulSoup(html, "html.parser")
                        discovered_links = []
                        for a in soup.find_all("a", href=True):
                            absolute_link = urljoin(url, a["href"])
                            cleaned_link = clean_url(absolute_link)
                            if is_valid_sublink(str(request.url), cleaned_link):
                                discovered_links.append(cleaned_link)
                                if cleaned_link not in visited and cleaned_link not in to_visit:
                                    if request.follow_links:
                                        to_visit.append(cleaned_link)
                                    
                        crawled_page = CrawledPage(
                            url=HttpUrl(current_url),
                            title=extracted.get("title") or await page.title(),
                            description=extracted.get("description"),
                            markdown=html_to_markdown(html),
                            html=html,
                            status_code=200,
                            metadata={
                                "word_count": extracted.get("word_count", 0),
                                "h1": extracted.get("h1"),
                                "discovered_links": discovered_links[:10]
                            }
                        )
                        crawled_pages.append(crawled_page)
                        
                    except Exception as page_ex:
                        logger.warning(f"Failed to scrape page {current_url}: {page_ex}")
                        failed_urls.append(current_url)
                        errors.append(f"Page {current_url} failed: {page_ex}")
                        
                await browser.close()
                
        except Exception as e:
            logger.error(f"Playwright crawling failed globally: {e}")
            errors.append(f"Global driver failure: {e}")
            return await self._fallback_httpx_crawl(request, started_at, errors)
            
        completed_at = datetime.now(timezone.utc)
        duration = (completed_at - started_at).total_seconds()
        
        stats = CrawlStatistics(
            total_pages=len(crawled_pages) + len(failed_urls),
            successful_pages=len(crawled_pages),
            failed_pages=len(failed_urls),
            crawl_duration=duration
        )
        
        return CrawlResult(
            status=CrawlStatus.SUCCESS if crawled_pages else CrawlStatus.FAILED,
            provider=CrawlProvider.CRAWL4AI,
            root_url=request.url,
            pages=crawled_pages,
            statistics=stats,
            started_at=started_at,
            completed_at=completed_at,
            errors=errors
        )

    async def _fallback_httpx_crawl(self, request: CrawlRequest, started_at: datetime, errors: list[str]) -> CrawlResult:
        import httpx
        logger.info(f"Attempting async HTTPX fallback crawler for {request.url}")
        crawled_pages = []
        failed_urls = []
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(str(request.url), follow_redirects=True, timeout=10)
                
            if response.status_code == 200:
                html = response.text
                extracted = extract_metadata_from_html(html)
                crawled_page = CrawledPage(
                    url=request.url,
                    title=extracted.get("title"),
                    description=extracted.get("description"),
                    markdown=html_to_markdown(html),
                    html=html,
                    status_code=200,
                    metadata={"word_count": extracted.get("word_count", 0), "h1": extracted.get("h1")}
                )
                crawled_pages.append(crawled_page)
            else:
                failed_urls.append(str(request.url))
                errors.append(f"Fallback HTTP status {response.status_code}")
        except Exception as ex:
            logger.error(f"Fallback crawl also failed: {ex}")
            failed_urls.append(str(request.url))
            errors.append(f"Fallback crawl error: {ex}")
            
        completed_at = datetime.now(timezone.utc)
        duration = (completed_at - started_at).total_seconds()
        
        stats = CrawlStatistics(
            total_pages=len(crawled_pages) + len(failed_urls),
            successful_pages=len(crawled_pages),
            failed_pages=len(failed_urls),
            crawl_duration=duration
        )
        
        return CrawlResult(
            status=CrawlStatus.SUCCESS if crawled_pages else CrawlStatus.FAILED,
            provider=CrawlProvider.CRAWL4AI,
            root_url=request.url,
            pages=crawled_pages,
            statistics=stats,
            started_at=started_at,
            completed_at=completed_at,
            errors=errors
        )
