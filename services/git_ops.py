"""Git operations on the managed project."""

import asyncio
from utils import config


async def _run(cmd: str, cwd: str | None = None) -> tuple[int, str]:
    proc = await asyncio.create_subprocess_shell(
        cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
        cwd=cwd or config.PROJ_FOLDER,
    )
    stdout, _ = await proc.communicate()
    return proc.returncode, stdout.decode(errors="replace").strip()


async def status() -> str:
    _, out = await _run("git status --short")
    return out or "(нет изменений)"


async def log(n: int = 10) -> list[dict]:
    _, out = await _run(f'git log --oneline -n {n} --format="%H|%s"')
    commits = []
    for line in out.splitlines():
        if "|" in line:
            h, msg = line.split("|", 1)
            commits.append({"hash": h.strip(), "message": msg.strip()})
    return commits


async def diff_stat() -> str:
    _, out = await _run("git diff --stat")
    return out or "(нет изменений)"


async def commit_checkpoint(description: str) -> tuple[bool, str]:
    """Commit current state as a checkpoint before changes."""
    await _run("git add -A")
    code, out = await _run(f'git commit -m "checkpoint: before {description}" --allow-empty')
    return code == 0, out


async def commit_result(commit_type: str, description: str) -> tuple[bool, str]:
    """Commit after successful changes."""
    await _run("git add -A")
    code, out = await _run(f'git commit -m "{commit_type}: {description}"')
    return code == 0, out


async def rollback_to(commit_hash: str) -> tuple[bool, str]:
    code, out = await _run(f"git reset --hard {commit_hash}")
    return code == 0, out


async def get_current_hash() -> str:
    _, out = await _run("git rev-parse HEAD")
    return out.strip()


async def push() -> tuple[bool, str]:
    code, out = await _run("git push")
    return code == 0, out
