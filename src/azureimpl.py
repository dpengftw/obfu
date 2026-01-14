import json
import os

from azure.core.exceptions import ResourceNotFoundError
from azure.identity import DefaultAzureCredential
from azure.keyvault.secrets import SecretClient

from vaultabs import VaultAbs, VaultData


class AzureKeyVaultSecret(VaultAbs):
    """Azure Key Vault secret management implementation."""

    def __init__(self, provider: str = "azure") -> None:
        self.provider = provider
        self.addr = f"https://{os.getenv("KEY_VAULT_NAME")}.vault.azure.net"

    def __enter__(self) -> VaultAbs:
        self.client = SecretClient(vault_url=self.addr, credential=DefaultAzureCredential())
        return self

    def __exit__(self, exc_type, exc_valut, traceback):
        self.client.close()

    def store(self, path: str, secret: str, tags: str) -> str:
        """Store the secret at the specified path."""
        try:
            secret = self.view(path)

        except ResourceNotFoundError:
            return self.store_force(path, secret, tags)

    def store_force(self, path: str, secret: str, tags: str) -> str:
        """Store the secret at the specified path, overwriting if it exists."""
        kv_secret = self.client.set_secret(path, secret, tags=self._process_tags(tags))

        if kv_secret:
            return path

    def view(self, path: str) -> dict:
        """Method to view the secret."""
        secret = self.client.get_secret(path)
        return VaultData(path=path,
                         secret=secret.value,
                         tags=secret.properties.tags,
                         resource_id=secret.id,
                         version=secret.properties.version,
                         created_at=secret.properties.created_on,
                         updated_at=secret.properties.updated_on)

    def genstore(self, path: str, exc_chars:str = "", length: int = 32, tags: str = "") -> str:
        """Generate and store a secret at the specified path."""
        return self.store(path, self.generate(length = length, exc_chars=exc_chars), tags=tags)

    def _process_tags(self, tags: str) -> dict:
        """Process tags and convert it to dictionary."""
        if type(tags) is list:
            return json.loads(os.path.expandvars(tags[0]))

        if type(tags) is str:
            return json.loads(os.path.expandvars(tags))
