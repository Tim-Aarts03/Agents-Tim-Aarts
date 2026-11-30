"""Build the T.A Vitality website from the template in `site/`.

Phone and KvK number are public on the site but must never enter git, so the
template only holds placeholders; real values come from `knowledge/private_*`
and the built page lands in `output/site/` (ignored by git).

Usage: .venv/bin/python -m tools.site_build
"""

import argparse
import html
import json
import re
import shutil
import sys
from datetime import date, datetime
from pathlib import Path
from urllib.parse import quote
from zoneinfo import ZoneInfo

from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "site" / "index.template.html"
CONFIG = ROOT / "site" / "config.json"
VARIANTS = ROOT / "site" / "color_variants.json"
CONTACT_FILE = ROOT / "knowledge" / "private_contact.md"
BOOKKEEPING_FILE = ROOT / "knowledge" / "private_bookkeeping.json"
OUT_FILE = ROOT / "output" / "site" / "index.html"
# Session photos show real people, so they stay out of the public repo (site/photos is git-ignored).
PHOTO_DIR = ROOT / "site" / "photos"
OUT_PHOTO_DIR = OUT_FILE.parent / "photos"

PLACEHOLDER = re.compile(r"\{\{[A-Z_0-9]+\}\}")
PHOTO_SLOT = re.compile(r"\{\{PHOTO_([A-Z0-9_]+)\}\}")
MAIL_SUBJECT = "Kennismaking T.A Vitality"
HEX_COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")


class Colors(BaseModel):
    primary: str
    accent: str
    background: str
    text: str
    # Hover shade and light tint of the primary; derived when empty (colour variants).
    primary_dark: str = ""
    tint: str = ""


class Photo(BaseModel):
    src: str = ""
    alt: str = ""
    # Which part of the photo stays visible when it is cropped to the slot, e.g. "50% 20%".
    position: str = Field(default="", pattern=r"^(\d{1,3}% \d{1,3}%)?$")


class SiteConfig(BaseModel):
    form_url: str = ""
    booking_url: str = ""
    colors: Colors
    photos: dict[str, Photo] = {}
    # Concept builds show where photos will go; switch off before the site goes live.
    photo_placeholders: bool = False
    # The photographer's credit: the crops cut off the watermark, so the credit moves to the footer.
    photo_credit: str = ""
    # Teaser clock in the hero (Tim, 2026-11-30): counts down from this date to the same date N years later.
    countdown_start: date | None = None
    countdown_years: int = 10
    # Search engines (Tim, 2026-11-30). site_url stays empty until there is a domain; URL-based tags are skipped then.
    seo_title: str = "Beweegsessies voor medewerkers in Haarlem | T.A Vitality"
    seo_description: str = (
        "Eén vaste beweegsessie per week voor uw medewerkers, op uw eigen locatie in de regio Haarlem. "
        "Voor elk niveau. Plan een kennismaking met T.A Vitality."
    )
    site_url: str = ""


class Contact(BaseModel):
    phone: str
    kvk: str
    email: str


def read_phone(contact_md: str) -> str:
    match = re.search(r"Telefoon:\s*(.+)", contact_md)
    if not match or not match.group(1).strip():
        raise ValueError("No phone number found in private_contact.md")
    return match.group(1).strip()


def read_email(contact_md: str) -> str:
    match = re.search(r"E-mail:\s*(\S+@\S+)", contact_md)
    if not match:
        raise ValueError("No e-mail address found in private_contact.md")
    return match.group(1).strip()


def mail_link(email: str) -> str:
    """mailto: with a fixed subject, so Tim recognises site enquiries in his inbox."""
    return f"mailto:{email}?subject=" + quote(MAIL_SUBJECT)


def read_kvk(bookkeeping: dict) -> str:
    kvk = str(bookkeeping.get("invoice", {}).get("kvk", "")).strip()
    if not kvk:
        raise ValueError("No KvK number found in private_bookkeeping.json")
    return kvk


def phone_link(phone: str) -> str:
    """Digits only (plus a leading +), so tel: links work on every phone."""
    phone = phone.strip()
    prefix = "+" if phone.startswith("+") else ""
    return prefix + re.sub(r"\D", "", phone)


