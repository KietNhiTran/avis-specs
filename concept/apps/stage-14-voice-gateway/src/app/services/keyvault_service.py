"""Key Vault secret access via managed identity.

Retrieves secrets that cannot use managed identity directly
(e.g., Speech service key for Speaker Verification).
"""

import logging
from functools import lru_cache

from azure.keyvault.secrets import SecretClient

from src.app.config import get_settings
from src.app.identity import get_credential

logger = logging.getLogger(__name__)


@lru_cache()
def _get_secret_client() -> SecretClient:
    """Create and cache the Key Vault SecretClient."""
    settings = get_settings()
    vault_url = f"https://zd-kv-avis-dev-ase.vault.azure.net/"
    credential = get_credential()
    return SecretClient(vault_url=vault_url, credential=credential)


def get_speech_service_key() -> str:
    """Retrieve the Speech service subscription key from Key Vault.

    Speaker Verification SDK does not support AAD token auth,
    so the key must be fetched from Key Vault via managed identity.

    Raises:
        ValueError: If the secret exists but has no value.
    """
    client = _get_secret_client()
    secret = client.get_secret("speech-service-key")

    if secret.value is None:
        raise ValueError(
            "speech-service-key secret exists but has no value (disabled?)"
        )

    logger.info("Retrieved speech-service-key from Key Vault")
    return secret.value