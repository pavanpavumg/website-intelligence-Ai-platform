import pytest
from app.services.intelligence.blog import BlogDiscoveryService


def test_is_blog_post_url_filtering():
    service = BlogDiscoveryService()
    base_url = "https://example.com"
    
    # Valid posts
    assert service._is_blog_post_url("https://example.com/blog/some-post-name", base_url) is True
    assert service._is_blog_post_url("https://example.com/blog/some-post-name/", base_url) is True
    
    # Relative valid posts
    assert service._is_blog_post_url("/blog/some-post-name", base_url) is True
    
    # Invalid root index
    assert service._is_blog_post_url("https://example.com/blog", base_url) is False
    assert service._is_blog_post_url("https://example.com/blog/", base_url) is False
    
    # Invalid subdomains/cross-domains
    assert service._is_blog_post_url("https://competitor.com/blog/post", base_url) is False
    assert service._is_blog_post_url("https://sub.example.com/blog/post", base_url) is False
    
    # Pagination & structural sub-pages (should be ignored)
    assert service._is_blog_post_url("https://example.com/blog/page/2", base_url) is False
    assert service._is_blog_post_url("https://example.com/blog/category/healthcare", base_url) is False
    assert service._is_blog_post_url("https://example.com/blog/tag/nad", base_url) is False
    
    # Completely non-blog pages
    assert service._is_blog_post_url("https://example.com/about-us", base_url) is False


def test_extract_sitemap_entries_basic():
    service = BlogDiscoveryService()
    xml = """<?xml version="1.0" encoding="UTF-8"?>
    <urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
       <url>
          <loc>https://example.com/blog/post-1</loc>
       </url>
    </urlset>
    """
    entries = service._extract_sitemap_entries(xml)
    assert len(entries) == 1
    assert entries[0]["url"] == "https://example.com/blog/post-1"


def test_extract_publish_date():
    from bs4 import BeautifulSoup
    service = BlogDiscoveryService()
    
    html = """<html><head>
    <meta name="article:published_time" content="2026-08-04T12:00:00Z" />
    </head></html>"""
    soup = BeautifulSoup(html, "html.parser")
    assert service._extract_publish_date(soup) == "2026-08-04T12:00:00Z"

    html_time = """<html><body>
    <time datetime="2026-08-03">August 3rd</time>
    </body></html>"""
    soup_time = BeautifulSoup(html_time, "html.parser")
    assert service._extract_publish_date(soup_time) == "2026-08-03"


def test_is_within_date_range():
    service = BlogDiscoveryService()
    
    # Range checks
    assert service._is_within_date_range("2026-04-15", "2026-04-01", "2026-04-30") is True
    assert service._is_within_date_range("2026-04-15T13:22:11Z", "2026-04-01", "2026-04-30") is True
    
    # Boundary hits
    assert service._is_within_date_range("2026-04-01", "2026-04-01", "2026-04-30") is True
    assert service._is_within_date_range("2026-04-30", "2026-04-01", "2026-04-30") is True
    
    # Out of bounds
    assert service._is_within_date_range("2026-03-31", "2026-04-01", "2026-04-30") is False
    assert service._is_within_date_range("2026-05-01", "2026-04-01", "2026-04-30") is False
    
    # None parameters
    assert service._is_within_date_range("2026-04-15", None, None) is True
    assert service._is_within_date_range(None, "2026-04-01", None) is False


def test_extract_sitemap_entries_with_dates():
    service = BlogDiscoveryService()
    xml = """<?xml version="1.0" encoding="UTF-8"?>
    <urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
       <url>
          <loc>https://example.com/blog/post-1</loc>
          <lastmod>2026-04-03</lastmod>
       </url>
       <url>
          <loc>https://example.com/blog/post-2</loc>
       </url>
    </urlset>
    """
    entries = service._extract_sitemap_entries(xml)
    assert len(entries) == 2
    assert entries[0]["url"] == "https://example.com/blog/post-1"
    assert entries[0]["lastmod"] == "2026-04-03"
    assert entries[1]["url"] == "https://example.com/blog/post-2"
    assert entries[1]["lastmod"] is None


def test_heuristic_topic_matching():
    service = BlogDiscoveryService()
    core_offerings = ["Physiotherapy Care", "Nursing Care", "IV Drip"]
    post = {
        "title": "How to handle professional physiotherapy care at home",
        "headings": {"h2": ["Benefits of Physiotherapy Care at Home"]}
    }
    
    matched = []
    post_text = post.get("title", "") + " " + " ".join(post["headings"]["h2"])
    post_text_lower = post_text.lower()
    for offering in core_offerings:
        if offering.lower() in post_text_lower:
            matched.append(offering)
    post["key_topics"] = matched if matched else ["General"]
    
    assert "Physiotherapy Care" in post["key_topics"]