def cta_buttons(config: SiteConfig, phone: str) -> str:
    """Buttons for the contact options Tim has set up; falls back to calling."""
    buttons: list[str] = []
    if config.form_url:
        buttons.append(
            f'<a class="btn primary" href="{html.escape(config.form_url)}" '
            'target="_blank" rel="noopener">Contactformulier invullen</a>'
        )
    if config.booking_url:
        css = "secondary" if buttons else "primary"
        buttons.append(
            f'<a class="btn {css}" href="{html.escape(config.booking_url)}" '
            'target="_blank" rel="noopener">Kennismaking inplannen</a>'
        )
    if not buttons:
        buttons.append(
            f'<a class="btn primary" href="tel:{phone_link(phone)}">Bel voor een kennismaking</a>'
        )
    return "\n          ".join(buttons)


def photo_html(slot: str, config: SiteConfig) -> str:
    """An <img> for a filled slot, a visible frame in concept builds, otherwise nothing."""
    photo = config.photos.get(slot.lower(), Photo())
    if photo.src:
        if not photo.alt.strip():
            raise ValueError(f"Photo '{slot.lower()}' needs alt text")
        style = f' style="object-position: {photo.position}"' if photo.position else ""
        return (
            f'<figure class="photo"><img src="photos/{html.escape(photo.src)}" '
            f'alt="{html.escape(photo.alt)}" loading="lazy" decoding="async"{style}></figure>'
        )
    if config.photo_placeholders:
        return f'<figure class="photo photo--empty" aria-hidden="true" data-slot="{slot.lower()}"></figure>'
    return ""


def _rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _hex(rgb: tuple[float, float, float]) -> str:
    return "#" + "".join(f"{round(v):02X}" for v in rgb)


def darken(hex_color: str, factor: float = 0.87) -> str:
    return _hex(tuple(v * factor for v in _rgb(hex_color)))


def mix(hex_a: str, hex_b: str, weight_a: float) -> str:
    return _hex(tuple(a * weight_a + b * (1 - weight_a) for a, b in zip(_rgb(hex_a), _rgb(hex_b))))


