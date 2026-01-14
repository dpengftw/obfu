import base64
import getpass
import gzip
import logging
import os
from argparse import ArgumentParser, Namespace
from pathlib import Path

from secret import Secret

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

def main():
    parser = ArgumentParser(prog="obfu(scate)",
                            description="Manage secrets in various vault providers.")

    parser.add_argument("-c", "--cloud", default="aws", choices=["gcp", "aws",  "awsps", "azure", "vault"], help="Cloud provider to use")
    parser.add_argument("--kv-name", default=os.getenv("KEY_VAULT_NAME"), help="Azure Key Vault name (if using Azure provider)")
    parser.add_argument("-p", "--prefix", help="Prefix to pad onto the key or path")
    parser.add_argument("--separator", default="/", help="Separator to use when padding prefix onto key or path")
    parser.add_argument("--project-id", default=os.getenv("CLOUDSDK_CORE_PROJECT"), help="GCP Project ID (if using GCP provider)")
    parser.add_argument("--region", default=os.getenv("AWS_REGION", "us-east-1"), help="Region for the cloud provider")
    parser.add_argument("--tags", nargs="*", help="Tags to associate with the secret (if supported by the provider)")
    parser.add_argument("--vault-addr", default=os.getenv("VAULT_ADDR", "http://127.0.0.1:8200"), help="Address of the Hashicorp Vault server (if using vault provider)")
    parser.add_argument("--vault-namespace", default=os.getenv("VAULT_NAMESPACE"), help="Namespace for the Hashicorp Vault server (if using vault provider)")
    parser.add_argument("--vault-token", default=os.getenv("VAULT_TOKEN"), help="Token for the Hashicorp Vault server (if using vault provider)")

    subparsers = parser.add_subparsers()
    parser_store = subparsers.add_parser("store", help="Store a secret into vault")
    parser_store.set_defaults(func=store)
    parser_view = subparsers.add_parser("view", help="View a secret based on path given")
    parser_view.set_defaults(func=view)
    parser_generate = subparsers.add_parser("generate", help="Generate a secret")
    parser_generate.set_defaults(func=generate)
    parser_genstore = subparsers.add_parser("genstore", help="Generate a secret and store into vault")
    parser_genstore.set_defaults(func=genstore)

    parser_store.add_argument("key", help="Key or path to the secret")
    parser_store.add_argument("--secret", help="Secret in cleartext to store")
    parser_store.add_argument("--file", help="File containing the secret to store")
    parser_store.add_argument("--kms-key-id", default="alias/aws/secretsmanager", help="The ARN, key ID, or alias of the KMS key that AWS Secrets Manager uses to encrypt the secret value in the secret.")
    parser_store.add_argument("--force", default=False, action="store_true", help="Force overwrite if the secret already exists")

    parser_view.add_argument("key", help="Key or path to the secret")
    parser_view.add_argument("--show", default=False, action="store_true", help="Show the secret value in the output")

    parser_generate.add_argument("-e", "--exc_chars", default="^,'|\"`#<>;", help="Characters to exclude from the generated secret")
    parser_generate.add_argument("-l", "--length", type=int, default=32, help="Length of the generated secret")

    parser_genstore.add_argument("key", help="Key or path to the secret")
    parser_genstore.add_argument("--force", default=False, action="store_true", help="Force overwrite if the secret already exists")
    parser_genstore.add_argument("-e", "--exc_chars", default="^,'|\"`#<>;", help="Characters to exclude from the generated secret")
    parser_genstore.add_argument("-l", "--length", type=int, default=32, help="Length of the generated secret")

    args = parser.parse_args()

    if _global_config_check(args):
        args.func(args, Secret(args))
    else:
        parser.print_help()


