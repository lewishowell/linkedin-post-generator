"""URL content extraction service."""

import httpx
import asyncio
import subprocess
from bs4 import BeautifulSoup
from typing import Optional
import random

# Rotate through common browser user agents
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
]


def get_headers() -> dict:
    """Get realistic browser headers."""
    return {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate, br",
        "DNT": "1",
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
        "Sec-Fetch-Dest": "document",
        "Sec-Fetch-Mode": "navigate",
        "Sec-Fetch-Site": "none",
        "Sec-Fetch-User": "?1",
        "Cache-Control": "max-age=0",
    }


def extract_content_from_html(html: str, url: str) -> dict:
    """Parse HTML and extract content."""
    soup = BeautifulSoup(html, "html.parser")

    # Remove script and style elements
    for element in soup(["script", "style", "nav", "footer", "header", "aside", "noscript", "iframe"]):
        element.decompose()

    # Extract title
    title = ""
    if soup.title:
        title = soup.title.string or ""

    # Also try og:title or meta title
    if not title:
        og_title = soup.find("meta", property="og:title")
        if og_title:
            title = og_title.get("content", "")

    # Try to find main content using multiple strategies
    content = ""

    # Strategy 1: Look for article or main content areas
    main_content = (
        soup.find("article") or
        soup.find("main") or
        soup.find(attrs={"role": "main"}) or
        soup.find(class_=lambda x: x and any(term in str(x).lower() for term in ["article", "post-content", "entry-content", "content-body"])) or
        soup.find(id=lambda x: x and any(term in str(x).lower() for term in ["article", "content", "main", "post"]))
    )

    if main_content:
        # Get text from paragraphs and headings
        elements = main_content.find_all(["p", "h1", "h2", "h3", "h4", "h5", "li", "blockquote"])
        content = "\n\n".join(el.get_text(strip=True) for el in elements if el.get_text(strip=True))

    # Strategy 2: Fallback to all paragraphs if no main content found
    if not content:
        paragraphs = soup.find_all("p")
        content = "\n\n".join(p.get_text(strip=True) for p in paragraphs if len(p.get_text(strip=True)) > 30)

    # Strategy 3: Get meta description as fallback
    if not content or len(content) < 100:
        meta_desc = soup.find("meta", attrs={"name": "description"}) or soup.find("meta", property="og:description")
        if meta_desc:
            desc = meta_desc.get("content", "")
            if desc:
                content = desc + "\n\n" + content

    # Limit content length
    if len(content) > 15000:
        content = content[:15000] + "..."

    if not content.strip():
        return {
            "url": url,
            "title": title.strip(),
            "content": "",
            "success": False,
            "error": "Could not extract text content from this page (may require JavaScript)"
        }

    return {
        "url": url,
        "title": title.strip(),
        "content": content.strip(),
        "success": True
    }


def fetch_with_curl_sync(url: str) -> Optional[str]:
    """Synchronous curl fetch - runs in thread pool."""
    import shutil

    curl_path = shutil.which("curl")
    if not curl_path:
        return None

    try:
        result = subprocess.run(
            [
                curl_path, "-s", "-L", "-A",
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "--max-time", "30",
                url
            ],
            capture_output=True,
            timeout=35
        )

        if result.returncode == 0 and result.stdout:
            return result.stdout.decode("utf-8", errors="ignore")
    except Exception:
        pass
    return None


async def fetch_with_curl(url: str) -> Optional[str]:
    """Fallback to curl for sites that block Python HTTP clients."""
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, fetch_with_curl_sync, url)


async def extract_content_from_url(url: str, retry_count: int = 2) -> dict:
    """
    Fetch and extract main text content from a URL.

    Returns:
        dict with 'title', 'content', and 'url' keys
    """
    last_error = None
    use_curl_fallback = False

    for attempt in range(retry_count + 1):
        try:
            async with httpx.AsyncClient(
                follow_redirects=True,
                timeout=30.0
            ) as client:
                headers = get_headers()
                response = await client.get(url, headers=headers)

                # Handle common blocking responses
                if response.status_code == 403:
                    # Check if it's Cloudflare
                    if "cloudflare" in response.headers.get("server", "").lower() or "cf-ray" in response.headers:
                        use_curl_fallback = True
                        last_error = "Cloudflare protection detected, trying fallback..."
                        break
                    last_error = "Access forbidden (403) - site may be blocking automated requests"
                    continue
                elif response.status_code == 429:
                    last_error = "Rate limited (429) - too many requests"
                    continue
                elif response.status_code == 401:
                    last_error = "Authentication required (401)"
                    break
                elif response.status_code == 404:
                    last_error = "Page not found (404)"
                    break

                response.raise_for_status()
                return extract_content_from_html(response.text, url)

        except httpx.TimeoutException:
            last_error = "Request timed out"
        except httpx.ConnectError:
            last_error = "Could not connect to the server"
        except httpx.HTTPStatusError as e:
            last_error = f"HTTP error: {e.response.status_code}"
        except Exception as e:
            last_error = f"Error: {str(e)}"

    # Try curl fallback for Cloudflare-protected sites
    if use_curl_fallback:
        html = await fetch_with_curl(url)
        if html:
            result = extract_content_from_html(html, url)
            if result.get("success"):
                return result
            last_error = result.get("error", "Failed to extract content with fallback")
        else:
            last_error = "Cloudflare protection - could not bypass (try copying article text to a file)"

    return {
        "url": url,
        "title": "",
        "content": "",
        "success": False,
        "error": last_error or "Failed to extract content"
    }


async def extract_from_multiple_urls(urls: list[str]) -> list[dict]:
    """Extract content from multiple URLs."""
    results = []
    for url in urls:
        url = url.strip()
        if url:
            # Ensure URL has a scheme
            if not url.startswith(('http://', 'https://')):
                url = 'https://' + url
            result = await extract_content_from_url(url)
            results.append(result)
    return results
