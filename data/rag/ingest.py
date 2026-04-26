"""
AVIS RAG Ingestion Pipeline — Azure AI Search

Ingests PDFs and markdown files into Azure AI Search with crop-extensible schema.
MVP: rice only. Adding a new crop = new folder + re-run with --crop flag.

Usage:
  # First time: create the index
  python data/rag/ingest.py --create-index

  # Ingest rice documents (default)
  python data/rag/ingest.py --crop rice

  # Future: ingest a new crop
  python data/rag/ingest.py --crop cassava --data-dir data/rag/crops/cassava

  # Ingest web-scraped content
  python data/rag/ingest.py --crop rice --content-type web-scraped --data-dir data/rag/web-scraped

  # Re-index everything (deletes and recreates)
  python data/rag/ingest.py --crop rice --rebuild

Requirements:
  pip install azure-search-documents azure-identity openai pymupdf python-dotenv
"""

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

try:
    import fitz  # PyMuPDF
except ImportError:
    fitz = None

try:
    from azure.search.documents import SearchClient
    from azure.search.documents.indexes import SearchIndexClient
    from azure.search.documents.indexes.models import (
        ExhaustiveKnnAlgorithmConfiguration,
        HnswAlgorithmConfiguration,
        SearchableField,
        SearchField,
        SearchFieldDataType,
        SearchIndex,
        SemanticConfiguration,
        SemanticField,
        SemanticPrioritizedFields,
        SemanticSearch,
        SimpleField,
        VectorSearch,
        VectorSearchProfile,
    )
    from azure.identity import DefaultAzureCredential
except ImportError:
    SearchClient = None

try:
    from openai import AzureOpenAI
except ImportError:
    AzureOpenAI = None

from dotenv import load_dotenv

load_dotenv()

# ── Configuration ──────────────────────────────────────────────────────────────

INDEX_NAME = os.getenv("AZURE_SEARCH_INDEX", "avis-rag-knowledge")
SEARCH_ENDPOINT = os.getenv("AZURE_SEARCH_ENDPOINT", "")
SEARCH_API_KEY = os.getenv("AZURE_SEARCH_API_KEY", "")  # optional if using managed identity

OPENAI_ENDPOINT = os.getenv("AZURE_OPENAI_ENDPOINT", "")
OPENAI_API_KEY = os.getenv("AZURE_OPENAI_API_KEY", "")  # optional if using managed identity
OPENAI_API_VERSION = os.getenv("AZURE_OPENAI_API_VERSION", "2024-06-01")
EMBEDDING_MODEL = os.getenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT", "text-embedding-3-large")
EMBEDDING_DIMENSIONS = int(os.getenv("AZURE_OPENAI_EMBEDDING_DIMENSIONS", "1536"))

# Chunking settings
CHUNK_SIZE = 1000        # tokens (approx 4 chars per token)
CHUNK_OVERLAP = 150      # tokens
CHARS_PER_TOKEN = 4      # rough approximation

BASE_DIR = Path(__file__).parent


# ── Index Schema ───────────────────────────────────────────────────────────────
# Designed for multi-crop expansion from day one.
# Adding a new crop does NOT require schema changes — just new documents
# with a different `crop` value. Agents filter at query time.

