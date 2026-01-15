
# obfu

Obfuscate your secrets and store them in the vault of your choice (AWS, Azure, GCP, or HashiCorp Vault).
Done correctly, and utilizing [dotenvx](https://dotenvx.com/docs/env-file#interpolation) variable expansion,
there should only be one `.env` file throughout all environments.

Quick-start
-----------

Prerequisites:
- Python 3.12+
- [UV Python package manager](https://docs.astral.sh/uv/)
- A supported cloud SDK or credentials for your provider (AWS, Azure, GCP, or Vault)

Install (recommended: virtual environment)

```bash
# For editable install during development:
uv pip install -e .
```

Run
---

Run the CLI directly from the project using the cli script:

```bash
obfu <command> [options]
```

Examples
--------

Generate a secret locally:

```bash
obfu generate -l 24
```

Generate and store into the default cloud (default: `aws`):

```bash
obfu --cloud aws genstore my/secret/key -l 32
```

Store a text secret:

```bash
obfu --cloud aws --tags='{"owner": "$USER"}' --prefix $(basename $PWD) store key
2026-01-08 13:27:17,359 - INFO - Found credentials in shared credentials file: ~/.aws/credentials
2026-01-08 13:27:17,460 - INFO - Found endpoint for secretsmanager via: config_global.
2026-01-08 13:27:17,480 - INFO - Secret stored using key: obfu/key
```

Store a file based secret:
```bash
obfu --cloud aws --tags='{"owner": "$USER"}' --prefix $(basename $PWD) store key
Enter secret:
2026-01-09 16:06:50,375 - INFO - Found credentials in shared credentials file: ~/.aws/credentials
```

View metadata of a secret:

```bash
obfu --cloud aws --prefix $(basename $PWD) view key 
2026-01-08 13:20:41,122 - INFO - Found credentials in shared credentials file: ~/.aws/credentials
2026-01-08 13:20:41,222 - INFO - Found endpoint for secretsmanager via: config_global.
2026-01-08 13:20:41,253 - INFO - Path: obfu/key
2026-01-08 13:20:41,253 - INFO - Secret: ********
2026-01-08 13:20:41,253 - INFO - Tags: ['owner=dpeng']
2026-01-08 13:20:41,253 - INFO - Arn: arn:aws:secretsmanager:us-east-1:000000000000:secret:obfu/key-IOaodH
2026-01-08 13:20:41,253 - INFO - Version: {'1cc03a83-49fa-49a5-b6cf-b0e41fef22ce': ['AWSCURRENT']}
2026-01-08 13:20:41,253 - INFO - Updated_at: 2026-01-08 13:20:20.716572-08:00
2026-01-08 13:20:41,253 - INFO - Created_at: 2026-01-08 13:20:20.716572-08:00
2026-01-08 13:20:41,253 - INFO - Kms_id: None
```

View the actual secret:
```bash
obfu --cloud aws --prefix $(basename $PWD) view key --show
```

Provider-specific notes
-----------------------

- Azure: supply `--kv-name` or set the `KEY_VAULT_NAME` env var.
- GCP: supply `--project-id` or set `CLOUDSDK_CORE_PROJECT` / `GOOGLE_CLOUD_PROJECT`.
- Vault: supply `--vault-token` or set `VAULT_TOKEN`. Use `--vault-addr` or set `VAULT_ADDR` to change the server address.
- AWS: you can set KMS key via `--kms-key-id` or the `KMS_KEY_ID` env var; tags are supported with `--tags`.

Common flags
------------
- `--prefix` : Prefix to pad onto the key/path
- `--tags` : Tags to associate with the secret (when supported)
- `--force` : For `store`, force overwrite if the secret already exists

Downstream use case
-------------------

Store given secret into AWS Secrets Manager:

```bash
 ~/obfu/examples/dotenvx | on main ?12  obfu store obfu/my_secret
Enter secret: 
2026-01-14 10:49:00,544 - INFO - Found credentials in shared credentials file: ~/.aws/credentials
2026-01-14 10:49:00,698 - INFO - Found endpoint for secretsmanager via: config_global.
```

Retrieve secret via environment variable injection on Docker:

```bash
 ~/obfu/examples/dotenvx | on main !3  ./docker.sh
[dotenvx@1.51.4] injecting env (0) from .env
ASM_SECRET shhh
ASM_API_KEY 123-123-123-123
```

## References

* [Pass Secrets Manager secrets through Amazon ECS environment variables](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/secrets-envvar-secrets-manager.html)
* [Pass Systems Manager parameters through Amazon ECS environment variables](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/secrets-envvar-ssm-paramstore.html)
* [Using the AWS Secrets Manager Agent](https://docs.aws.amazon.com/secretsmanager/latest/userguide/secrets-manager-agent.html)

## License

This project is licensed under the GNU Lesser General Public License v2.1 - see the [LICENSE](LICENSE) file for details.
