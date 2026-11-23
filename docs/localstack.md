# LocalStack for local AWS services

Run commands from the product-api root or a worktree. One shared container on
port 4566 serves all worktrees. Starting/stopping it never changes `.env` or AWS
profiles. `_stool` is local-only and shared between worktrees.

## Prerequisites

- A running Docker engine and Docker Compose v2 (`docker compose version`).
  Docker Desktop includes both. For Colima, start it with `colima start`;
  install Compose with `brew install docker-compose` and follow Homebrew's
  printed Docker CLI plugin instructions. Verify `docker compose version`.
- A LocalStack account and an auth token with access to the services and
  persistence feature you need. See the
  [installation guide](https://docs.localstack.cloud/aws/getting-started/installation/).

Add to your untracked `.env` (do not commit the token):

```dotenv
LOCALSTACK_AUTH_TOKEN=<your LocalStack token>
# Optional: set an exact image tag/digest for reproducible versions.
LOCALSTACK_IMAGE=localstack/localstack:latest
```

Start and stop:

```bash
st localstack.start
st localstack.stop
```

Start waits up to 120 seconds for health. Stop retains the container and named
volume; persistence is enabled. Restarting after changing container settings
uses the new settings. Inspect failures with `docker logs product-api-localstack`.
No real AWS credentials are passed into the container.

View logs (Ctrl+C stops following without stopping LocalStack):

```bash
st localstack.logs
st localstack.logs --tail 200
st localstack.logs --no-follow
```

## Select LocalStack manually

Replace existing values in `.env` rather than adding duplicate keys:

```dotenv
AWS_ENDPOINT_URL=http://localhost:4566
AWS_ACCESS_KEY_ID=test
AWS_SECRET_ACCESS_KEY=test
AWS_DEFAULT_REGION=eu-central-1
SQS_BASE_URL=http://localhost:4566/queue/eu-central-1/000000000000/
```

Remove any `AWS_SESSION_TOKEN`, conflicting `AWS_ENDPOINT_URL_<SERVICE>`
overrides, and `AWS_IGNORE_CONFIGURED_ENDPOINT_URLS=true` from your environment.
Remove `AWS_PROFILE` in local mode to avoid depending on a real profile.
Exported shell variables and `.env.dev` can override `.env`; check those too.
Restart both Django and Celery after changing modes: clients are cached.

The SDK endpoint handles standard boto3 clients (SQS, S3, DynamoDB, etc.).
`SQS_BASE_URL` also needs the local value because product-api constructs queue
URLs separately. Keep its trailing slash. This requires the environment-aware
`SQS_BASE_URL` setting introduced on `feat/localstack-development`; worktrees
without that setting change still use the hardcoded AWS queue base.

This does not redirect Shopify, parcelLab HTTP APIs, or clients with explicitly
configured endpoints. It does not enable backend submission for test returns;
the existing development submission guards still apply. Local Django media
storage also remains local rather than switching to S3.

## Create resources and inspect messages

An emulator starts without your AWS resources. Create the development tracking
queue once (the command can be repeated with the same attributes):

```bash
docker exec product-api-localstack awslocal sqs create-queue \
  --region eu-central-1 \
  --queue-name staging-new-tracking-sequential.fifo \
  --attributes FifoQueue=true
```

The application already supplies explicit message deduplication IDs. No
backend consumer runs automatically, so messages remain available to inspect.

Open the [LocalStack web app](https://app.localstack.cloud), select the local
instance, then Resources → SQS → your queue → Messages. See the
[SQS resource browser documentation](https://docs.localstack.cloud/aws/services/sqs/).

Other local resources can use the same container, for example:

```bash
docker exec product-api-localstack awslocal s3api create-bucket \
  --bucket product-api-local \
  --region eu-central-1 \
  --create-bucket-configuration LocationConstraint=eu-central-1
docker exec product-api-localstack awslocal dynamodb list-tables \
  --region eu-central-1
```

Create each application's tables, buckets, and queues with its expected schema
and names. This setup does not copy resources or data from actual AWS.
Use `docker exec ... awslocal` for CLI operations: AWS CLI on your host does not
automatically read the project's `.env`.

Other host applications can use `http://localhost:4566` and dummy credentials.
For applications running in Docker, configure networking and the advertised
`LOCALSTACK_HOST` together; `localhost` inside another container is not this
emulator. This basic setup does not mount the Docker socket and therefore does
not provision Lambda execution containers.

## Switch back to actual AWS

1. Remove `AWS_ENDPOINT_URL` and `SQS_BASE_URL` from `.env` and any shell or
   `.env.dev` overrides. Remove service-specific local endpoints too.
2. Remove the dummy credentials and restore your usual AWS credentials, or set
   `AWS_PROFILE` to your normal profile. Restore a session token only if your
   credential mechanism requires it. For SSO, log in with
   `aws sso login --profile <profile>`.
3. Restart Django and Celery. You can leave LocalStack running or stop it with
   `st localstack.stop`; stopping alone does not switch AWS destinations.

The application defaults remain unchanged when overrides are absent. Keep
`APP_ENV=development`; selecting actual AWS does not require production mode.
The shared `.env` affects all worktrees that use it.