def get_index_definition() -> "SearchIndex":
    """
    Build the Azure AI Search index schema.

    Key design decisions for crop expansion:
      - `crop` is a top-level filterable field, not baked into the index name
      - One shared index for all crops → cross-crop queries are possible
      - `region` enables geographic filtering (SE Asia, South Asia, Sub-Saharan Africa)
      - `topic` enables domain filtering (agronomic, climate, pest-disease, market, postharvest)
      - Scoring profile boosts by priority within a crop context
    """
    fields = [
        SimpleField(name="id", type=SearchFieldDataType.String, key=True, filterable=True),

        # ── Content ──
        SearchableField(name="content", type=SearchFieldDataType.String, analyzer_name="en.microsoft"),
        SearchField(
            name="content_vector",
            type=SearchFieldDataType.Collection(SearchFieldDataType.Single),
            searchable=True,
            vector_search_dimensions=EMBEDDING_DIMENSIONS,
            vector_search_profile_name="default-hnsw",
        ),
        SearchableField(name="title", type=SearchFieldDataType.String),

        # ── Crop Expansion Fields ──
        SimpleField(name="crop", type=SearchFieldDataType.String, filterable=True, facetable=True),
        SimpleField(name="region", type=SearchFieldDataType.String, filterable=True, facetable=True),
        SimpleField(name="topic", type=SearchFieldDataType.String, filterable=True, facetable=True),

        # ── Source Metadata ──
        SimpleField(name="source_file", type=SearchFieldDataType.String, filterable=True),
        SimpleField(name="source_org", type=SearchFieldDataType.String, filterable=True, facetable=True),
        SimpleField(name="content_type", type=SearchFieldDataType.String, filterable=True),  # pdf | web-scraped
        SimpleField(name="priority", type=SearchFieldDataType.Int32, filterable=True, sortable=True),
        SimpleField(name="page_number", type=SearchFieldDataType.Int32, filterable=True),
        SimpleField(name="chunk_index", type=SearchFieldDataType.Int32),
        SimpleField(name="license", type=SearchFieldDataType.String, filterable=True),
        SimpleField(name="source_url", type=SearchFieldDataType.String),
    ]

    vector_search = VectorSearch(
        algorithms=[
            HnswAlgorithmConfiguration(name="default-hnsw"),
            ExhaustiveKnnAlgorithmConfiguration(name="default-eknn"),
        ],
        profiles=[
            VectorSearchProfile(name="default-hnsw", algorithm_configuration_name="default-hnsw"),
        ],
    )

    return SearchIndex(
        name=INDEX_NAME,
        fields=fields,
        vector_search=vector_search,
        semantic_search=SemanticSearch(
            configurations=[
                SemanticConfiguration(
                    name="default",
                    prioritized_fields=SemanticPrioritizedFields(
                        content_fields=[SemanticField(field_name="content")],
                        title_field=SemanticField(field_name="title"),
                        keywords_fields=[
                            SemanticField(field_name="crop"),
                            SemanticField(field_name="topic"),
                            SemanticField(field_name="region"),
                        ],
                    ),
                )
            ],
            default_configuration_name="default",
        ),
    )


# ── Document Metadata ──────────────────────────────────────────────────────────
# Maps each source folder to its metadata. When adding a new crop, add a new
# entry here or pass metadata via --crop / --region / --topic flags.

FOLDER_METADATA = {
    "priority-1-core-agronomic": {
        "priority": 1,
        "topic": "agronomic",
        "region": "global",
    },
    "priority-2-climate-sea": {
        "priority": 2,
        "topic": "climate",
        "region": "southeast-asia",
    },
    "priority-3-specialized": {
        "priority": 3,
        "topic": "specialized",
        "region": "southeast-asia",
    },
    "vietnam-mekong-delta": {
        "priority": 1,
        "topic": "climate-adaptation",
        "region": "vietnam-mekong-delta",
    },
}

# Detect source org from filename convention: XX-{org}-...
def detect_source_org(filename: str) -> str:
    lower = filename.lower()
    if "-irri-" in lower:
        return "IRRI"
    elif "-fao-" in lower:
        return "FAO"
    elif "-cgiar-" in lower:
        return "CGIAR"
    elif "-mdpi-" in lower:
        return "MDPI"
    elif "-worldbank-" in lower:
        return "World Bank"
    return "unknown"

def detect_license(org: str) -> str:
    return {
        "IRRI": "CC BY-NC-SA 3.0",
        "FAO": "CC BY 4.0",
        "CGIAR": "CC BY-NC 4.0",
        "MDPI": "CC BY 4.0",
        "World Bank": "Open Access",
    }.get(org, "unknown")


# ── Text Extraction ────────────────────────────────────────────────────────────

def extract_text_from_pdf(pdf_path: Path) -> list[dict]:
    """Extract text from a PDF, returning a list of {page, text} dicts."""
    if fitz is None:
        print("  ERROR: PyMuPDF not installed. Run: pip install pymupdf")
        sys.exit(1)

    doc = fitz.open(str(pdf_path))
    pages = []
    for i, page in enumerate(doc, start=1):
        text = page.get_text("text")
        if text.strip():
            pages.append({"page": i, "text": text.strip()})
    doc.close()
    return pages


def extract_text_from_markdown(md_path: Path) -> list[dict]:
    """Extract text from a markdown file, returning [{page: 1, text: ...}]."""
    content = md_path.read_text(encoding="utf-8", errors="replace")
    # Strip YAML frontmatter
    if content.startswith("---"):
        end = content.find("---", 3)
        if end != -1:
            content = content[end + 3:].strip()
    return [{"page": 1, "text": content}] if content else []


# ── Chunking ───────────────────────────────────────────────────────────────────

