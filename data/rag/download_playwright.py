"""
Download CGIAR/MDPI documents for the Vietnam-Mekong Delta corpus.
Run: python data/rag/download_playwright.py

CGIAR: uses DSpace 7 REST API (/server/api/core/bitstreams/{uuid}/content)
       which has no rate-limiting, unlike the /bitstreams/{uuid}/download frontend.
MDPI:  uses Playwright browser context to bypass bot detection.
"""

from __future__ import annotations

import os
import re
import ssl
import time
import urllib.request

from playwright.sync_api import sync_playwright

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Only the documents that failed with urllib (CGIAR + MDPI)
DOWNLOADS = [
    {
        "folder": "vietnam-mekong-delta",
        "file": "v01-cgiar-digital-resources-climate-rice-mekong-delta-2022.pdf",
        "url": "https://cgspace.cgiar.org/bitstreams/34c97b3e-3af6-4920-a940-05b5dfe110dd/download",
        "title": "Systematic Review of Digital Resources for Climate-Informed Rice Transitions in Mekong Delta",
    },
    {
        "folder": "vietnam-mekong-delta",
        "file": "v02-cgiar-field-testing-digital-tools-rice-mekong-delta-2023.pdf",
        "url": "https://cgspace.cgiar.org/bitstreams/2165b5af-9148-4402-b4d4-898210fab029/download",
        "title": "Field Testing Digital Tools in Sustainable Rice Production in Mekong Delta, Vietnam",
    },
    {
        "folder": "vietnam-mekong-delta",
        "file": "v03-cgiar-climate-risk-rice-shrimp-mekong-delta-2023.pdf",
        "url": "https://cgspace.cgiar.org/bitstreams/a72d473d-62a7-4f8d-b39c-393bf7a11872/download",
        "title": "Climate Risk & Vulnerability Assessment: Rice-Shrimp Value Chain, Mekong River Delta",
    },
    {
        "folder": "vietnam-mekong-delta",
        "file": "v04-cgiar-1m5r-rice-management-mekong-delta-2021.pdf",
        "url": "https://cgspace.cgiar.org/bitstreams/2aa9df0b-79ac-4310-829e-ba020b824e3d/download",
        "title": "1 Must Do-5 Reductions (1M5R) Rice Management — 104k Farmers in Mekong Delta",
    },
    {
        "folder": "vietnam-mekong-delta",
        "file": "v05-cgiar-climate-change-perceptions-policies-vietnam-2015.pdf",
        "url": "https://cgspace.cgiar.org/bitstreams/5cd42cef-0db6-45ae-94a3-2a09c9df296a/download",
        "title": "Climate Change Perceptions and Policies in Vietnam: 2014 Report",
    },
    {
        "folder": "vietnam-mekong-delta",
        "file": "v06-cgiar-early-rice-planting-impact-mekong-delta-2021.pdf",
        "url": "https://cgspace.cgiar.org/bitstreams/82c89496-41fb-4f71-98b6-96afd4e761a9/download",
        "title": "Assessing Impacts of Early Rice Planting on Households in Mekong River Delta",
    },
    {
        "folder": "vietnam-mekong-delta",
        "file": "v07-cgiar-digital-salinity-maps-mekong-delta-2024.pdf",
        "url": "https://cgspace.cgiar.org/bitstreams/3cfd3c3b-4c9b-4b8a-99bd-cc991e48c8c1/download",
        "title": "Digital Salinity Maps for Crop Vulnerable Areas in Mekong River Delta",
    },
    {
        "folder": "vietnam-mekong-delta",
        "file": "v08-cgiar-land-use-analysis-13-provinces-mekong-delta-2024.pdf",
        "url": "https://cgspace.cgiar.org/bitstreams/e3fd080e-6a37-4a48-ad1e-ffe8b05e99f1/download",
        "title": "Land Use Analysis for 13 Provinces in Vietnamese Mekong Delta (2022)",
    },
    {
        "folder": "vietnam-mekong-delta",
        "file": "v09-cgiar-tra-hat-village-needs-assessment-bac-lieu-2015.pdf",
        "url": "https://cgspace.cgiar.org/bitstreams/16395422-bc34-42c3-a985-6870782d7f76/download",
        "title": "Situation Analysis & Needs Assessment: Tra Hat Village, Bac Lieu Province",
    },
    {
        "folder": "vietnam-mekong-delta",
        "file": "v10-cgiar-climate-info-services-mekong-delta-fgd-2024.pdf",
        "url": "https://cgspace.cgiar.org/bitstreams/387c10c8-d0ec-43c0-b8b1-02b85bae03af/download",
        "title": "Climate Information Services in Mekong River Delta: Focus Group Discussion Guide",
    },
    {
        "folder": "vietnam-mekong-delta",
        "file": "v11-cgiar-ndvi-drought-rice-mekong-delta-2023.pdf",
        "url": "https://cgspace.cgiar.org/bitstreams/62b9ccd3-3727-45ac-8be5-1fcb6f30061f/download",
        "title": "MODIS NDVI Drought Incidence of Rice Areas in Mekong Delta",
    },
    {
        "folder": "vietnam-mekong-delta",
        "file": "v16-mdpi-climate-change-impacts-rice-mekong-delta-2020.pdf",
        "url": "https://www.mdpi.com/2071-1050/12/22/9608/pdf?version=1606126147",
        "title": "Modelling Potential Impacts of Climate Change on Rice Cultivation in Mekong Delta",
    },
    {
        "folder": "vietnam-mekong-delta",
        "file": "v17-mdpi-rice-improvement-vietnam-regional-disparities-2026.pdf",
        "url": "https://www.mdpi.com/2071-1050/18/2/1118/pdf?version=1769174334",
        "title": "Regional Disparities for Rice Improvement in Vietnam",
    },
]


