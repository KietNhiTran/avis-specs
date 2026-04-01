"""Embedding generation via APIM AI Gateway → AI Foundry Model Router."""

import logging

import httpx

from src.identity import get_credential

logger = logging.getLogger(__name__)

_EMBEDDING_DEPLOYMENT = "text-embedding-ada-002"
_COGNITIVE_SERVICES_SCOPE = "https://cognitiveservices.azure.com/.default"
_BATCH_SIZE = 16


def _get_access_token() -> str:
    """Acquire an access token for Azure Cognitive Services."""
    credential = get_credential()
    token = credential.get_token(_COGNITIVE_SERVICES_SCOPE)
    return token.token


def _generate_embedding_batch(
    apim_url: str,
    texts: list[str],
    access_token: str,
) -> list[list[float]]:
    """Generate embeddings for a batch of texts via APIM AI Gateway."""
    url = f"{apim_url.rstrip('/')}/openai/deployments/{_EMBEDDING_DEPLOYMENT}/embeddings?api-version=2024-06-01"

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
    }

    payload = {
        "input": texts,
        "model": _EMBEDDING_DEPLOYMENT,
    }

    with httpx.Client(timeout=60.0) as client:
        response = client.post(url, json=payload, headers=headers)
        response.raise_for_status()
        result = response.json()

    # Sort by index to maintain order
    data = sorted(result["data"], key=lambda x: x["index"])
    return [item["embedding"] for item in data]


def generate_embeddings(apim_url: str, texts: list[str]) -> list[list[float]]:
    """Generate embeddings for a list of texts, batching as needed.

    Returns a list of embedding vectors (1536 dimensions each) in the same
    order as the input texts.
    """
    if not texts:
        return []

    access_token = _get_access_token()
    all_embeddings: list[list[float]] = []

    for i in range(0, len(texts), _BATCH_SIZE):
        batch = texts[i : i + _BATCH_SIZE]
        logger.info(
            "Generating embeddings for batch %d-%d of %d texts",
            i + 1,
            min(i + _BATCH_SIZE, len(texts)),
            len(texts),
        )
        batch_embeddings = _generate_embedding_batch(apim_url, batch, access_token)
        all_embeddings.extend(batch_embeddings)

    logger.info("Generated %d embeddings total", len(all_embeddings))
    return all_embeddings