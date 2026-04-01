"""
Download FAO/IRRI rice documents for AVIS RAG knowledge base.
Run: python data/rag/download_documents.py

Documents are organized by priority tier:
  priority-1-core-agronomic/  — Load first into vector store
  priority-2-climate-sea/     — Climate & SE Asia context
  priority-3-specialized/     — Specialized topics
"""

import os
import random
import sys
import time
import urllib.request
import ssl

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Some servers need a browser-like User-Agent
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

# SSL context that doesn't fail on older certs
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

DOWNLOADS = [
    # ── Priority 1: Core Agronomic Knowledge ──
    {
        "folder": "priority-1-core-agronomic",
        "file": "01-irri-12-steps-successful-rice-production.pdf",
        "url": "http://www.knowledgebank.irri.org/images/docs/12-Steps-Required-for-Successful-Rice-Production.pdf",
        "title": "12 Steps Required for Successful Rice Production",
        "source": "IRRI",
    },
    {
        "folder": "priority-1-core-agronomic",
        "file": "02-irri-farmers-primer-growing-rice.pdf",
        "url": "http://books.irri.org/9712200299_content.pdf",
        "title": "A Farmer's Primer on Growing Rice",
        "source": "IRRI",
    },
    {
        "folder": "priority-1-core-agronomic",
        "file": "03-fao-save-and-grow-in-practice-2015.pdf",
        "url": "https://openknowledge.fao.org/server/api/core/bitstreams/3e1dfd06-2fd0-43b2-83d0-b07506e25da1/content",
        "title": "Save and Grow in Practice: Maize, Rice, Wheat",
        "source": "FAO",
    },
    # ── Priority 2: SE Asia & Climate Adaptation ──
    {
        "folder": "priority-2-climate-sea",
        "file": "06-irri-bmp-rainfed-rice-cambodia.pdf",
        "url": "http://www.knowledgebank.irri.org/images/docs/Best-Management-Practices-for-rainfed-lowland-rice-in-Cambodia-Kampong-Cham-and-Siem-Reap-province.pdf",
        "title": "Best Management Practices for Rainfed Lowland Rice in Cambodia",
        "source": "IRRI",
    },
    {
        "folder": "priority-2-climate-sea",
        "file": "07-irri-bmp-rainfed-rice-lao-pdr.pdf",
        "url": "http://www.knowledgebank.irri.org/images/docs/Best-Management-Practices-for-rainfed-lowland-rice-in-Lao-PDR.pdf",
        "title": "Best Management Practices for Rainfed Lowland Rice in Lao PDR",
        "source": "IRRI",
    },
    {
        "folder": "priority-2-climate-sea",
        "file": "08-fao-climate-change-rice-economy-asia-2018.pdf",
        "url": "https://openknowledge.fao.org/server/api/core/bitstreams/228de799-d90c-43e1-8b38-a9c9dbf000d9/content",
        "title": "Climate Change and Rice Economy in Asia (2018)",
        "source": "FAO",
    },
    {
        "folder": "priority-2-climate-sea",
        "file": "09-fao-rice-landscapes-climate-change-asia-2019.pdf",
        "url": "https://openknowledge.fao.org/server/api/core/bitstreams/61b18be0-b95b-49ee-acc0-8c474ff61f79/content",
        "title": "Rice Landscapes and Climate Change: Climate-Smart Rice in Asia (2019)",
        "source": "FAO",
    },
    {
        "folder": "priority-2-climate-sea",
        "file": "10-fao-agroforestry-rice-landscapes-sea-2017.pdf",
        "url": "https://openknowledge.fao.org/server/api/core/bitstreams/4e26c3d6-39fc-4c67-afdf-43b106f213c7/content",
        "title": "Agroforestry in Rice Production Landscapes in SE Asia (2017)",
        "source": "FAO",
    },
    # ── Priority 3: Specialized Topics ──
    {
        "folder": "priority-3-specialized",
        "file": "11-irri-primer-organic-rice-farming.pdf",
        "url": "http://books.irri.org/9711041898_content.pdf",
        "title": "A Primer on Organic-based Rice Farming",
        "source": "IRRI",
    },

    {
        "folder": "priority-3-specialized",
        "file": "14-fao-multiple-goods-services-asian-rice-2014.pdf",
        "url": "https://openknowledge.fao.org/server/api/core/bitstreams/eeb48cda-a0d8-46e4-8069-931a82f69d0a/content",
        "title": "The Multiple Goods and Services of Asian Rice Production Systems (2014)",
        "source": "FAO",
    },

    # ── Vietnam / Mekong Delta ──
    # Priority 1: Core Vietnam rice & climate documents (CGIAR Asian Mega-Deltas)
    {
        "folder": "vietnam-mekong-delta",
        "file": "v01-cgiar-digital-resources-climate-rice-mekong-delta-2022.pdf",
        "url": "https://cgspace.cgiar.org/bitstreams/34c97b3e-3af6-4920-a940-05b5dfe110dd/download",
        "title": "Systematic Review of Digital Resources for Climate-Informed Rice Transitions in Mekong Delta",
        "source": "CGIAR",
    },
    {
        "folder": "vietnam-mekong-delta",
        "file": "v02-cgiar-field-testing-digital-tools-rice-mekong-delta-2023.pdf",
        "url": "https://cgspace.cgiar.org/bitstreams/2165b5af-9148-4402-b4d4-898210fab029/download",
        "title": "Field Testing Digital Tools in Sustainable Rice Production in Mekong Delta, Vietnam",
        "source": "CGIAR",
    },
    {
        "folder": "vietnam-mekong-delta",
        "file": "v03-cgiar-climate-risk-rice-shrimp-mekong-delta-2023.pdf",
        "url": "https://cgspace.cgiar.org/bitstreams/a72d473d-62a7-4f8d-b39c-393bf7a11872/download",
        "title": "Climate Risk & Vulnerability Assessment: Rice-Shrimp Value Chain, Mekong River Delta",
        "source": "CGIAR",
    },
    {
        "folder": "vietnam-mekong-delta",
        "file": "v04-cgiar-1m5r-rice-management-mekong-delta-2021.pdf",
        "url": "https://cgspace.cgiar.org/bitstreams/2aa9df0b-79ac-4310-829e-ba020b824e3d/download",
        "title": "1 Must Do-5 Reductions (1M5R) Rice Management — 104k Farmers in Mekong Delta",
        "source": "CGIAR",
    },
    {
        "folder": "vietnam-mekong-delta",
        "file": "v05-cgiar-climate-change-perceptions-policies-vietnam-2015.pdf",
        "url": "https://cgspace.cgiar.org/bitstreams/5cd42cef-0db6-45ae-94a3-2a09c9df296a/download",
        "title": "Climate Change Perceptions and Policies in Vietnam: 2014 Report",
        "source": "CGIAR",
    },
    {
        "folder": "vietnam-mekong-delta",
        "file": "v06-cgiar-early-rice-planting-impact-mekong-delta-2021.pdf",
        "url": "https://cgspace.cgiar.org/bitstreams/82c89496-41fb-4f71-98b6-96afd4e761a9/download",
        "title": "Assessing Impacts of Early Rice Planting on Households in Mekong River Delta",
        "source": "CGIAR",
    },
    # Priority 2: Climate resilience & salinity context
    {
        "folder": "vietnam-mekong-delta",
        "file": "v07-cgiar-digital-salinity-maps-mekong-delta-2024.pdf",
        "url": "https://cgspace.cgiar.org/bitstreams/3cfd3c3b-4c9b-4b8a-99bd-cc991e48c8c1/download",
        "title": "Digital Salinity Maps for Crop Vulnerable Areas in Mekong River Delta",
        "source": "CGIAR",
    },
    {
        "folder": "vietnam-mekong-delta",
        "file": "v08-cgiar-land-use-analysis-13-provinces-mekong-delta-2024.pdf",
        "url": "https://cgspace.cgiar.org/bitstreams/e3fd080e-6a37-4a48-ad1e-ffe8b05e99f1/download",
        "title": "Land Use Analysis for 13 Provinces in Vietnamese Mekong Delta (2022)",
        "source": "CGIAR",
    },
    {
        "folder": "vietnam-mekong-delta",
        "file": "v09-cgiar-tra-hat-village-needs-assessment-bac-lieu-2015.pdf",
        "url": "https://cgspace.cgiar.org/bitstreams/16395422-bc34-42c3-a985-6870782d7f76/download",
        "title": "Situation Analysis & Needs Assessment: Tra Hat Village, Bac Lieu Province",
        "source": "CGIAR",
    },
    {
        "folder": "vietnam-mekong-delta",
        "file": "v10-cgiar-climate-info-services-mekong-delta-fgd-2024.pdf",
        "url": "https://cgspace.cgiar.org/bitstreams/387c10c8-d0ec-43c0-b8b1-02b85bae03af/download",
        "title": "Climate Information Services in Mekong River Delta: Focus Group Discussion Guide",
        "source": "CGIAR",
    },
    {
        "folder": "vietnam-mekong-delta",
        "file": "v11-cgiar-ndvi-drought-rice-mekong-delta-2023.pdf",
        "url": "https://cgspace.cgiar.org/bitstreams/62b9ccd3-3727-45ac-8be5-1fcb6f30061f/download",
        "title": "MODIS NDVI Drought Incidence of Rice Areas in Mekong Delta",
        "source": "CGIAR",
    },
    # Open-access journal articles (MDPI — CC BY 4.0)
    {
        "folder": "vietnam-mekong-delta",
        "file": "v16-mdpi-climate-change-impacts-rice-mekong-delta-2020.pdf",
        "url": "https://www.mdpi.com/2071-1050/12/22/9608/pdf?version=1606126147",
        "title": "Modelling Potential Impacts of Climate Change on Rice Cultivation in Mekong Delta",
        "source": "MDPI",
    },
    {
        "folder": "vietnam-mekong-delta",
        "file": "v17-mdpi-rice-improvement-vietnam-regional-disparities-2026.pdf",
        "url": "https://www.mdpi.com/2071-1050/18/2/1118/pdf?version=1769174334",
        "title": "Regional Disparities for Rice Improvement in Vietnam",
        "source": "MDPI",
    },
]