CGIAR_UUID_RE = re.compile(r"/bitstreams/([0-9a-f-]{36})/download")
DSPACE7_API = "https://cgspace.cgiar.org/server/api/core/bitstreams/{uuid}/content"


def download_cgiar(url: str, dest: str) -> bool:
    """Download a CGIAR document via the DSpace 7 REST API (no rate-limiting)."""
    m = CGIAR_UUID_RE.search(url)
    if not m:
        raise RuntimeError(f"Cannot extract UUID from {url}")
    api_url = DSPACE7_API.format(uuid=m.group(1))
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    req = urllib.request.Request(api_url, headers={"User-Agent": "Mozilla/5.0"})
    resp = urllib.request.urlopen(req, context=ctx, timeout=120)
    data = resp.read()
    if len(data) < 1024:
        raise RuntimeError(f"Response too small ({len(data)} bytes)")
    with open(dest, "wb") as f:
        f.write(data)
    return True


def download_mdpi(playwright_ctx, url: str, dest: str) -> bool:
    """Download MDPI PDF via Playwright page navigation."""
    page = playwright_ctx.new_page()
    try:
        resp = page.goto(url, wait_until="networkidle", timeout=90000)
        if resp is None:
            raise RuntimeError("No response received")
        if resp.status >= 400:
            raise RuntimeError(f"HTTP {resp.status}")
        body = resp.body()
        if len(body) < 1024:
            raise RuntimeError(f"Response too small ({len(body)} bytes)")
        with open(dest, "wb") as f:
            f.write(body)
        return True
    finally:
        page.close()


def main():
    succeeded = 0
    failed = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
        )

        for i, dl in enumerate(DOWNLOADS):
            folder = os.path.join(BASE_DIR, dl["folder"])
            os.makedirs(folder, exist_ok=True)
            dest = os.path.join(folder, dl["file"])

            # Skip already downloaded files
            if os.path.exists(dest) and os.path.getsize(dest) > 1024:
                size_kb = os.path.getsize(dest) / 1024
                print(f"  SKIP {size_kb:,.0f} KB  — {dl['title']}")
                succeeded += 1
                continue

            print(f"[{i+1}/{len(DOWNLOADS)}] {dl['file']}")

            try:
                is_cgiar = "cgspace" in dl["url"]
                if is_cgiar:
                    download_cgiar(dl["url"], dest)
                else:
                    download_mdpi(context, dl["url"], dest)

                size_kb = os.path.getsize(dest) / 1024
                label = "dspace-api" if is_cgiar else "playwright"
                print(f"  OK  {size_kb:,.0f} KB  ({label})  — {dl['title']}")
                succeeded += 1

            except Exception as e:
                err = str(e)
                print(f"  FAILED: {err}")
                if os.path.exists(dest):
                    os.remove(dest)
                failed.append({**dl, "error": err})

            # Polite delay between downloads
            if i < len(DOWNLOADS) - 1:
                delay = 5 if "cgspace" in dl["url"] else 3
                print(f"  Waiting {delay}s...")
                time.sleep(delay)

        browser.close()

    print(f"\n{'='*60}")
    print(f"Downloaded: {succeeded}/{len(DOWNLOADS)}")
    if failed:
        print(f"Failed ({len(failed)}):")
        for f in failed:
            print(f"  - {f['title']}: {f.get('error', 'unknown')}")
            print(f"    URL: {f['url']}")


if __name__ == "__main__":
    main()
