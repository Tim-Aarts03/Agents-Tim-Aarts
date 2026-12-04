"""Build the coach website (running and strength) (static files) and its downloadable Claude package.

Source: `coach_site/`. Result: `output/coach-site/`, ready to preview or host.
Nothing personal is included: visitors' data only exists in their own browser.
"""

from __future__ import annotations

import json
import re
import shutil
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw

SOURCE = Path("coach_site")
OUTPUT = Path("output/coach-site")
SITE_FILES = [
    "index.html", "style.css", "app.js", "engine.js", "strava.js", "state.js",
    "strength.js", "exercises.js", "strength-view.js", "ui.js", "privacy-view.js", "opening.js", "counter.js", "sw.js", "icon.svg", "manifest.webmanifest",
]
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


def build_icon(path: Path, size: int = 512) -> None:
    """PNG version of icon.svg: iPhones do not accept an SVG as home screen icon."""
    scale = size * 4 / 120
    plum, chalk = (110, 47, 91), (243, 239, 232)

    def disc(cx: float, radius: float) -> Image.Image:
        mask = Image.new("L", (size * 4, size * 4), 0)
        box = [(cx - radius) * scale, (60 - radius) * scale, (cx + radius) * scale, (60 + radius) * scale]
        ImageDraw.Draw(mask).ellipse(box, fill=255)
        return mask

    image = Image.new("RGB", (size * 4, size * 4), plum)
    lens = Image.new("L", image.size, 0)
    lens.paste(disc(46, 25), mask=disc(74, 25))
    image.paste(chalk, mask=lens)
    draw = ImageDraw.Draw(image)
    for cx in (46, 74):
        draw.ellipse([(cx - 27) * scale, 33 * scale, (cx + 27) * scale, 87 * scale], outline=chalk, width=round(4 * scale))
    image.resize((size, size), Image.Resampling.LANCZOS).save(path)


def build_package(path: Path, source: Path = SOURCE) -> None:
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for target, origin in SKILL_FILES.items():
            archive.write(source / origin, f"{SKILL}/{target}")


def add_counter(html: str, code: str) -> str:
    """Switch on the GoatCounter visit counter: allow its address and tell visitors about it."""
    if not code:
        return html
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", code):
        raise ValueError(f"Not a GoatCounter site code: {code!r}")
    host = f"https://{code}.goatcounter.com"
    changes = {
        "img-src 'self' data:": f"img-src 'self' data: {host}/count",
        "</head>": f'  <meta name="counter" content="{host}">\n</head>',
        "Je gegevens blijven op dit apparaat.</p>": "Je gegevens blijven op dit apparaat.</p>\n"
        "    <p>We tellen bezoeken met GoatCounter, zonder cookies. "
        "We zien welke schermen worden geopend, niet wie je bent of wat je traint.</p>",
    }
    for old, new in changes.items():
        if html.count(old) != 1:
            raise ValueError(f"index.html changed, cannot add the counter at: {old}")
        html = html.replace(old, new)
    return html


def add_contact(html: str, email: str) -> str:
    """Show the contact address on the privacy page."""
    if not email:
        return html
    if not re.fullmatch(r"[\w.+-]+@[\w-]+(\.[\w-]+)+", email):
        raise ValueError(f"Not an email address: {email!r}")
    return html.replace("</head>", f'  <meta name="contact" content="{email}">\n</head>')


def build(
    source: Path = SOURCE, output: Path = OUTPUT, counter_code: str | None = None, contact: str | None = None
) -> Path:
    output.mkdir(parents=True, exist_ok=True)
    for name in SITE_FILES:
        shutil.copyfile(source / name, output / name)
    config = json.loads((source / "config.json").read_text())
    counter_code = config["goatcounter_code"] if counter_code is None else counter_code
    contact = config["contact_email"] if contact is None else contact
    index = output / "index.html"
    index.write_text(add_contact(add_counter(index.read_text(), counter_code), contact))
    build_icon(output / "icon.png")
    build_package(output / f"{SKILL}.zip", source)
    return output


if __name__ == "__main__":
    print(build())
