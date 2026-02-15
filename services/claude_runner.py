"""Run Claude Code CLI to execute tasks on the managed project."""

import asyncio
import glob
import os
import shutil
import logging

from utils import config

logger = logging.getLogger(__name__)

# Timeout for Claude operations (5 minutes)
CLAUDE_TIMEOUT = 300

# Known install locations for Claude Code CLI
_KNOWN_PATHS = [
    # VS Code extension (native binary)
    "/home/debian/.vscode-server/extensions/anthropic.claude-code-*/resources/native-binary/claude",
    # Standard locations
    "/usr/local/bin/claude",
    "/usr/bin/claude",
]


def _find_claude_cli() -> str | None:
    """Find claude CLI binary."""
    # 1. Check configured path
    configured = config.CLAUDE_CLI_PATH
    if configured and configured != "claude":
        found = shutil.which(configured)
        if found:
            return found
        # Maybe it's an absolute path
        import os
        if os.path.isfile(configured) and os.access(configured, os.X_OK):
            return configured

    # 2. Check PATH
    found = shutil.which("claude")
    if found:
        return found

    # 3. Check known locations (with glob for versioned paths)
    for pattern in _KNOWN_PATHS:
        matches = sorted(glob.glob(pattern), reverse=True)
        if matches:
            return matches[0]  # Latest version

    return None


async def run(prompt: str, cwd: str | None = None) -> tuple[bool, str]:
    """Run a task via Claude Code CLI (--print mode).

    Args:
        prompt: The task description for Claude.
        cwd: Working directory (defaults to PROJ_FOLDER).

    Returns:
        (success, output) tuple.
    """
    cli = _find_claude_cli()
    if not cli:
        return False, "Claude Code CLI не найден. Обратитесь к админу."

    logger.info("Using Claude CLI: %s", cli)
    logger.info("Task: %.100s...", prompt)

    # Use --print with -p for non-interactive output
    # Clean environment: remove CLAUDECODE var to avoid nested session detection
    env = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}
    cmd = [cli, "--print", "--dangerously-skip-permissions", "-p", prompt]
    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=cwd or config.PROJ_FOLDER,
            env=env,
        )
        stdout, stderr = await asyncio.wait_for(
            proc.communicate(), timeout=CLAUDE_TIMEOUT
        )
        output = stdout.decode(errors="replace").strip()
        if proc.returncode != 0 and not output:
            output = stderr.decode(errors="replace").strip()
        return proc.returncode == 0, output
    except asyncio.TimeoutError:
        proc.kill()
        return False, "Claude Code: превышено время ожидания (5 мин)."
    except Exception as e:
        return False, f"Ошибка запуска Claude Code: {e}"
