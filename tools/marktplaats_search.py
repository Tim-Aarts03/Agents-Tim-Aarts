"""Small, personal Marktplaats search for the deal scout (approved by Tim 2026-12-03).

Reads public search-result pages (`/l/<category>/q/<term>/`), which robots.txt
allows (`/search?q=` and the search APIs are disallowed, so we never use them).
Marktplaats terms 7.1–7.3: personal use only, at most 100 listings, no seller
personal data, no substantial part of the database. Hence: few pages per run,
a pause between requests, at most MAX_LISTINGS kept, and seller information is
dropped while parsing so it never reaches disk.

The site ignores a postcode in the URL (distance filtering is client-side), so
results are nationwide and we filter on distance ourselves from the listing's
coordinates.
"""

from __future__ import annotations

import argparse
import json
import re
import time
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path
from typing import Callable

from tools.deal_score import haversine_km, load_places, load_wishlist

BASE_URL = "https://www.marktplaats.nl"
CAMERA_CATEGORY_PATH = "/l/audio-tv-en-foto/fotocamera-s-digitaal"
USER_AGENT = "Mozilla/5.0 (personal deal search)"
MAX_PAGES_PER_TERM = 3
MAX_LISTINGS = 20  # well below the 100 the terms allow for personal use
REQUEST_PAUSE_SECONDS = 2.0
PRICED_TYPES = {"FIXED", "MIN_BID", "FAST_BID"}

CONDITION_MAP = {
    "nieuw": "new",
    "zo goed als nieuw": "as_new",
    "gebruikt": "used",
    "niet werkend": "damaged",
}

# Sellers sometimes put a phone number or e-mail in the description (terms 7.2: never collect them).
_CONTACT = re.compile(
    r"[\w.+-]+@[\w-]+\.[\w.-]+"  # e-mail
    r"|(?:\+|00)\s?\d{2}[\s-]?(?:\(0\))?[\s-]?\d(?:[\s-]?\d){7,9}"  # +31 6 12345678
    r"|\b0\d(?:[\s-]?\d){8}\b"  # 06-12345678, 023 1234567
)
REDACTED = "[contact verwijderd]"


def redact_contacts(text: str) -> str:
    return _CONTACT.sub(REDACTED, text)


_NEXT_DATA = re.compile(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.S)


def search_url(term: str, page: int, category_path: str = CAMERA_CATEGORY_PATH) -> str:
    q = urllib.parse.quote_plus(term.lower())
    suffix = "" if page == 1 else f"p/{page}/"
    return f"{BASE_URL}{category_path}/q/{q}/{suffix}"


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=20) as resp:  # noqa: S310 (fixed https host)
        return resp.read().decode("utf-8", errors="replace")


def _attr(item: dict, key: str) -> str | None:
    for a in item.get("attributes") or []:
        if a.get("key") == key:
            return a.get("value")
    return None


def parse_listings(html: str) -> tuple[list[dict], int | None]:
    """Returns (listings without seller data, total result count)."""
    m = _NEXT_DATA.search(html)
    if not m:
        return [], None
    data = json.loads(m.group(1))
    sr = data.get("props", {}).get("pageProps", {}).get("searchRequestAndResponse", {})
    out = []
    for item in sr.get("listings") or []:
        price = item.get("priceInfo") or {}
        loc = item.get("location") or {}
        condition_raw = (_attr(item, "condition") or "").strip().lower()
        out.append({
            "id": item.get("itemId"),
            "title": item.get("title", ""),
            "url": BASE_URL + item.get("vipUrl", ""),
            "price_eur": price["priceCents"] / 100 if price.get("priceType") in PRICED_TYPES and price.get("priceCents") else None,
            "price_type": price.get("priceType"),
            "place": loc.get("cityName"),
            "lat": loc.get("latitude"),
            "lon": loc.get("longitude"),
            "condition": CONDITION_MAP.get(condition_raw, "unknown"),
            "delivery": _attr(item, "delivery"),
            "description": redact_contacts(item.get("categorySpecificDescription") or item.get("description") or ""),
            "reserved": bool(item.get("reserved")),
            "date": item.get("date"),
        })
    return out, sr.get("totalResultCount")


def filter_listings(
    listings: list[dict], home: tuple[float, float], max_km: float, max_price: float,
) -> list[dict]:
    """Keeps unreserved listings within reach and price; adds `distance_km`. Dedupes by id."""
    seen: set[str] = set()
    kept = []
    for lst in listings:
        if lst["id"] in seen or lst["reserved"] or lst["lat"] is None or lst["lon"] is None:
            continue
        seen.add(lst["id"])
        dist = haversine_km(home, (lst["lat"], lst["lon"]))
        if dist > max_km:
            continue
        if lst["price_eur"] is not None and lst["price_eur"] > max_price:
            continue
        kept.append({**lst, "distance_km": round(dist, 1)})
    return kept


def run_search(
    terms: list[str], home: tuple[float, float], max_km: float, max_price: float,
    pages: int = 2, fetcher: Callable[[str], str] = fetch, pause: float = REQUEST_PAUSE_SECONDS,
    category_path: str = CAMERA_CATEGORY_PATH,
) -> tuple[list[dict], int]:
    """Returns (kept listings, number of pages requested)."""
    pages = min(pages, MAX_PAGES_PER_TERM)
    collected: list[dict] = []
    requests = 0
    for term in terms:
        for page in range(1, pages + 1):
            if requests:
                time.sleep(pause)
            listings, total = parse_listings(fetcher(search_url(term, page, category_path)))
            requests += 1
            collected += listings
            if not listings or total is None or page * len(listings) >= total:
                break
    kept = filter_listings(collected, home, max_km, max_price)
    kept.sort(key=lambda x: x["distance_km"])
    return kept[:MAX_LISTINGS], requests


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="tools.marktplaats_search")
    parser.add_argument("search_id")
    parser.add_argument("terms", nargs="+", help="search terms, e.g. 'canon 600d'")
    parser.add_argument("--pages", type=int, default=2)
    parser.add_argument("--price-factor", type=float, default=1.25, help="max price = budget × factor")
    args = parser.parse_args(argv)

    wishlist = load_wishlist()
    search = wishlist.searches[args.search_id]
    home = load_places()[wishlist.home.lower()]
    kept, requests = run_search(
        args.terms, home, wishlist.max_km_from_home, search.budget_eur * args.price_factor, args.pages,
        category_path=search.marketplace_category or CAMERA_CATEGORY_PATH,
    )
    out = Path(f"output/marketplace/raw_{args.search_id}_{date.today().isoformat()}.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(kept, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{requests} pagina's gelezen, {len(kept)} advertenties binnen bereik → {out}")


if __name__ == "__main__":
    main()