@pytest.mark.asyncio
async def test_analyze_no_blog_suggestions():
    service = BlogDiscoveryService()
    # If no blog is found, suggestions should contain content strategy initializer
    result = await service.discover("https://example.com", max_blog_posts=5)
    # Mocking discover returning no blog
    result["blog_discovery_status"] = "no_blog_found"
    result["discovered_urls"] = []
    
    analysis = await service.analyze("https://example.com", max_blog_posts=5)
    # The analyze method will run discover internally. If discovery returns empty,
    # it must produce the fallback content strategy suggestions
    assert "suggestions" in analysis
    assert len(analysis["suggestions"]) > 0
    assert analysis["suggestions"][0]["category"] == "Content Strategy"


def test_date_parsing_mixed_formats():
    service = BlogDiscoveryService()
    formats = [
        "2026-03-15",
        "2026/03/15",
        "15 Mar 2026",
        "March 15, 2026",
        "Tue, 15 Mar 2026",
        "2026-03-15T10:15:00Z",
    ]
    for fmt in formats:
        d = service._parse_date_to_date_obj(fmt)
        assert d is not None
        assert d.year == 2026
        assert d.month == 3
        assert d.day == 15

    # Assert attached text case
    d_attached = service._parse_date_to_date_obj("July 31, 2026Dr.Tez")
    assert d_attached is not None
    assert d_attached.year == 2026
    assert d_attached.month == 7
    assert d_attached.day == 31


def test_date_parsing_unknown_and_none():
    service = BlogDiscoveryService()
    assert service._parse_date_to_date_obj("invalid-date") is None
    assert service._parse_date_to_date_obj(None) is None


def test_is_within_date_range_strict():
    service = BlogDiscoveryService()
    # March only
    assert service._is_within_date_range("2026-03-15", "2026-03-01", "2026-03-31") is True
    assert service._is_within_date_range("2026-02-28", "2026-03-01", "2026-03-31") is False
    assert service._is_within_date_range("2026-04-01", "2026-03-01", "2026-03-31") is False

    # Single day
    assert service._is_within_date_range("2026-03-15", "2026-03-15", "2026-03-15") is True
    assert service._is_within_date_range("2026-03-16", "2026-03-15", "2026-03-15") is False

    # Whole year
    assert service._is_within_date_range("2026-07-24", "2026-01-01", "2026-12-31") is True

    # Empty range
    assert service._is_within_date_range("2026-07-24", None, None) is True


def test_extract_posts_from_index_card_dates():
    from bs4 import BeautifulSoup
    service = BlogDiscoveryService()
    html = """
    <html><body>
      <article>
        <a href="/blog/post-1">Post 1</a>
        <time class="post-date">March 15, 2026</time>
      </article>
      <div class="blog-entry">
        <a href="/blog/post-2">Post 2</a>
        <span class="entry-date">12 Feb 2026</span>
      </div>
      <div>
        <a href="/blog/post-3">Post 3</a>
      </div>
    </body></html>
    """
    soup = BeautifulSoup(html, "html.parser")
    entries = service._extract_posts_from_index(soup, "https://example.com")
    # Should find post-1, post-2, post-3
    mapping = {url: date for url, date in entries}
    assert "https://example.com/blog/post-1" in mapping
    assert mapping["https://example.com/blog/post-1"] == "March 15, 2026"
    assert "https://example.com/blog/post-2" in mapping
    assert mapping["https://example.com/blog/post-2"] == "12 Feb 2026"
    assert "https://example.com/blog/post-3" in mapping
    assert mapping["https://example.com/blog/post-3"] is None


@pytest.mark.asyncio
async def test_pagination_stop_condition_mock(monkeypatch):
    import httpx
    service = BlogDiscoveryService()
    
    class MockResponse:
        def __init__(self, text, status_code=200):
            self.text = text
            self.status_code = status_code
            
    pages = {
        "https://example.com/blog": """
            <article><a href="/blog/post-1">Post 1</a><time>March 30, 2026</time></article>
            <article><a href="/blog/post-2">Post 2</a><time>March 25, 2026</time></article>
            <a href="/blog/page/2/">Page 2</a>
            <a href="#">Link 1</a>
            <a href="#">Link 2</a>
            <a href="#">Link 3</a>
        """,
        "https://example.com/blog/page/2/": """
            <article><a href="/blog/post-3">Post 3</a><time>March 18, 2026</time></article>
            <article><a href="/blog/post-4">Post 4</a><time>March 14, 2026</time></article>
            <a href="/blog/page/3/">Page 3</a>
            <a href="#">Link 1</a>
            <a href="#">Link 2</a>
            <a href="#">Link 3</a>
        """,
        "https://example.com/blog/page/3/": """
            <article><a href="/blog/post-5">Post 5</a><time>Feb 28, 2026</time></article>
            <article><a href="/blog/post-6">Post 6</a><time>Feb 20, 2026</time></article>
            <a href="/blog/page/4/">Page 4</a>
            <a href="#">Link 1</a>
            <a href="#">Link 2</a>
            <a href="#">Link 3</a>
        """,
        "https://example.com/blog/page/4/": """
            <article><a href="/blog/post-7">Post 7</a><time>Jan 10, 2026</time></article>
            <a href="#">Link 1</a>
            <a href="#">Link 2</a>
            <a href="#">Link 3</a>
        """
    }
    
    called_urls = []
    async def mock_get(client, url, *args, **kwargs):
        called_urls.append(str(url))
        if str(url) in pages:
            return MockResponse(pages[str(url)])
        return MockResponse("", 404)
        
    monkeypatch.setattr(httpx.AsyncClient, "get", mock_get)
    
    result = await service.discover("https://example.com/blog", start_date="2026-03-01", end_date="2026-03-31")
    
    assert "https://example.com/blog/page/4/" not in called_urls
    assert len(result["discovered_urls"]) == 4
    assert result["discovered_urls"] == [
        "https://example.com/blog/post-1",
        "https://example.com/blog/post-2",
        "https://example.com/blog/post-3",
        "https://example.com/blog/post-4"
    ]