def chunk_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    """
    Split text into overlapping chunks at paragraph/sentence boundaries.
    chunk_size and overlap are in approximate tokens.
    """
    max_chars = chunk_size * CHARS_PER_TOKEN
    overlap_chars = overlap * CHARS_PER_TOKEN

    # Split into paragraphs first
    paragraphs = re.split(r"\n\s*\n", text)
    chunks = []
    current = ""

    for para in paragraphs:
        para = para.strip()
        if not para:
            continue

        if len(current) + len(para) + 1 <= max_chars:
            current = (current + "\n\n" + para).strip()
        else:
            if current:
                chunks.append(current)
            # Start new chunk with overlap from end of previous
            if chunks and overlap_chars > 0:
                prev = chunks[-1]
                overlap_text = prev[-overlap_chars:]
                # Find sentence boundary in overlap
                sent_break = overlap_text.rfind(". ")
                if sent_break > 0:
                    overlap_text = overlap_text[sent_break + 2:]
                current = overlap_text + "\n\n" + para
            else:
                current = para

            # If single paragraph exceeds max, split by sentences
            if len(current) > max_chars:
                sentences = re.split(r"(?<=[.!?])\s+", current)
                current = ""
                for sent in sentences:
                    if len(current) + len(sent) + 1 <= max_chars:
                        current = (current + " " + sent).strip()
                    else:
                        if current:
                            chunks.append(current)
                        current = sent

    if current.strip():
        chunks.append(current.strip())

    return chunks


# ── Embedding ──────────────────────────────────────────────────────────────────

_openai_client = None

def get_openai_client() -> "AzureOpenAI":
    global _openai_client
    if _openai_client is None:
        if AzureOpenAI is None:
            print("  ERROR: openai SDK not installed. Run: pip install openai")
            sys.exit(1)
        if OPENAI_API_KEY:
            _openai_client = AzureOpenAI(
                azure_endpoint=OPENAI_ENDPOINT,
                api_key=OPENAI_API_KEY,
                api_version=OPENAI_API_VERSION,
            )
        elif os.getenv("AZURE_OPENAI_TOKEN"):
            # Pre-fetched AAD token (useful when az CLI subprocess hangs)
            _openai_client = AzureOpenAI(
                azure_endpoint=OPENAI_ENDPOINT,
                azure_ad_token=os.getenv("AZURE_OPENAI_TOKEN"),
                api_version=OPENAI_API_VERSION,
            )
        else:
            # Use managed identity / Azure CLI credential
            from azure.identity import get_bearer_token_provider
            credential = DefaultAzureCredential()
            token_provider = get_bearer_token_provider(
                credential, "https://cognitiveservices.azure.com/.default"
            )
            _openai_client = AzureOpenAI(
                azure_endpoint=OPENAI_ENDPOINT,
                azure_ad_token_provider=token_provider,
                api_version=OPENAI_API_VERSION,
            )
    return _openai_client


def embed_texts(texts: list[str], batch_size: int = 16) -> list[list[float]]:
    """Generate embeddings for a list of texts in batches."""
    client = get_openai_client()
    all_embeddings = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        response = client.embeddings.create(input=batch, model=EMBEDDING_MODEL, dimensions=EMBEDDING_DIMENSIONS)
        all_embeddings.extend([item.embedding for item in response.data])
    return all_embeddings


# ── Search Client ──────────────────────────────────────────────────────────────

def _search_credential():
    """Return the best available credential for Azure AI Search."""
    if SEARCH_API_KEY:
        from azure.core.credentials import AzureKeyCredential
        return AzureKeyCredential(SEARCH_API_KEY)
    token = os.getenv("AZURE_SEARCH_TOKEN")
    if token:
        from azure.core.credentials import AccessToken
        import time
        class _StaticTokenCredential:
            def get_token(self, *scopes, **kwargs):
                return AccessToken(token, int(time.time()) + 3600)
        return _StaticTokenCredential()
    return DefaultAzureCredential()


def get_search_index_client() -> "SearchIndexClient":
    if SearchClient is None:
        print("  ERROR: azure-search-documents not installed.")
        print("  Run: pip install azure-search-documents azure-identity")
        sys.exit(1)
    return SearchIndexClient(SEARCH_ENDPOINT, _search_credential())


def get_search_client() -> "SearchClient":
    return SearchClient(SEARCH_ENDPOINT, INDEX_NAME, _search_credential())


# ── Index Management ───────────────────────────────────────────────────────────

