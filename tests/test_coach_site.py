import json
import re
import shutil
import subprocess
import zipfile
from pathlib import Path

import pytest

from tools.coach_site_build import SITE_FILES, SKILL, SOURCE, build

needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="Node.js not installed")


@needs_node
def test_javascript_rules():
    files = [str(p) for p in sorted((SOURCE / "tests").glob("*.test.js"))]
    result = subprocess.run(["node", "--test", *files], capture_output=True, text=True)
    assert result.returncode == 0, result.stdout[-3000:]


def test_build_is_complete_and_sends_nothing_elsewhere(tmp_path: Path):
    out = build(output=tmp_path / "site", counter_code="")
    for name in [*SITE_FILES, "icon.png", f"{SKILL}.zip"]:
        assert (out / name).stat().st_size > 0
    html = (out / "index.html").read_text()
    assert "default-src 'self'" in html
    assert "goatcounter" not in html
    for name in ("app.js", "engine.js", "state.js", "strava.js", "strength.js", "exercises.js", "strength-view.js", "ui.js"):
        assert not re.search(r"XMLHttpRequest|sendBeacon|WebSocket|fetch\(", (out / name).read_text())


def test_counter_is_allowed_and_explained_only_with_a_valid_code(tmp_path: Path):
    html = (build(output=tmp_path / "site", counter_code="loopcoach") / "index.html").read_text()
    assert "img-src 'self' data: https://loopcoach.goatcounter.com/count;" in html
    assert "We tellen bezoeken met GoatCounter" in html
    with pytest.raises(ValueError):
        build(output=tmp_path / "bad", counter_code='x"><script>')


def test_contact_address_is_optional_and_checked(tmp_path: Path):
    assert 'name="contact"' not in (build(output=tmp_path / "none", contact="") / "index.html").read_text()
    html = (build(output=tmp_path / "site", contact="info@example.nl") / "index.html").read_text()
    assert '<meta name="contact" content="info@example.nl">' in html
    with pytest.raises(ValueError):
        build(output=tmp_path / "bad", contact='a@b.nl"><script>')


@needs_node
def test_claude_package_works_on_its_own(tmp_path: Path):
    out = build(output=tmp_path / "site")
    with zipfile.ZipFile(out / f"{SKILL}.zip") as archive:
        assert all(name.startswith(f"{SKILL}/") for name in archive.namelist())
        archive.extractall(tmp_path)
    skill = tmp_path / SKILL
    text = (skill / "SKILL.md").read_text()
    assert f"name: {SKILL}\n" in text
    assert "Tim" not in text
    data = tmp_path / "data.json"

    def coach(*args: str) -> dict:
        cmd = ["node", str(skill / "scripts/coach.mjs"), args[0], str(data), *args[1:]]
        return json.loads(subprocess.run(cmd, capture_output=True, text=True, check=True).stdout)

    started = coach("start", "--date", "2026-12-04", "--days", "1,3,5", "--goal", "10k",
                    "--per-week", "3", "--km", "6", "--time", "36:00", "--last", "2026-12-02")
    assert started["runs"] == 12
    assert coach("plan", "--date", "2026-12-04")["session"]["km"] <= 6.6
    logged = coach("log", "--date", "2026-12-04", "--km", "5", "--time", "31:00", "--feel", "4", "--pain")
    assert logged["next"]["pain"] is True
    assert coach("pain-gone", "--date", "2026-12-07")["type"] == "easy"
    assert coach("progress", "--date", "2026-12-07")["status"]
