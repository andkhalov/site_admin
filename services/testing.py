"""Post-change testing for the managed project."""

import asyncio
import httpx
from utils import config


async def _run(cmd: str) -> tuple[int, str]:
    proc = await asyncio.create_subprocess_shell(
        cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
        cwd=config.SITE_FOLDER,
    )
    stdout, _ = await proc.communicate()
    return proc.returncode, stdout.decode(errors="replace").strip()


async def django_check() -> tuple[bool, str]:
    """Run Django system check."""
    venv_python = f"{config.SITE_FOLDER}/venv/bin/python"
    code, out = await _run(f"{venv_python} manage.py check")
    return code == 0, out


async def django_test() -> tuple[bool, str]:
    """Run Django tests if they exist."""
    venv_python = f"{config.SITE_FOLDER}/venv/bin/python"
    code, out = await _run(f"{venv_python} manage.py test --verbosity=1")
    return code == 0, out


async def check_site_url() -> tuple[bool, str]:
    """Check if the site URL is accessible."""
    if not config.SITE_URL:
        return True, "(SITE_URL не задан, проверка пропущена)"
    try:
        async with httpx.AsyncClient(timeout=10, follow_redirects=True) as client:
            resp = await client.get(config.SITE_URL)
            if resp.status_code == 200:
                return True, f"Сайт доступен: {config.SITE_URL} (HTTP {resp.status_code})"
            return False, f"Сайт вернул HTTP {resp.status_code}"
    except Exception as e:
        return False, f"Сайт недоступен: {e}"


async def run_all_checks() -> tuple[bool, str]:
    """Run all available checks and return combined result."""
    results = []
    all_ok = True

    ok, msg = await django_check()
    results.append(f"Django check: {'✅' if ok else '❌'} {msg}")
    if not ok:
        all_ok = False

    ok, msg = await check_site_url()
    results.append(f"Сайт: {'✅' if ok else '❌'} {msg}")
    if not ok:
        all_ok = False

    return all_ok, "\n".join(results)
