"""
Scrape IRRI Knowledge Bank articles into clean markdown files for RAG ingestion.

Run:  python data/rag/scrape_irri_knowledgebank.py

What this does:
  1. Crawls the IRRI Knowledge Bank (http://www.knowledgebank.irri.org)
  2. Downloads step-by-step production guides, Rice Doctor fact sheets, and training modules
  3. Extracts the article text (strips navigation, headers, footers)
  4. Saves each article as a clean .md file in data/rag/web-scraped/

The resulting .md files are then loaded into Azure AI Search alongside the PDFs.

Requirements:
  pip install beautifulsoup4 requests
"""

import os
import re
import time
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

BASE_URL = "http://www.knowledgebank.irri.org"
BASE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web-scraped")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}

# Polite delay between requests (seconds)
CRAWL_DELAY = 2

# ── Seed URLs ──
# Each entry: (start_url, output_subfolder, description)
SECTIONS = [
    # Step-by-step production guides
    (
        "/step-by-step-production/pre-planting",
        "step-by-step/pre-planting",
        "Variety selection, crop calendar, seed quality, field prep",
    ),
    (
        "/step-by-step-production/growth",
        "step-by-step/growth",
        "Planting, soil fertility, pest/disease, water, weeds",
    ),
    (
        "/step-by-step-production/postharvest",
        "step-by-step/postharvest",
        "Harvesting, drying, storage, milling, by-products",
    ),
    # Rice Doctor — pest/disease diagnostic fact sheets
    (
        "/decision-tools/rice-doctor",
        "rice-doctor",
        "Pest and disease identification & management fact sheets",
    ),
    # Training fact sheets
    (
        "/training/fact-sheets",
        "training",
        "Extension training fact sheets",
    ),
]


def fetch_page(url: str) -> BeautifulSoup | None:
    """Fetch a page and return parsed BeautifulSoup, or None on failure."""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=30)
        resp.raise_for_status()
        return BeautifulSoup(resp.text, "html.parser")
    except Exception as e:
        print(f"  WARN: Could not fetch {url}: {e}")
        return None


def extract_article_text(soup: BeautifulSoup) -> str:
    """Extract the main article text from an IRRI Knowledge Bank page."""
    # IRRI pages typically use #content, .item-page, article, or div.content
    content = None

    # Try common content selectors in order of specificity
    for selector in [
        "div.item-page",
        "article",
        "#content div.content",
        "div#content",
        "div.blog-content",
        "div.category-list",
        "main",
    ]:
        content = soup.select_one(selector)
        if content:
            break

    if not content:
        # Fallback: get body minus nav/header/footer
        content = soup.find("body")
        if content:
            for tag in content.find_all(["nav", "header", "footer", "script", "style"]):
                tag.decompose()

    if not content:
        return ""

    # Remove navigation, menus, sidebars
    for tag in content.find_all(
        ["nav", "script", "style", "iframe", "form"]
    ):
        tag.decompose()
    for cls in ["breadcrumb", "pagination", "sidebar", "nav", "menu", "footer"]:
        for el in content.find_all(class_=re.compile(cls, re.I)):
            el.decompose()

    # Convert to text
    lines = []
    for element in content.find_all(["h1", "h2", "h3", "h4", "p", "li", "td", "th"]):
        text = element.get_text(separator=" ", strip=True)
        if not text:
            continue

        if element.name == "h1":
            lines.append(f"\n# {text}\n")
        elif element.name == "h2":
            lines.append(f"\n## {text}\n")
        elif element.name in ("h3", "h4"):
            lines.append(f"\n### {text}\n")
        elif element.name == "li":
            lines.append(f"- {text}")
        else:
            lines.append(text)

    return "\n".join(lines).strip()


