import json
import os

import pytest

from gcpimpl import GcpSecretManager


class TestGcpSecretManager:

    os.environ["CLOUDSDK_CORE_PROJECT"] = "doorbell-1615446042826"

    @pytest.mark.parametrize(
        ("key", "value", "tags", "force"),
        [
            ("testsecret", "super_secret_value", json.dumps({"owner": "tester", "env": "dev"}), False),
            ("testsecret", "super_secret_value", json.dumps({"owner": "tester", "env": "prod"}), True)
        ],
    )
    def test_store(self, key, value, tags, force):

        with GcpSecretManager("gcp") as vault:
            if force:
                vault.store_force(key, value, tags)
            else:
                vault.store(key, value, tags)

    def test_view(self):

        with GcpSecretManager("gcp") as vault:
            vault.store_force("another_secret", "another_value", "")
            # assert "projects" in vault.view("another_secret").name
            print (vault.view("another_secret"))
