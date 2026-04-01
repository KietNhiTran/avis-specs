"""Key Vault client for retrieving secrets."""

import logging
from functools import lru_cache

from azure.keyvault.secrets import SecretClient

from src.identity import get_credential

logger = logging.getLogger(__name__)


@lru_cache()
def get_keyvault_client(vault_url: str) -> SecretClient:
    """Create a Key Vault client authenticated via managed identity."""
    credential = get_credential()
    logger.info("Creating Key Vault client for: %s", vault_url)
    return SecretClient(vault_url=vault_url, credential=credential)


def get_secret_value(vault_url: str, secret_name: str) -> str:
    """Retrieve a secret value from Key Vault."""
    client = get_keyvault_client(vault_url)
    secret = client.get_secret(secret_name)
    logger.info("Retrieved secret: %s", secret_name)
    return secret.value