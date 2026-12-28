"""Renders HTML pages to PNG files with headless Chrome."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import NamedTuple

from .worlds import PROJECT_ROOT

CHROME_PATH = "/usr/bin/google-chrome"
PROFILE_FOLDER = PROJECT_ROOT / "tmp" / "chrome-profiles"
RENDER_TIMEOUT_SECONDS = 50
PARALLEL_RENDERS = 4


class Page(NamedTuple):
    """`background` is a CSS color. None gives a PNG with an alpha channel."""

    output_path: Path
    width: int
    height: int
    body: str
    background: str | None = "#15181c"
    style: str = ""


def render_pages(pages: Sequence[Page]) -> list[Path]:
    with ThreadPoolExecutor(PARALLEL_RENDERS) as pool:
        return list(pool.map(render_page, pages))


def render_page(page: Page) -> Path:
    PROFILE_FOLDER.mkdir(parents=True, exist_ok=True)
    page.output_path.parent.mkdir(parents=True, exist_ok=True)
    background = page.background or "transparent"
    document = (
        '<!DOCTYPE html><html><head><meta charset="utf-8"><style>'
        f"html,body{{margin:0;padding:0;background:{background}}}{page.style}"
        f"</style></head><body>{page.body}</body></html>"
    )
    # A profile of its own keeps parallel calls, and the user's browser, out of each other's way.
    with tempfile.TemporaryDirectory(dir=PROFILE_FOLDER, ignore_cleanup_errors=True) as folder:
        document_path = Path(folder) / "page.html"
        document_path.write_text(document, encoding="utf-8")
        screenshot_path = Path(folder) / "page.png"
        arguments = [
            CHROME_PATH, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
            "--force-device-scale-factor=1", f"--window-size={page.width},{page.height}",
            f"--user-data-dir={Path(folder) / 'profile'}", f"--screenshot={screenshot_path}",
        ]
        if page.background is None:
            arguments.append("--default-background-color=00000000")
        finished = subprocess.run([*arguments, document_path.as_uri()], capture_output=True,
                                  timeout=RENDER_TIMEOUT_SECONDS, check=False)
        if not screenshot_path.exists():
            raise RuntimeError(f"Chrome wrote no {page.output_path.name}: {finished.stderr.decode()[-400:]}")
        # In one step, so that two people who render the same page never see half a file.
        shutil.move(screenshot_path, page.output_path)
    return page.output_path
