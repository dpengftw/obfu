import getpass
import json
import os

import boto3
import pytest

from awsimpl import AwsParameterStore, AwsSecretsManager, AwsUtils


class TestAwsUtils:

    @pytest.mark.parametrize(
        ("tags_input", "expected_output"),
        [
            ('{"owner": "$USER"}', [
                {"Key": "owner", "Value": f"{getpass.getuser()}"}
            ]),
            ('{"env": "production", "team": "devops"}', [
                {"Key": "env", "Value": "production"},
                {"Key": "team", "Value": "devops"}
            ]),
            ("{}", []),
            (None, [])
        ]
    )
    def test_process_tags(self, tags_input, expected_output):
        processed_tags = AwsUtils.process_tags(tags_input)
        assert processed_tags == expected_output

class TestAWS:

    def test_init(self):
        with AwsSecretsManager("aws") as vault:
            assert vault.provider == "aws"

    @pytest.mark.parametrize(
        ("key", "value", "tags"),
        [
            ("test_secret", "secret_value", json.dumps({"owner": "tester"})),
            ("test_secret_again", "secret_value", "")
        ]
    )
    def test_store(self, key, value, tags):

        os.environ["AWS_PROFILE"] = "localstack"

        with AwsSecretsManager("aws") as vault:
            vault.store(key, value, tags)
            assert value in vault.view(key).values()

            vault.store_force(key, value, tags)
            assert value in vault.view(key).values()

        # Delete the secret to clean up
        sm_client = boto3.client("secretsmanager")
        sm_client.delete_secret(
            SecretId=key,
            ForceDeleteWithoutRecovery=True
        )

    def test_view(self, mocker):
        with AwsSecretsManager("aws") as vault:
            vault.store_force("another_secret", "another_value", "")
            assert "another_value" in vault.view("another_secret").values()

            mocker.patch.object(vault.client, "get_secret_value", return_value=None)
            mocker.patch.object(vault.client, "describe_secret", return_value=None)
            assert vault.view("another_secret") == {}

    def test_generate(self, mocker):
        with AwsSecretsManager("aws") as vault:
            expected_length = 32
            password = vault.generate(exc_chars="!@#$%^&*()")
            assert len(password) == expected_length

            mocker.patch.object(vault.client, "get_random_password", return_value=None)
            assert vault.generate() is None

    def test_genstore(self):
        with AwsSecretsManager("aws") as vault:
            assert vault.genstore("test_genstore", exc_chars="<>?#!") == "test_genstore"

        # Delete the secret to clean up
        sm_client = boto3.client("secretsmanager")
        sm_client.delete_secret(
            SecretId="test_genstore",
            ForceDeleteWithoutRecovery=True
        )

class TestAWSPS:

    def test_init(self):
        with AwsParameterStore("awsps") as vault:
            assert vault.provider == "awsps"

    @pytest.mark.parametrize(
        ("key", "value", "tags"),
        [
            ("test_key", "parameter_value", json.dumps({"owner": "tester"})),
            ("test_key_again", "parameter_value", "")
        ]
    )
    def test_store(self, key, value, tags):
        with AwsParameterStore("awsps") as vault:
            vault.store(key, value, tags)
            assert value in vault.view(key).values()

            vault.store_force(key, value, tags)
            assert value in vault.view(key).values()

        # Delete the secret to clean up
        ssm_client = boto3.client("ssm")
        ssm_client.delete_parameter(Name=key)

    def test_view(self):
        with AwsParameterStore("awsps") as vault:
            vault.store_force("another_key", "another_value", "")
            assert "another_value" in vault.view("another_key").values()

    def test_genstore(self):
        with AwsParameterStore("aws") as vault:
            assert vault.genstore("test_genstore", exc_chars="<>?#!") == "test_genstore"

        # Delete the secret to clean up
        ssm_client = boto3.client("ssm")
        ssm_client.delete_parameter(Name="test_genstore")
