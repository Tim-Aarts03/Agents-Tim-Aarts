# Claude package for the coach site (concept, archived 2026-12-05)

Tim put this aside: for now the site focuses on the running and strength coach, he did not see the added value yet.
The package made Claude the visitor's running coach (a Claude skill, `hardloopcoach.zip`).

## How it was built
`tools/coach_site_build.py` zipped these files from `coach_site/` (`package/` is now in this folder):

```python
SKILL = "hardloopcoach"  # must equal the skill name in SKILL.md, or Claude rejects the upload
SKILL_FILES = {
    "SKILL.md": "package/SKILL.md",
    "references/principles.md": "package/principles.md",
    "scripts/coach.mjs": "package/coach.mjs",
    "scripts/engine.js": "engine.js",
    "scripts/state.js": "state.js",
    "scripts/strength.js": "strength.js",
    "scripts/exercises.js": "exercises.js",
    "scripts/strava.js": "strava.js",
    "scripts/package.json": "package.json",
}
```

```python
def build_package(path: Path, source: Path = SOURCE) -> None:
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for target, origin in SKILL_FILES.items():
            archive.write(source / origin, f"{SKILL}/{target}")
```

## Its test (from `tests/test_coach_site.py`)

```python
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
```
