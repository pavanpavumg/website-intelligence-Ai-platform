import re
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup


def clean_url(url: str) -> str:
    """Normalize and clean URL by removing fragments."""
    parsed = urlparse(url)
    return parsed._replace(fragment="").geturl()


def is_valid_sublink(base_url: str, link_url: str) -> bool:
    """Check if the link belongs to the same domain and is not a media asset."""
    base_parsed = urlparse(base_url)
    link_parsed = urlparse(link_url)
    
    # Check domain alignment
    if link_parsed.netloc and base_parsed.netloc != link_parsed.netloc:
        return False
        
    # Ignore common files
    ignored_extensions = (".pdf", ".png", ".jpg", ".jpeg", ".gif", ".zip", ".tar", ".gz", ".mp4", ".mp3", ".css", ".js")
    if link_parsed.path.lower().endswith(ignored_extensions):
        return False
        
    return True


def extract_metadata_from_html(html: str) -> dict:
    """Extract page title, h1, and meta description from HTML."""
    soup = BeautifulSoup(html, "html.parser")
    
    title = soup.title.string.strip() if soup.title else None
    
    # Get meta description
    description = None
    desc_tag = soup.find("meta", attrs={"name": "description"}) or soup.find("meta", attrs={"property": "og:description"})
    if desc_tag and desc_tag.get("content"):
        description = desc_tag.get("content").strip()
        
    # Get H1
    h1 = soup.h1.get_text().strip() if soup.h1 else None
    
    # Calculate word count of visible text
    text = soup.get_text()
    words = re.findall(r'\w+', text)
    word_count = len(words)
    
    return {
        "title": title,
        "description": description,
        "h1": h1,
        "word_count": word_count
    }


def html_to_markdown(html: str) -> str:
    """Convert HTML content to simple readable markdown."""
    soup = BeautifulSoup(html, "html.parser")
    
    # Remove script and style elements
    for script in soup(["script", "style"]):
        script.decompose()
        
    # Standard text formatting
    text = soup.get_text()
    
    # Clean up whitespace
    lines = (line.strip() for line in text.splitlines())
    chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
    cleaned_text = '\n'.join(chunk for chunk in chunks if chunk)
    
    return cleaned_text