def download_file(url: str, dest: str, title: str, max_retries: int = 5) -> bool:
    """Download a single file with exponential backoff retry."""
    for attempt in range(max_retries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, context=CTX, timeout=120) as resp:
                data = resp.read()
                with open(dest, "wb") as f:
                    f.write(data)
            size_kb = os.path.getsize(dest) / 1024
            print(f"  OK  {size_kb:,.0f} KB  — {title}")
            return True
        except Exception as e:
            wait = min(2 ** (attempt + 1) + random.uniform(0, 2), 60)
            print(f"  Attempt {attempt+1} failed: {e}  (retry in {wait:.0f}s)")
            time.sleep(wait)
    print(f"  FAILED after {max_retries} attempts: {title}")
    return False


def main():
    succeeded = 0
    failed = []

    for dl in DOWNLOADS:
        folder = os.path.join(BASE_DIR, dl["folder"])
        os.makedirs(folder, exist_ok=True)
        dest = os.path.join(folder, dl["file"])

        if os.path.exists(dest) and os.path.getsize(dest) > 1024:
            size_kb = os.path.getsize(dest) / 1024
            print(f"  SKIP {size_kb:,.0f} KB  — {dl['title']} (already downloaded)")
            succeeded += 1
            continue

        print(f"Downloading [{dl['source']}] {dl['file']}...")
        # Polite delay between downloads to avoid rate-limiting
        time.sleep(3 if "cgspace" in dl["url"] else 1)
        if download_file(dl["url"], dest, dl["title"]):
            succeeded += 1
        else:
            failed.append(dl)

    print(f"\n{'='*60}")
    print(f"Downloaded: {succeeded}/{len(DOWNLOADS)}")
    if failed:
        print(f"Failed ({len(failed)}):")
        for f in failed:
            print(f"  - {f['title']}: {f['url']}")
        print("\nTo retry failed downloads, just run this script again.")
        print("Already-downloaded files will be skipped.")


if __name__ == "__main__":
    main()
