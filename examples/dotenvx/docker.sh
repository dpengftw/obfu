project=obfu

export my_secret=$(aws secretsmanager --profile localstack get-secret-value --secret-id $project/my_secret --query SecretString --output text)
docker run -e my_secret="$my_secret" --rm -v $(pwd):/home/bun/app oven/bun run index.js
