import os

from hashicorpimpl import HashicorpVault


class TestHashiCorp:
    vault_token = "dev-only-token"  # noqa: S105

    def test_init(self):

        os.environ["VAULT_ADDR"] = "http://127.0.0.1:8200"
        os.environ["VAULT_TOKEN"] = self.vault_token
        assert HashicorpVault("vault") is not None


    def test_store(self, mocker):

        os.environ["VAULT_TOKEN"] = self.vault_token
        with HashicorpVault("vault") as vault:
            assert vault.store("my_secret", "super_secret_value") == "my_secret"
            assert vault.view("my_secret") == "super_secret_value"

            vault.client = mocker.MagicMock()
            mocker.patch.object(vault.client.secrets.kv.v2, "create_or_update_secret", return_value=None)
            result = vault.store("test_path", "test_secret")

            assert result is None

    def test_generate(self):

        os.environ["VAULT_TOKEN"] = self.vault_token
        desired_length = 24
        with HashicorpVault("vault") as vault:
            generated_password = vault.generate(desired_length)
            assert len(generated_password) == desired_length

    def test_genstore(self):

        os.environ["VAULT_TOKEN"] = self.vault_token
        with HashicorpVault("vault") as vault:
            path = "generated_secret_test"
            assert vault.genstore(path=path) == path
