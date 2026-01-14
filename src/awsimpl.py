import json
import os
from typing import Self

import boto3

from vaultabs import VaultAbs, VaultData


class AwsUtils:

    @staticmethod
    def process_tags(tags: str) -> list:
        """Process string of tags and convert into a list that contain name value pair."""
        if not tags:
            return []

        if type(tags) is str:
            expand_tags = os.path.expandvars(tags)
            return [{"Key": k, "Value": v} for k, v in json.loads(expand_tags).items()]

        return next([{"Key": k, "Value": os.path.expandvars(v)} for k, v in json.loads(tag).items()] for tag in tags)

class AwsSecretsManager(VaultAbs):
    """AWS Secrets Manager implementation of the VaultAbs abstract class."""

    def __init__(self, provider: str = "aws"):
        self.provider = provider
        self.client = None

    def __enter__(self) -> Self:
        self.client = boto3.client("secretsmanager", region_name=os.environ.get("AWS_REGION", "us-east-1"))
        return self

    def __exit__(self, exc_type, exc_valut, traceback):
        self.client.close()

    def store(self, path: str, secret: str, tags: str) -> str:
        """Store a secret in AWS Secrets Manager."""
        self.client.create_secret(Name=path,
                                    SecretString=secret,
                                    Description=f"{path} secret stored by obfu",
                                    KmsKeyId=os.environ.get("KMS_KEY_ID", "alias/aws/secretsmanager"),
                                    Tags=AwsUtils.process_tags(tags))

        return path

    def store_force(self, path: str, secret: str, tags: str) -> str:
        """Forcibly store a secret in AWS Secrets Manager."""
        try:
            self.client.create_secret(Name=path,
                                      SecretString=secret,
                                      Description=f"{path} secret stored by obfu",
                                      KmsKeyId=os.environ.get("KMS_KEY_ID", "alias/aws/secretsmanager"),
                                      Tags=AwsUtils.process_tags(tags))
        except self.client.exceptions.ResourceExistsException:
            if tags:
                self.client.tag_resource(SecretId=path, Tags=AwsUtils.process_tags(tags))

            self.client.update_secret(SecretId=path, SecretString=secret)

        return path

    def view(self, path: str) -> VaultData:
        """Retrieve a secret from AWS Secrets Manager."""
        secret_value = self.client.get_secret_value(SecretId=path)
        describe_response = self.client.describe_secret(SecretId=path)

        return VaultData(
            path=path,
            secret=secret_value["SecretString"],
            tags=[tag["Key"] + "=" + tag["Value"] for tag in describe_response.get("Tags", [])],
            resource_id=describe_response.get("ARN"),
            version=describe_response.get("VersionIdsToStages"),
            updated_at=describe_response.get("LastChangedDate"),
            created_at=describe_response.get("CreatedDate"),
            kms_id=describe_response.get("KmsKeyId")
        )

    def generate(self, length: int = 32, exc_chars: str = "") -> str:
        """Generate a random password using AWS Secrets Manager."""
        response = self.client.get_random_password(PasswordLength=length, ExcludeCharacters=exc_chars)
        if response:
            return response["RandomPassword"]

    def genstore(self, path: str, length: int = 32, exc_chars: str = "", tags: str = "") -> str:
        """Generate and store a secret in AWS Secrets Manager."""
        return self.store(path, self.generate(length=length, exc_chars=exc_chars), tags)




class AwsParameterStore(VaultAbs):
    """AWS Parameter Store implementation of the VaultAbs abstract class."""

    def __init__(self, provider: str = "awsps"):
        self.provider = provider
        self.client = None

    def __enter__(self) -> Self:
        self.client = boto3.client("ssm", region_name=os.environ.get("AWS_REGION", "us-east-1"))
        return self

    def __exit__(self, exc_type, exc_valut, traceback):
        self.client.close()

    def store(self, path: str, secret: str, tags: str) -> str:
        """Store a secret in AWS Parameter Store."""
        if self.client.put_parameter(Name=path,
                                    Description=f"{path} secret stored by obfu",
                                    Value=secret,
                                    Type="SecureString",
                                    KeyId=os.environ.get("KMS_KEY_ID", "alias/aws/ssm"),
                                    Tags=AwsUtils.process_tags(tags)):
            return path

    def store_force(self, path: str, secret: str, tags: str) -> str:
        """Forcibly store a secret in AWS Parameter Store."""
        if self.client.put_parameter(Name=path,
                                    Description=f"{path} secret stored by obfu",
                                    Value=secret,
                                    Type="SecureString",
                                    KeyId=os.environ.get("KMS_KEY_ID", "alias/aws/ssm"),
                                    Overwrite=True) and \
            self.client.add_tags_to_resource(
                ResourceType="Parameter",
                ResourceId=path,
                Tags=AwsUtils.process_tags(tags)
            ):
            return path

    def view(self, path: str) -> VaultData:
        """Retrieve a secret from AWS Parameter Store."""
        response = self.client.get_parameter(Name=path, WithDecryption=True)
        tags_response = self.client.list_tags_for_resource(
            ResourceType="Parameter",
            ResourceId=path)

        return VaultData(
            path=path,
            secret=response["Parameter"]["Value"],
            tags=[f"{tag['Key']}={tag['Value']}" for tag in tags_response.get("TagList", [])],
            resource_id=response["Parameter"]["ARN"],
            version=response["Parameter"]["Version"],
            updated_at=response["Parameter"]["LastModifiedDate"],
            kms_id=response["Parameter"].get("KeyId")
        )

    def genstore(self, path: str, length: int = 32, exc_chars: str = "", tags: str = "") -> str:
        """Generate and store a secret in AWS Parameter Store."""
        return self.store(path, self.generate(length=length, exc_chars=exc_chars), tags)
