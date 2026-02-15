"""Deployment operations — restart gunicorn, collect static, etc."""

import asyncio
from utils import config


async def _run(cmd: str) -> tuple[int, str]:
    proc = await asyncio.create_subprocess_shell(
        cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
    )
    stdout, _ = await proc.communicate()
    return proc.returncode, stdout.decode(errors="replace").strip()


async def collect_static() -> tuple[bool, str]:
    venv_python = f"{config.SITE_FOLDER}/venv/bin/python"
    code, out = await _run(
        f"{venv_python} {config.SITE_FOLDER}/manage.py collectstatic --noinput"
    )
    return code == 0, out


async def restart_gunicorn() -> tuple[bool, str]:
    service = config.GUNICORN_SERVICE
    code, out = await _run(f"sudo systemctl restart {service}")
    if code != 0:
        return False, f"Ошибка перезапуска {service}: {out}"
    # Verify it's running
    code2, out2 = await _run(f"systemctl is-active {service}")
    if "active" in out2:
        return True, f"Сервис {service} перезапущен и активен."
    return False, f"Сервис {service} не активен после перезапуска: {out2}"


async def full_deploy() -> tuple[bool, str]:
    """Collect static + restart gunicorn."""
    results = []

    ok, msg = await collect_static()
    results.append(f"Статика: {'✅' if ok else '❌'} {msg}")

    ok2, msg2 = await restart_gunicorn()
    results.append(f"Gunicorn: {'✅' if ok2 else '❌'} {msg2}")

    return ok and ok2, "\n".join(results)
