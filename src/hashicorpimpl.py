import json
import os

import hvac

from vaultabs import VaultAbs, VaultData


class HashicorpVault(VaultAbs):
    """Interface to support Hashicorp Vault."""

    def __init__(self, provider: str = "vault"):
        self.provider = provider
        self.client = None

    def __enter__(self) -> VaultAbs:
        self.addr = os.getenv("VAULT_ADDR", "http://127.0.0.1:8200")
        self.token = os.getenv("VAULT_TOKEN")
        self.client = hvac.Client(url=self.addr, token=self.token)
        return self

    def __exit__(self, exc_type, exc_valut, traceback):
        pass

    def store(self, path: str, secret: str, tags: str) -> str:
        """Stores a secret into Vault."""
        create_response = self.client.secrets.kv.v2.create_or_update_secret(path=path,
                                                          secret={"password": secret},
                                                          cas=0)

        if create_response:
            self.client.secrets.kv.v2.update_metadata(path=path,
                                                      custom_metadata=self._process_tags(tags))

            return path

    def store_force(self, path: str, secret: str, tags: str) -> str:
        """Forcibly stores a secret into Vault, overwriting if it exists."""
        create_response = self.client.secrets.kv.v2.create_or_update_secret(path=path,
                                                          secret={"password": secret})

        if create_response:
            self.client.secrets.kv.v2.update_metadata(path=path,
                                                      custom_metadata=self._process_tags(tags))

            return path

    def view(self, path: str) -> str:
        """Views a secret from Vault."""
        secret_metadata = self.client.secrets.kv.v2.read_secret_metadata(path=path)
        secret_data = self.client.secrets.kv.read_secret_version(path=path)

        return VaultData(
            path=path,
            secret=secret_data["data"]["data"]["password"],
            tags=secret_metadata["data"]["custom_metadata"],
            version=secret_metadata["data"]["current_version"],
            created_at=secret_metadata["data"]["created_time"],
            updated_at=secret_metadata["data"]["updated_time"]
        )

    def genstore(self, length: int = 32, exc_chars: str = "", path: str = "generated_secret", tags: str = "") -> str:
        """Generates a password, stores it, and returns the path used to store it at."""
        return self.store(path, self.generate(length, exc_chars), tags)

    def _process_tags(self, tags: str) -> dict:
        """Process tags and return a dictionary of tags"""
        if type(tags) is str:
            return json.loads(os.path.expandvars(tags))

        if type(tags) is list:
            return json.loads(os.path.expandvars(tags[0]))