def contrast(hex_a: str, hex_b: str) -> float:
    """WCAG 2 contrast ratio."""
    def lum(hex_color: str) -> float:
        c = [v / 255 for v in _rgb(hex_color)]
        c = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    hi, lo = sorted((lum(hex_a), lum(hex_b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


SEO_TITLE_MAX = 60
SEO_DESCRIPTION_MAX = 160


def seo_jsonld(config: SiteConfig, contact: Contact) -> str:
    """Business facts Google can read; only facts that are also visible on the page."""
    data: dict = {
        "@context": "https://schema.org",
        "@type": "ProfessionalService",
        "name": "T.A Vitality",
        "description": config.seo_description,
        "slogan": "werk in beweging.",
        "telephone": contact.phone,
        "email": contact.email,
        "founder": {"@type": "Person", "name": "Tim Aarts"},
        "areaServed": {"@type": "City", "name": "Haarlem"},
        "knowsLanguage": "nl",
    }
    if config.site_url:
        data["url"] = config.site_url.rstrip("/") + "/"
    # "</" inside a script block would end it early.
    return json.dumps(data, ensure_ascii=False).replace("</", "<\\/")


def seo_url_tags(config: SiteConfig) -> str:
    if not config.site_url:
        return ""
    url = html.escape(config.site_url.rstrip("/") + "/")
    return f'<link rel="canonical" href="{url}">\n  <meta property="og:url" content="{url}">'


def robots_txt(site_url: str) -> str:
    return f"User-agent: *\nAllow: /\n\nSitemap: {site_url.rstrip('/')}/sitemap.xml\n"


def sitemap_xml(site_url: str, lastmod: date) -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"  <url><loc>{html.escape(site_url.rstrip('/'))}/</loc><lastmod>{lastmod.isoformat()}</lastmod></url>\n"
        "</urlset>\n"
    )


def countdown_target(start: date, years: int) -> str:
    """Midnight in Amsterdam, `years` after `start`, as ISO 8601 with the correct CET/CEST offset."""
    try:
        end = start.replace(year=start.year + years)
    except ValueError:  # 29 February in a non-leap target year
        end = start.replace(year=start.year + years, day=28)
    midnight = datetime(end.year, end.month, end.day, tzinfo=ZoneInfo("Europe/Amsterdam"))
    return midnight.isoformat()


def countdown_html(config: SiteConfig) -> str:
    if config.countdown_start is None:
        return ""
    target = countdown_target(config.countdown_start, config.countdown_years)
    return (
        f'<p class="countdown" data-end="{target}" aria-hidden="true">'
        '<span class="cd-days">----</span><span class="cd-unit">d</span> '
        '<span class="cd-time">--:--:--</span></p>'
    )


def render(template: str, config: SiteConfig, contact: Contact) -> str:
    for name, value in config.colors.model_dump().items():
        if value and not HEX_COLOR.match(value):
            raise ValueError(f"Colour '{name}' must look like #1a2b3c, got {value!r}")
    if len(config.seo_title) > SEO_TITLE_MAX:
        raise ValueError(f"seo_title is {len(config.seo_title)} characters; Google shows about {SEO_TITLE_MAX}")
    if len(config.seo_description) > SEO_DESCRIPTION_MAX:
        raise ValueError(f"seo_description is {len(config.seo_description)} characters; max {SEO_DESCRIPTION_MAX}")
    colors = config.colors
    values = {
        "SEO_TITLE": html.escape(config.seo_title),
        "SEO_DESCRIPTION": html.escape(config.seo_description),
        "SEO_URL_TAGS": seo_url_tags(config),
        "SEO_JSONLD": seo_jsonld(config, contact),
        "COLOR_PRIMARY": colors.primary,
        "COLOR_PRIMARY_HEX": colors.primary.lstrip("#"),
        "COLOR_PRIMARY_DARK": colors.primary_dark or darken(colors.primary),
        "COLOR_TINT": colors.tint or mix(colors.primary, colors.background, 0.2),
        "COLOR_ACCENT": config.colors.accent,
        "COLOR_BACKGROUND": config.colors.background,
        "COLOR_TEXT": config.colors.text,
        "CTA_BUTTONS": cta_buttons(config, contact.phone),
        "PHONE": html.escape(contact.phone),
        "PHONE_LINK": phone_link(contact.phone),
        "KVK": html.escape(contact.kvk),
        "COUNTDOWN": countdown_html(config),
        "EMAIL": html.escape(contact.email),
        "MAIL_LINK": html.escape(mail_link(contact.email)),
        "CREDIT_LINE": f" · Foto's: {html.escape(config.photo_credit)}" if config.photo_credit else "",
    }
    page = PHOTO_SLOT.sub(lambda m: photo_html(m.group(1), config), template)
    for key, value in values.items():
        page = page.replace("{{" + key + "}}", value)
    leftover = PLACEHOLDER.findall(page)
    if leftover:
        raise ValueError(f"Unfilled placeholders in template: {sorted(set(leftover))}")
    return page


def apply_variant(config: SiteConfig, variant: dict) -> SiteConfig:
    """Concept page in another primary colour; everything else stays the real site."""
    primary = variant["primary"]
    if contrast(primary, config.colors.background) < 4.5:
        raise ValueError(f"{primary} is too light for button text on {config.colors.background}")
    colors = config.colors.model_copy(update={"primary": primary, "primary_dark": "", "tint": ""})
    return config.model_copy(update={"colors": colors})


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--variant", help="build a colour concept from site/color_variants.json")
    args = parser.parse_args()
    config = SiteConfig.model_validate(json.loads(CONFIG.read_text(encoding="utf-8")))
    out_file = OUT_FILE
    if args.variant:
        variants = json.loads(VARIANTS.read_text(encoding="utf-8"))
        config = apply_variant(config, variants[args.variant])
        out_file = OUT_FILE.with_name(f"kleur_{args.variant}.html")
    contact_md = CONTACT_FILE.read_text(encoding="utf-8")
    contact = Contact(
        phone=read_phone(contact_md),
        email=read_email(contact_md),
        kvk=read_kvk(json.loads(BOOKKEEPING_FILE.read_text(encoding="utf-8"))),
    )
    page = render(TEMPLATE.read_text(encoding="utf-8"), config, contact)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(page, encoding="utf-8")
    for photo in config.photos.values():
        if photo.src:
            OUT_PHOTO_DIR.mkdir(parents=True, exist_ok=True)
            shutil.copy2(PHOTO_DIR / photo.src, OUT_PHOTO_DIR / photo.src)
    if config.site_url and not args.variant:
        (out_file.parent / "robots.txt").write_text(robots_txt(config.site_url), encoding="utf-8")
        (out_file.parent / "sitemap.xml").write_text(sitemap_xml(config.site_url, date.today()), encoding="utf-8")
    print(out_file)
    return 0


if __name__ == "__main__":
    sys.exit(main())
