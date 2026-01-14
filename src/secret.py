import os
from argparse import Namespace

from vaultabs import VaultAbs


class Secret:
    """Secret contains all data and metadata required for secret storage."""

    def __init__(self, args: Namespace) -> None:
        """
        Initialize all required variables for all cloud providers.

        Args:
            args: Argprase arguments

        Returns: None

        """
        self.kv_name = args.kv_name
        if os.getenv("KEY_VAULT_NAME") is None and args.kv_name is not None:
            os.environ["KEY_VAULT_NAME"] = args.kv_name

        self.project_id = args.project_id
        if os.getenv("GOOGLE_CLOUD_PROJECT") is None and args.project_id is not None:
            os.environ["GOOGLE_CLOUD_PROJECT"] = args.project_id

        self.cloud = args.cloud

        self.kms_key_id = vars(args).get("kms_key_id", None)

    def store(self, key: str, secret: str, tags: str) -> str:
        """
        Stores the secret into the vault.

        Args:
            secret: the secret in cleartext to store
            key: key or path of the secret
            tags: labels to tag the secret with

        Returns: the key used to store the secret

        """
        if secret:
            with VaultAbs(self.cloud) as vault:
                return vault.store(key, secret, tags)

    def store_force(self, key: str, secret: str, tags: str) -> str:
        """
        Stores the secret into the vault, overwriting if it exists.

        Args:
            secret: the secret in cleartext to store
            key: key or path of the secret
            tags: labels to tag the secret with

        Returns: the key used to store the secret

        """
        if secret:
            with VaultAbs(self.cloud) as vault:
                return vault.store_force(key, secret, tags)

    def view(self, key: str) -> str:
        """
        Retrieves a secret from the vault.

        Args:
            key: key or path of the secret

        Returns: the cleartext secret

        """
        with VaultAbs(self.cloud) as vault:
            return vault.view(key)

    def generate(self, length: int, exc_chars: str) -> str:
        """
        Generates a secret on the backend and returns the path.

        Args:
            length: length of the secret to generate
            exc_chars: characters to exclude from the generated secret

        Returns: the generated secret

        """
        with VaultAbs(self.cloud) as vault:
            return vault.generate(length, exc_chars)
