from pathlib import Path

from tools.coach_site_build import build
from tools.coach_site_publish import PUBLISHED, stage


def test_only_the_site_files_are_published(tmp_path: Path):
    site = build(output=tmp_path / "site")
    (site / "coach_transfer.json").write_text("{}")  # must never go along
    target = tmp_path / "publish"
    target.mkdir()
    (target / "old.js").write_text("")
    assert stage(site, target) == sorted([*PUBLISHED, ".nojekyll"])