def create_index(rebuild: bool = False):
    """Create or recreate the Azure AI Search index."""
    client = get_search_index_client()
    index_def = get_index_definition()

    if rebuild:
        try:
            client.delete_index(INDEX_NAME)
            print(f"  Deleted existing index: {INDEX_NAME}")
        except Exception:
            pass

    client.create_or_update_index(index_def)
    print(f"  Index ready: {INDEX_NAME}")
    print(f"  Endpoint: {SEARCH_ENDPOINT}")
    print("  Fields: crop, region, topic, priority (all filterable + facetable)")


# ── Ingestion ──────────────────────────────────────────────────────────────────

def generate_chunk_id(crop: str, source_file: str, chunk_index: int) -> str:
    """Deterministic chunk ID for idempotent upserts."""
    raw = f"{crop}:{source_file}:{chunk_index}"
    return hashlib.sha256(raw.encode()).hexdigest()[:32]


def ingest_pdf(
    pdf_path: Path,
    crop: str,
    priority: int,
    topic: str,
    region: str,
    dry_run: bool = False,
) -> list[dict]:
    """Process a single PDF → chunks → documents ready for upload."""
    filename = pdf_path.name
    org = detect_source_org(filename)
    lic = detect_license(org)

    pages = extract_text_from_pdf(pdf_path)
    if not pages:
        print(f"  SKIP (no text): {filename}")
        return []

    # Combine all pages, tracking page boundaries
    documents = []
    chunk_idx = 0

    for page_info in pages:
        page_chunks = chunk_text(page_info["text"])
        for chunk in page_chunks:
            if len(chunk.strip()) < 50:
                continue
            doc = {
                "id": generate_chunk_id(crop, filename, chunk_idx),
                "content": chunk,
                "title": filename.replace(".pdf", "").replace("-", " "),
                "crop": crop,
                "region": region,
                "topic": topic,
                "source_file": filename,
                "source_org": org,
                "content_type": "pdf",
                "priority": priority,
                "page_number": page_info["page"],
                "chunk_index": chunk_idx,
                "license": lic,
                "source_url": "",
            }
            documents.append(doc)
            chunk_idx += 1

    print(f"  {filename}: {len(pages)} pages → {len(documents)} chunks")
    return documents


def ingest_markdown(
    md_path: Path,
    crop: str,
    priority: int = 4,
    topic: str = "agronomic",
    region: str = "southeast-asia",
    dry_run: bool = False,
) -> list[dict]:
    """Process a single markdown file → chunks → documents."""
    filename = md_path.name
    pages = extract_text_from_markdown(md_path)
    if not pages:
        print(f"  SKIP (empty): {filename}")
        return []

    # Try to extract source URL from frontmatter
    raw = md_path.read_text(encoding="utf-8", errors="replace")
    source_url = ""
    url_match = re.search(r"^url:\s*(.+)$", raw, re.MULTILINE)
    if url_match:
        source_url = url_match.group(1).strip()

    documents = []
    chunk_idx = 0
    for page_info in pages:
        page_chunks = chunk_text(page_info["text"])
        for chunk in page_chunks:
            if len(chunk.strip()) < 50:
                continue
            doc = {
                "id": generate_chunk_id(crop, filename, chunk_idx),
                "content": chunk,
                "title": filename.replace(".md", "").replace("-", " "),
                "crop": crop,
                "region": region,
                "topic": topic,
                "source_file": filename,
                "source_org": "IRRI",
                "content_type": "web-scraped",
                "priority": priority,
                "page_number": 1,
                "chunk_index": chunk_idx,
                "license": "CC BY-NC-SA 3.0",
                "source_url": source_url,
            }
            documents.append(doc)
            chunk_idx += 1

    print(f"  {filename}: {len(documents)} chunks")
    return documents


