import shlex
from pathlib import Path

import invoke


def _compose(ctx: invoke.Context, command: str) -> None:
    config = Path(__file__).resolve().parent / "data/localstack/compose.yaml"
    env_file = Path.cwd() / ".env"
    ctx.run(
        f"docker compose --project-name product-api-localstack "
        f"--env-file {shlex.quote(str(env_file))} "
        f"--file {shlex.quote(str(config))} {command}",
        pty=True,
        echo=True,
    )


@invoke.task
def start(ctx: invoke.Context) -> None:
    """Start shared LocalStack; leave application AWS settings unchanged."""
    _compose(ctx, "up --detach --wait --wait-timeout 120")


@invoke.task
def stop(ctx: invoke.Context) -> None:
    """Stop LocalStack while retaining its container and persistent data."""
    _compose(ctx, "stop")


@invoke.task
def logs(ctx: invoke.Context, tail: int = 100, follow: bool = True) -> None:
    """Show recent LocalStack logs and follow live output."""
    command = f"logs --tail {int(tail)}"
    if follow:
        command += " --follow"
    _compose(ctx, command)