def get_title(soup: BeautifulSoup) -> str:
    """Extract page title."""
    # Try og:title, then <title>, then first h1
    og = soup.find("meta", property="og:title")
    if og and og.get("content"):
        return og["content"].strip()
    title_tag = soup.find("title")
    if title_tag:
        return title_tag.get_text(strip=True).split("|")[0].strip()
    h1 = soup.find("h1")
    if h1:
        return h1.get_text(strip=True)
    return "Untitled"


def slugify(text: str) -> str:
    """Convert text to a filename-safe slug."""
    text = text.lower()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_]+", "-", text)
    text = re.sub(r"-+", "-", text)
    return text.strip("-")[:80]


def discover_links(soup: BeautifulSoup, base_url: str, section_path: str) -> list[str]:
    """Find article links within a section page."""
    links = []
    seen = set()
    section_host = urlparse(base_url).netloc

    for a in soup.find_all("a", href=True):
        href = a["href"]
        full_url = urljoin(base_url, href)
        parsed = urlparse(full_url)

        # Stay on same host
        if parsed.netloc != section_host:
            continue

        # Stay within the section or its children
        if section_path not in parsed.path:
            continue

        # Skip anchors, images, PDFs
        if parsed.fragment or parsed.path.endswith((".pdf", ".jpg", ".png", ".gif")):
            continue

        clean = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
        if clean not in seen and clean != base_url:
            seen.add(clean)
            links.append(clean)

    return sorted(links)


def scrape_section(section_path: str, output_folder: str, description: str):
    """Scrape all articles in a section."""
    section_url = BASE_URL + section_path
    out_dir = os.path.join(BASE_DIR, output_folder)
    os.makedirs(out_dir, exist_ok=True)

    print(f"\n{'='*60}")
    print(f"Section: {section_path}")
    print(f"  → {description}")
    print(f"  → Output: {output_folder}/")

    # Fetch the section index page
    soup = fetch_page(section_url)
    if not soup:
        print("  FAILED: Could not load section page")
        return 0

    # Discover article links
    article_urls = discover_links(soup, section_url, section_path)

    # Also process the section page itself if it has content
    all_urls = [section_url] + article_urls
    print(f"  Found {len(article_urls)} sub-pages (+1 index page)")

    saved = 0
    for url in all_urls:
        time.sleep(CRAWL_DELAY)

        page_soup = fetch_page(url) if url != section_url else soup
        if not page_soup:
            continue

        title = get_title(page_soup)
        text = extract_article_text(page_soup)

        if len(text) < 100:
            # Too short — probably a navigation-only page
            continue

        slug = slugify(title)
        filename = f"{slug}.md"
        filepath = os.path.join(out_dir, filename)

        # Skip if already scraped
        if os.path.exists(filepath) and os.path.getsize(filepath) > 100:
            print(f"  SKIP: {filename}")
            saved += 1
            continue

        # Write markdown file with metadata header
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(f"---\n")
            f.write(f"title: \"{title}\"\n")
            f.write(f"source: IRRI Knowledge Bank\n")
            f.write(f"url: {url}\n")
            f.write(f"license: CC BY-NC-SA 3.0\n")
            f.write(f"scraped: true\n")
            f.write(f"---\n\n")
            f.write(text)

        size_kb = os.path.getsize(filepath) / 1024
        print(f"  SAVED {size_kb:.1f} KB — {title}")
        saved += 1

    return saved


def main():
    print("IRRI Knowledge Bank Scraper")
    print(f"Output: {BASE_DIR}/")
    print(f"Crawl delay: {CRAWL_DELAY}s between requests")

    total = 0
    for section_path, output_folder, description in SECTIONS:
        count = scrape_section(section_path, output_folder, description)
        total += count

    print(f"\n{'='*60}")
    print(f"Total articles saved: {total}")
    print(f"\nNext steps:")
    print(f"  1. Review files in {BASE_DIR}/")
    print(f"  2. Run your ingestion pipeline to chunk → embed → upload to Azure AI Search")


if __name__ == "__main__":
    main()
