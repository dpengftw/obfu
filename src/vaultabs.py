import hashlib
import secrets
import string
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class VaultData:
    """Dataclass to hold vault secret data and metadata."""

    path: str
    secret: str
    tags: list[str]
    resource_id: str | None = None
    version: str | None = None
    md5sum: str | None = None
    sha256sum: str | None = None
    updated_at: str | None = None
    created_at: str | None = None
    kms_id: str | None = None

    def __post_init__(self):
        """Compute checksums after initialization."""
        if self.secret:
            self.md5sum = hashlib.md5(self.secret.encode("utf-8")).hexdigest()  # noqa: S324
            self.sha256sum = hashlib.sha256(self.secret.encode("utf-8")).hexdigest()

class VaultAbs(ABC):
    """Abstract class for vault backends."""

    def __new__(cls, cloud: str):
        if cls is VaultAbs:
            if cloud == "aws":
                from awsimpl import AwsSecretsManager  # noqa: PLC0415
                return super().__new__(AwsSecretsManager)
            if cloud == "awsps":
                from awsimpl import AwsParameterStore  # noqa: PLC0415
                return super().__new__(AwsParameterStore)
            if cloud == "azure":
                from azureimpl import AzureKeyVaultSecret  # noqa: PLC0415
                return super().__new__(AzureKeyVaultSecret)
            if cloud =="gcp":
                from gcpimpl import GcpSecretManager  # noqa: PLC0415
                return super().__new__(GcpSecretManager)
            if cloud in "vault":
                from hashicorpimpl import HashicorpVault  # noqa: PLC0415
                return super().__new__(HashicorpVault)

        return super().__new__(cls)

    @abstractmethod
    def store(self, path: str, secret: str, tags: str) -> str:
        """Store the secret at the specified path."""

    @abstractmethod
    def store_force(self, path: str, secret: str, tags: str) -> str:
        """Store the secret at the specified path, overwriting if it exists."""

    @abstractmethod
    def view(self, path: str) -> VaultData:
        """Abstract method to view the secret."""

    def generate(self, length: int = 32, exc_chars: str = "") -> str:
        """Generate password on the backend and return the password."""
        password = [
            secrets.choice(string.ascii_lowercase),
            secrets.choice(string.ascii_uppercase),
            secrets.choice(string.digits),
            secrets.choice(string.punctuation)
        ]

        alphabet = string.ascii_lowercase + string.ascii_uppercase + string.digits + string.punctuation
        for char in exc_chars:
            alphabet = alphabet.replace(char, "")

        # Fill the rest of the password length with random choices from the full alphabet
        password += [secrets.choice(alphabet) for _ in range(length - 4)]

        # Shuffle the list to ensure character types don't appear in a predictable order
        secrets.SystemRandom().shuffle(password)

        return "".join(password)

    @abstractmethod
    def genstore(self, path:str, length: int = 32, exc_chars: str = "", tags: str = "") -> str:
        """Generate password on the backend, store it, and return the path."""
