import pytest

from app.services.intelligence.extractor import (
    ContentExtractor,
)


@pytest.mark.asyncio
async def test_extract_snapshot():

    extractor = ContentExtractor()

    crawl = {
        "metadata": {
            "url": "https://example.com"
        },
        "html": """
        <html lang="en">
            <head>
                <title>Example</title>
                <meta name="description" content="Demo">
            </head>
            <body>
                <nav>
                    <a>Home</a>
                    <a>Pricing</a>
                </nav>

                <h1>Hello</h1>

            </body>
        </html>
        """,
        "markdown": "Hello"
    }

    snapshot = await extractor.extract(crawl)

    assert snapshot.title == "Example"
    assert snapshot.domain == "example.com"
    assert snapshot.language == "en"
    assert snapshot.seo.h1_count == 1
