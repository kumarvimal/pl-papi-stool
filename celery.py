from pathlib import Path

import invoke


@invoke.task
def start(ctx: invoke.Context) -> None:
    """Start a foreground solo worker using the current worktree's code."""
    ctx.run(
        "uv run --no-sync python -m celery -A api worker "
        "--pool=solo --concurrency=1 "
        "-Q celery,high-priority,app-tasks,export,agents -l INFO",
        env={"PYTHONPATH": str(Path.cwd()), "CELERY_TASK_ALWAYS_EAGER": "false"},
        pty=True,
        echo=True,
    )