def _global_config_check(args: Namespace) -> bool:
    """
    Check global configuration based on selected cloud provider.

    Args:
        args (Namespace): Parsed command-line arguments.

    Returns:
        bool: True if configuration is valid, False otherwise.

    """
    if vars(args).get("func") is None:
        return False

    if "secret" in args and not args.secret and not args.file:
        args.secret = getpass.getpass("Enter secret: ")

    if args.cloud == "aws" and vars(args).get("kms_key_id"):
        os.environ["KMS_KEY_ID"] = args.kms_key_id

    if args.cloud == "aws" and args.region:
        os.environ["AWS_REGION"] = args.region

    if args.cloud == "azure" and not args.kv_name:
        logger.error("Error: --kv-name is required for Azure Key Vault.")
        return False

    if args.cloud == "gcp" and not args.project_id:
        logger.error("Error: --project-id is required for GCP Secret Manager.")
        return False

    if args.cloud == "gcp" and args.project_id:
        os.environ["GOOGLE_CLOUD_PROJECT"] = args.project_id

    if args.cloud == "vault" and not args.vault_token:
        logger.error("Error: --vault-token is required for Hashicorp Vault.")
        return False

    if args.cloud == "vault" and args.vault_token:
        os.environ["VAULT_TOKEN"] = args.vault_token

    if args.cloud == "vault" and args.vault_namespace:
        os.environ["VAULT_NAMESPACE"] = args.vault_namespace

    return True

def _handle_file(file: str) -> str:
    """
    Handle secret input, either from direct input or file.

    Args:
        file (str): Secret input, either direct or file path.

    Returns:
        str: The actual secret value.

    """
    if Path(file).is_file():
        with Path.open(file, "rb") as f:
            return base64.b64encode(gzip.compress(f.read())).decode()

    return ""

def store(args: Namespace, secret: Secret):
    """
    Store a secret into the vault.

    Args:
        args (Namespace): Parsed command-line arguments.
        secret (Secret): Secret management instance.

    """
    if args.force and args.secret:
        logger.info(f"Secret forcibly stored using key: {secret.store_force(_create_path(args), args.secret, args.tags)}")
    elif args.force and args.file:
        logger.info(f"Secret forcibly stored using key: {secret.store_force(_create_path(args), _handle_file(args.file), args.tags)}")
    elif args.secret:
        response = secret.store(_create_path(args), args.secret, args.tags)
    elif args.file:
        response = secret.store(_create_path(args), _handle_file(args.file), args.tags)
        if response:
            logger.info(f"Secret stored using key: {response}")
        else:
            logger.info("Secret already exists. Use --force to overwrite.")

def view(args: Namespace, secret: Secret):
    """
    View a secret from the vault.

    Args:
        args (Namespace): Parsed command-line arguments.
        secret (Secret): Secret management instance.

    """
    for item in secret.view(_create_path(args)).__dict__.items():
        if not args.show and item[0] == "secret":
            logger.info(f"{item[0].capitalize()}: {'*' * 8}")
        else:
            logger.info(f"{item[0].capitalize()}: {item[1]}")

def generate(args: Namespace, secret: Secret):
    """
    Generate a secret.

    Args:
        args (Namespace): Parsed command-line arguments.
        secret (Secret): Secret management instance.

    """
    logger.info(f"Generated secret: {secret.generate(length=args.length, exc_chars=args.exc_chars)}")

def genstore(args: Namespace, secret: Secret):
    """
    Generate a secret and store it into the vault.

    Args:
        args (Namespace): Parsed command-line arguments.
        secret (Secret): Secret management instance.

    """
    generated_secret = secret.generate(length=args.length, exc_chars=args.exc_chars)
    if args.force:
        logger.info(f"Secret generated and forcibly stored using key: {secret.store_force(_create_path(args), generated_secret, tags=args.tags)}")
    else:
        logger.info(f"Generated and stored secret with key: {secret.store(_create_path(args), generated_secret, tags=args.tags)}")

def _create_path(args: Namespace) -> str:
    """
    Create the full path for the secret by combining prefix and key.

    Args:
        args (Namespace): Parsed command-line arguments.

    Returns:
        str: Full path for the secret.

    """
    if args.prefix:
        return f"{args.prefix}{args.separator}{args.key}"

    return args.key

if __name__ == "__main__":
    main()
