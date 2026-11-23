import shlex
import sys
from pathlib import Path

import invoke


@invoke.task
def readonly_prod(ctx: invoke.Context, port: int = 15432, duration: str = "1h") -> None:
    """Connect to the read-only production Product API database through Hoop."""
    result = ctx.run(
        "parcellab-infra --env prod proxy connect readonly-product-api-prod "
        f"--port {int(port)} --duration {shlex.quote(duration)}",
        pty=True,
        echo=True,
        in_stream=False,
        warn=True,
    )
    if result.failed:
        output = result.stdout.lower()
        if "unauthenticated" in output or "jwt is expired" in output:
            sys.stderr.write(
                "Hoop login is missing or expired. Run "
                "parcellab-infra --env prod proxy login, then retry.\n"
            )
        raise invoke.Exit(code=result.exited)


@invoke.task
def fix_postgres(ctx: invoke.Context, version: int = 15) -> None:
    """Restart Homebrew PostgreSQL after clearing its stale PID file."""
    package = f"postgresql@{int(version)}"
    ctx.run(f"brew services stop {package}", pty=True, echo=True)
    ctx.run(f"rm -f /opt/homebrew/var/{package}/postmaster.pid", pty=True, echo=True)
    ctx.run(f"brew services start {package}", pty=True, echo=True)

@invoke.task
def setup_atlas(ctx):
    ctx.run("atlas deployments setup mongo-atlas-papi --type local --force --port 27017", pty=True, echo=True)

@invoke.task
def atlas_start(ctx: invoke.Context) -> None:
    """Start local Atlas MongoDB, seed tracking data, and ensure search indexes."""
    result = ctx.run(
        "atlas deployments start mongo-atlas-papi --type LOCAL",
        pty=True,
        echo=True,
        hide=True,
        warn=True,
    )
    if result.failed and "deployment is in unexpected state: IDLE" not in result.stdout:
        raise invoke.UnexpectedExit(result)
    ctx.run("uv run python manage.py seed --track", pty=True, echo=True)
    ctx.run("make ensure_search_indexes", pty=True, echo=True)

@invoke.task
def atlas_delete(ctx):
    ctx.run("atlas deployments delete mongo-atlas-papi", pty=True, echo=True)


@invoke.task
def atlas_stop(ctx):
    ctx.run("atlas deployments stop mongo-atlas-papi", pty=True, echo=True)

@invoke.task
def mongo_restart(ctx: invoke.Context) -> None:
    """Restart the local Atlas MongoDB deployment."""
    ctx.run("atlas deployments stop mongo-atlas-papi --type LOCAL", pty=True, echo=True)
    ctx.run(
        "atlas deployments start mongo-atlas-papi --type LOCAL", pty=True, echo=True
    )


@invoke.task
def mongo_clear_log(
    ctx: invoke.Context,
    path: str = "/opt/homebrew/var/log/mongodb/mongo.log",
) -> None:
    """Empty the local MongoDB log in place without touching database data."""
    log_path = Path(path).expanduser()
    with log_path.open("r+") as log:
        size = log_path.stat().st_size
        log.truncate(0)
    print(f"Cleared {log_path} ({size / 1024**3:.2f} GiB).")