def upload_documents(documents: list[dict], dry_run: bool = False):
    """Embed and upload documents to Azure AI Search."""
    if not documents:
        return

    if dry_run:
        print(f"\n  DRY RUN: Would embed and upload {len(documents)} documents")
        # Save to local JSON for inspection (no embeddings in dry-run)
        out_path = BASE_DIR / "dry-run-output.json"
        preview = [{k: v for k, v in d.items() if k != "content_vector"} for d in documents]
        out_path.write_text(json.dumps(preview, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"  Preview saved: {out_path}")
        return

    # Generate embeddings
    print(f"\n  Generating embeddings for {len(documents)} chunks...")
    texts = [doc["content"] for doc in documents]
    embeddings = embed_texts(texts)

    for doc, emb in zip(documents, embeddings):
        doc["content_vector"] = emb

    # Upload in batches of 100
    client = get_search_client()
    batch_size = 100
    for i in range(0, len(documents), batch_size):
        batch = documents[i : i + batch_size]
        result = client.upload_documents(batch)
        succeeded = sum(1 for r in result if r.succeeded)
        print(f"  Uploaded batch {i // batch_size + 1}: {succeeded}/{len(batch)} succeeded")


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="AVIS RAG Ingestion → Azure AI Search")
    parser.add_argument("--crop", default="rice", help="Crop name (default: rice)")
    parser.add_argument("--region", default=None, help="Override region for all docs")
    parser.add_argument("--topic", default=None, help="Override topic for all docs")
    parser.add_argument("--data-dir", default=None, help="Override data directory")
    parser.add_argument("--content-type", default="pdf", choices=["pdf", "web-scraped", "all"],
                        help="What to ingest (default: pdf)")
    parser.add_argument("--create-index", action="store_true", help="Create/update the search index")
    parser.add_argument("--rebuild", action="store_true", help="Delete and recreate the index")
    parser.add_argument("--dry-run", action="store_true",
                        help="Extract and chunk but don't upload (saves JSON preview)")
    args = parser.parse_args()

    print("AVIS RAG Ingestion Pipeline")
    print(f"  Crop:    {args.crop}")
    print(f"  Index:   {INDEX_NAME}")
    print(f"  Mode:    {'DRY RUN' if args.dry_run else 'LIVE'}")
    print()

    # ── Create index ──
    if args.create_index or args.rebuild:
        create_index(rebuild=args.rebuild)
        if args.create_index and not args.data_dir:
            return  # Just creating index, not ingesting

    # ── Determine data directories ──
    all_documents = []

    if args.content_type in ("pdf", "all"):
        if args.data_dir:
            pdf_dirs = [Path(args.data_dir)]
        else:
            pdf_dirs = [
                BASE_DIR / "priority-1-core-agronomic",
                BASE_DIR / "priority-2-climate-sea",
                BASE_DIR / "priority-3-specialized",
                BASE_DIR / "vietnam-mekong-delta",
            ]

        for pdf_dir in pdf_dirs:
            if not pdf_dir.exists():
                print(f"  SKIP: {pdf_dir} does not exist")
                continue

            folder_name = pdf_dir.name
            meta = FOLDER_METADATA.get(folder_name, {"priority": 3, "topic": "general", "region": "global"})
            priority = meta["priority"]
            topic = args.topic or meta["topic"]
            region = args.region or meta["region"]

            print(f"\n── {folder_name} (priority {priority}, {topic}, {region}) ──")

            for pdf_file in sorted(pdf_dir.glob("*.pdf")):
                docs = ingest_pdf(pdf_file, args.crop, priority, topic, region, args.dry_run)
                all_documents.extend(docs)

    if args.content_type in ("web-scraped", "all"):
        web_dir = Path(args.data_dir) if args.data_dir else BASE_DIR / "web-scraped"
        if web_dir.exists():
            print("\n── web-scraped content ──")
            for md_file in sorted(web_dir.rglob("*.md")):
                # Infer topic from subfolder
                rel = md_file.relative_to(web_dir)
                subfolder = str(rel.parent)
                topic_map = {
                    "step-by-step": "agronomic",
                    "rice-doctor": "pest-disease",
                    "training": "agronomic",
                }
                topic = args.topic or topic_map.get(subfolder.split("/")[0] if "/" in subfolder or "\\" in subfolder else subfolder, "agronomic")
                region = args.region or "southeast-asia"

                docs = ingest_markdown(md_file, args.crop, priority=4, topic=topic, region=region)
                all_documents.extend(docs)

    # ── Summary ──
    print(f"\n{'='*60}")
    print(f"Total chunks: {len(all_documents)}")

    if all_documents:
        # Show distribution
        by_topic = {}
        for d in all_documents:
            by_topic.setdefault(d["topic"], 0)
            by_topic[d["topic"]] += 1
        for t, c in sorted(by_topic.items()):
            print(f"  {t}: {c} chunks")

        if not args.dry_run and not SEARCH_ENDPOINT:
            print("\n  No AZURE_SEARCH_ENDPOINT configured.")
            print("  Set environment variables or create a .env file. Switching to dry-run.")
            args.dry_run = True

        upload_documents(all_documents, dry_run=args.dry_run)

    print("\nDone.")


if __name__ == "__main__":
    main()
