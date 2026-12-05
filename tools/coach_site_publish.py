"""Publish the coach site on GitHub Pages, only after Tim's approval for this version.

Only the built site files go to the public repository `movement-coach`; nothing else from this project.
"""

from __future__ import annotations

import shutil
import subprocess
from datetime import date
from pathlib import Path

from tools.coach_site_build import OUTPUT, SITE_FILES, build

REPO = "Tim-Aarts03/movement-coach"
URL = "https://tim-aarts03.github.io/movement-coach/"
STAGE = Path("output/coach-site-publish")
PUBLISHED = [*SITE_FILES, "icon.png"]


def stage(site: Path = OUTPUT, target: Path = STAGE) -> list[str]:
    """Copy exactly the site files into the publish folder; old files there are removed."""
    target.mkdir(parents=True, exist_ok=True)
    for old in target.iterdir():
        if old.name != ".git":
            shutil.rmtree(old) if old.is_dir() else old.unlink()
    for name in PUBLISHED:
        shutil.copyfile(site / name, target / name)
    # Without this GitHub runs the files through Jekyll, which is not needed.
    (target / ".nojekyll").write_text("")
    return sorted(p.name for p in target.iterdir() if p.name != ".git")


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(STAGE), *args], check=True, capture_output=True, text=True).stdout


def publish() -> str:
    stage(build())
    if not (STAGE / ".git").exists():
        git("init", "-b", "main")
        git("remote", "add", "origin", f"https://github.com/{REPO}.git")
    git("add", "-A")
    if git("status", "--porcelain"):
        git("commit", "-m", f"Publish {date.today().isoformat()}")
        git("push", "-u", "origin", "main")
    return URL


if __name__ == "__main__":
    print(publish())
