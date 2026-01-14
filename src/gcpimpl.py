import json
import os

from google.api_core.exceptions import NotFound
from google.cloud import secretmanager

from vaultabs import VaultAbs, VaultData


class GcpSecretManager(VaultAbs):
    """GCP Secret Manager implementation of the VaultAbs abstract class."""

    def __init__(self, provider: str = "gcp"):
        self.provider = provider
        self.client = None

    def __enter__(self) -> VaultAbs:
        self.client = secretmanager.SecretManagerServiceClient()
        return self

    def __exit__(self, exc_type, exc_valut, traceback):
        pass

    def store(self, path: str, secret: str, tags: str) -> str:
        """
        Store a secret in GCP Secret Manager.

        :param secret: Secret in cleartext to store
        :param path: Path in the format 'project_id/secret_name'
        :return: The key used to store the secret
        """
        project_id = self._get_project_id()
        parent = f"projects/{project_id}"

        # Create the secret
        self.client.create_secret(
            request={
                "parent": parent,
                "secret_id": path,
                "secret": {"replication": {"automatic": {}},
                           "labels": self._process_tags(tags)},
            }
        )

        # Add the secret version
        self.client.add_secret_version(
            request={
                "parent": f"{parent}/secrets/{path}",
                "payload": {"data": secret.encode("UTF-8")},
            }
        )

        return path

    def store_force(self, path: str, secret: str, tags: str) -> str:
        """
        Forcibly store a secret in GCP Secret Manager by overwriting if it exists.

        :param secret: Secret in cleartext to store
        :param path: Path in the format 'project_id/secret_name'
        :return: The key used to store the secret
        """
        project_id = self._get_project_id()
        parent = f"projects/{project_id}"

        try:
            self.view(path)
        except NotFound:
            return self.store(path, secret, tags)

        if tags:
            response = self.client.update_secret(
                request={
                    "secret": {
                        "name": self.client.secret_path(project_id, path),
                        "labels": self._process_tags(tags)
                    },
                    "update_mask": {"paths": ["labels"]}
                }
            )

        if response:
            # Add the secret version
            self.client.add_secret_version(
                request={
                    "parent": f"{parent}/secrets/{path}",
                    "payload": {"data": secret.encode("UTF-8")},
                }
            )

        return path

    def view(self, path: str) -> dict:
        """
        View a secret stored in GCP Secret Manager.

        :param path: Path in the format 'project_id/secret_name'

        :return: The secret in cleartext
        """
        project_id = self._get_project_id()
        parent = f"projects/{project_id}"

        secret = self.client.get_secret(request={"name": f"{parent}/secrets/{path}"})
        secret_version = self.client.access_secret_version(request={"name": f"{parent}/secrets/{path}/versions/latest"})

        return VaultData(
            path=f"{parent}/secrets/{path}",
            secret=secret_version.payload.data.decode("UTF-8"),
            tags=secret.labels,
            version=secret_version.name.split("/")[-1],
            created_at=secret.create_time
        )

    def genstore(self, length:str = 32, exc_chars:str = "", path: str = "", tags: str = "") -> str:
        """Generate a secret and store it in GCP Secret Manager."""
        return self.store(self.generate(length, exc_chars), path, tags)

    def _get_project_id(self) -> str:
        """Get the GCP project ID from the environment variable."""
        project_id = os.getenv("GOOGLE_CLOUD_PROJECT")
        if not project_id:
            raise ValueError("GOOGLE_CLOUD_PROJECT environment variable is not set.")

        return project_id

    def _process_tags(self, tags: str) -> dict:
        """Convert tags into a dictionary."""
        if not tags:
            return {}

        if type(tags) is str:
            return json.loads(os.path.expandvars(tags))

        if type(tags) is list:
            return json.loads(os.path.expandvars(tags[0]))

        if type(tags) is dict:
            return tags
