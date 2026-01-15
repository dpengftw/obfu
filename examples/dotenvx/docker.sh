#!/bin/bash

# Define project name to prefix the secret ID
project=obfu
keys="my_secret api_key"

# Retrieve the secret values from AWS Secrets Manager using LocalStack profile
for key in $keys; do
    export $key=$(aws secretsmanager get-secret-value --secret-id $project/$key --query SecretString --output text)
    
    env_str="$env_str -e $key=${!key}"
done

# Run the Docker container with the environment variables
docker run $env_str --rm -v $(pwd):/home/bun/app oven/bun run index.js