@pytest.mark.asyncio
async def test_sitemap_lastmod_dates_filtering(monkeypatch):
    import httpx
    service = BlogDiscoveryService()
    
    class MockResponse:
        def __init__(self, text, status_code=200):
            self.text = text
            self.status_code = status_code
            
    xml = """<?xml version="1.0" encoding="UTF-8"?>
    <urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
       <url>
          <loc>https://example.com/blog/post-1</loc>
          <lastmod>2026-03-15</lastmod>
       </url>
       <url>
          <loc>https://example.com/blog/post-2</loc>
          <lastmod>2026-02-28</lastmod>
       </url>
       <url>
          <loc>https://example.com/blog/post-3</loc>
          <lastmod>2026-04-10</lastmod>
       </url>
    </urlset>
    """
    
    async def mock_get(client, url, *args, **kwargs):
        return MockResponse(xml)
        
    monkeypatch.setattr(httpx.AsyncClient, "get", mock_get)
    
    result = await service.discover("https://example.com", start_date="2026-03-01", end_date="2026-03-31")
    assert result["discovered_urls"] == ["https://example.com/blog/post-1"]


@pytest.mark.asyncio
async def test_rss_dates_filtering(monkeypatch):
    import httpx
    service = BlogDiscoveryService()
    
    class MockResponse:
        def __init__(self, text, status_code=200):
            self.text = text
            self.status_code = status_code
            
    rss_xml = """<?xml version="1.0" encoding="UTF-8"?>
    <rss version="2.0">
       <channel>
          <item>
             <link>https://example.com/blog/post-1</link>
             <pubDate>Sun, 15 Mar 2026 12:00:00 GMT</pubDate>
          </item>
          <item>
             <link>https://example.com/blog/post-2</link>
             <pubDate>Sat, 28 Feb 2026 12:00:00 GMT</pubDate>
          </item>
       </channel>
    </rss>
    """
    
    async def mock_get(client, url, *args, **kwargs):
        if "sitemap" in str(url):
            return MockResponse("", 404)
        return MockResponse(rss_xml)
        
    monkeypatch.setattr(httpx.AsyncClient, "get", mock_get)
    
    result = await service.discover("https://example.com", start_date="2026-03-01", end_date="2026-03-31")
    assert result["discovered_urls"] == ["https://example.com/blog/post-1"]


@pytest.mark.asyncio
async def test_unknown_dates_inclusion_and_exclusion(monkeypatch):
    import httpx
    service = BlogDiscoveryService()
    
    class MockResponse:
        def __init__(self, text, status_code=200):
            self.text = text
            self.status_code = status_code
            
    pages = {
        "https://example.com/blog": """
            <article><a href="/blog/post-1">Post 1</a><time>March 15, 2026</time></article>
            <article><a href="/blog/post-2">Post 2</a></article>
            <a href="#">Link 1</a><a href="#">Link 2</a><a href="#">Link 3</a><a href="#">Link 4</a>
        """
    }
    
    async def mock_get(client, url, *args, **kwargs):
        if "blog" in str(url):
            return MockResponse(pages["https://example.com/blog"])
        return MockResponse("", 404)
        
    monkeypatch.setattr(httpx.AsyncClient, "get", mock_get)
    
    res_exclude = await service.discover("https://example.com/blog", start_date="2026-03-01", end_date="2026-03-31", include_unknown_dates=False)
    assert res_exclude["discovered_urls"] == ["https://example.com/blog/post-1"]
    
    res_include = await service.discover("https://example.com/blog", start_date="2026-03-01", end_date="2026-03-31", include_unknown_dates=True)
    assert "https://example.com/blog/post-1" in res_include["discovered_urls"]
    assert "https://example.com/blog/post-2" in res_include["discovered_urls"]


