import json
import os

import pytest

from azureimpl import AzureKeyVaultSecret


class TestAzureKeyVaultSecret:

    os.environ["KEY_VAULT_NAME"] = "obfu"

    @pytest.mark.parametrize(
        ("key", "value", "tags", "force"),
        [
            ("test-secret", "super_secret_value", "", False),
            ("test-secret", "super_secret_value", json.dumps({"owner": "tester"}), True)
        ]
    )
    def test_store(self, key, value, tags, force):

        with AzureKeyVaultSecret("azure") as vault:
            if force:
                vault.store_force(key, value, tags)

            vault.store(key, value, tags)

    @pytest.mark.parametrize(
        ("key", "value", "tags"),
        [
            ("test-view-secret", "shhhh", json.dumps({"owner": "tester", "env": "dev"})),
        ]
    )
    def test_view(self, key, value, tags):

        with AzureKeyVaultSecret("azure") as vault:
            vault.store_force(key, value, tags)
            assert vault.view(key).value == value

    @pytest.mark.parametrize(
        ("key", "tags"),
        [
            ("test-genstore-secret", json.dumps({"owner": "tester", "env": "dev"}))
        ]
    )
    def test_genstore(self, key, tags):

        with AzureKeyVaultSecret("azure") as vault:
            vault.genstore(key, tags=tags)
            assert vault.view(key)
