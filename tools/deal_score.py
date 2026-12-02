"""Second-hand deals (Marktplaats): scoring, the deal log and learning from Tim's ratings.

The deal-scout agent extracts structured facts from a listing Tim pasted
(price, place, condition, features). This module does all arithmetic: price
versus budget, straight-line distance from Haarlem, the score and the learned
bonus from Tim's 1–5 ratings.

Tim has not read up on cameras yet (2026-12-01), so the fixed weights encode only
what he said (good image and audio, lenses, budget €80, Haarlem + 5 km) and
his ratings are meant to take over quickly.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from collections import defaultdict
from datetime import date
from enum import Enum
from pathlib import Path

from pydantic import BaseModel, Field

DEFAULT_LOG_PATH = Path("logs/deals.csv")
WISHLIST_PATH = Path("knowledge/deal_wishlist.json")
PLACES_PATH = Path("knowledge/deal_places.json")
FEATURE_SEPARATOR = ";"
DEFAULT_TOP_N = 5

MIN_RATINGS = 3
NEUTRAL_RATING = 3.0
POINTS_PER_RATING_STEP = 2.5
# Learned taste must be able to outweigh the fixed weights, but not on one feature alone.
MAX_LEARNED_BONUS = 15.0

UNKNOWN_PRICE_POINTS = 8.0
UNKNOWN_PLACE_POINTS = 0.0
# A shop ships to Tim: no trip needed, but no chance to see the item first either.
SHOP_DELIVERY_POINTS = 5.0


class Condition(str, Enum):
    NEW = "new"
    AS_NEW = "as_new"
    GOOD = "good"
    USED = "used"
    DAMAGED = "damaged"
    UNKNOWN = "unknown"


CONDITION_POINTS: dict[Condition, float] = {
    Condition.NEW: 10,
    Condition.AS_NEW: 10,
    Condition.GOOD: 7,
    Condition.USED: 4,
    Condition.DAMAGED: 0,
    Condition.UNKNOWN: 3,
}


class Listing(BaseModel):
    id: str
    title: str
    url: str
    price_eur: float | None = Field(default=None, ge=0)  # None = "bieden" / not stated
    place: str | None = None
    lat: float | None = None  # coordinates from the listing win over the place table
    lon: float | None = None
    seller_type: str = "private"  # private | shop (a shop that delivers; distance does not matter)
    condition: Condition = Condition.UNKNOWN
    product_type: str = "unknown"  # e.g. dslr, mirrorless, camcorder, compact
    brand: str = "unknown"
    features: list[str] = Field(default_factory=list)  # keys from the search's `points`
    verified: bool = True  # False when only a snippet/summary was seen, not the listing itself


class Search(BaseModel):
    description: str
    budget_eur: float = Field(gt=0)
    points: dict[str, float]
    excluded_product_types: list[str] = Field(default_factory=list)  # Tim's hard "no", e.g. clip-on mics
    marketplace_category: str | None = None  # Marktplaats category path, e.g. /l/muziek-en-instrumenten/microfoons


class Wishlist(BaseModel):
    home: str
    max_km_from_home: float = Field(gt=0)
    searches: dict[str, Search]


class ScoredListing(BaseModel):
    listing: Listing
    score: float
    breakdown: dict[str, float]
    distance_km: float | None
    excluded_reason: str | None = None


def load_wishlist(path: Path = WISHLIST_PATH) -> Wishlist:
    return Wishlist.model_validate(json.loads(path.read_text(encoding="utf-8")))


def load_places(path: Path = PLACES_PATH) -> dict[str, tuple[float, float]]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    return {name.lower(): (coords[0], coords[1]) for name, coords in raw.items() if not name.startswith("_")}


def haversine_km(a: tuple[float, float], b: tuple[float, float]) -> float:
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(h))


def distance_km(place: str | None, home: str, places: dict[str, tuple[float, float]]) -> float | None:
    if not place or place.lower() not in places:
        return None
    return round(haversine_km(places[home.lower()], places[place.lower()]), 1)


def price_points(price: float | None, budget: float) -> float:
    if price is None:
        return UNKNOWN_PRICE_POINTS
    ratio = price / budget
    if ratio <= 1:
        return 30 - 10 * ratio  # free = 30, exactly on budget = 20
    return max(-20.0, 20 - 60 * (ratio - 1))  # 25% over = 5, 50% over = -10


def price_band(price: float | None, budget: float) -> str:
    if price is None:
        return "unknown"
    ratio = price / budget
    if ratio <= 0.6:
        return "well_below_budget"
    if ratio <= 1:
        return "within_budget"
    if ratio <= 1.25:
        return "slightly_over_budget"
    if ratio <= 1.5:
        return "over_budget"
    return "far_over_budget"


def listing_features(listing: Listing, search: Search) -> list[str]:
    feats = [
        f"product_type:{listing.product_type.lower()}",
        f"brand:{listing.brand.lower()}",
        f"condition:{listing.condition.value}",
        f"price_band:{price_band(listing.price_eur, search.budget_eur)}",
    ]
    feats += [f"feature:{f}" for f in sorted(set(listing.features))]
    return feats


def score_listing(
    listing: Listing,
    search: Search,
    wishlist: Wishlist,
    places: dict[str, tuple[float, float]],
    learned: dict[str, float] | None = None,
) -> ScoredListing:
    unknown = [f for f in listing.features if f not in search.points]
    if unknown:
        raise ValueError(f"{listing.id}: unknown features {unknown}; allowed: {sorted(search.points)}")
    if listing.lat is not None and listing.lon is not None:
        dist = round(haversine_km(places[wishlist.home.lower()], (listing.lat, listing.lon)), 1)
    else:
        dist = distance_km(listing.place, wishlist.home, places)
    is_shop = listing.seller_type == "shop"
    breakdown: dict[str, float] = {
        "price": price_points(listing.price_eur, search.budget_eur),
        "condition": CONDITION_POINTS[listing.condition],
    }
    if is_shop:
        breakdown["distance"] = SHOP_DELIVERY_POINTS
    elif dist is None:
        breakdown["distance"] = UNKNOWN_PLACE_POINTS
    else:
        breakdown["distance"] = 10 - 5 * dist / wishlist.max_km_from_home
    breakdown["features"] = sum(search.points[f] for f in set(listing.features))
    if learned:
        bonus = sum(learned.get(f, 0.0) for f in listing_features(listing, search))
        breakdown["learned"] = max(-MAX_LEARNED_BONUS, min(MAX_LEARNED_BONUS, bonus))
    breakdown = {k: round(v, 1) for k, v in breakdown.items()}
    excluded = None
    if listing.product_type.lower() in {x.lower() for x in search.excluded_product_types}:
        excluded = f"soort product dat Tim niet wil ({listing.product_type})"
    elif not is_shop and dist is not None and dist > wishlist.max_km_from_home:
        excluded = f"buiten zoekgebied ({dist} km > {wishlist.max_km_from_home} km)"
    return ScoredListing(
        listing=listing,
        score=round(sum(breakdown.values()), 1),
        breakdown=breakdown,
        distance_km=dist,
        excluded_reason=excluded,
    )


def rank_listings(
    listings: list[Listing],
    search: Search,
    wishlist: Wishlist,
    places: dict[str, tuple[float, float]],
    learned: dict[str, float] | None = None,
) -> tuple[list[ScoredListing], list[ScoredListing]]:
    """Returns (ranked, excluded). Ties keep input order (stable sort)."""
    scored = [score_listing(lst, search, wishlist, places, learned) for lst in listings]
    ranked = sorted((s for s in scored if s.excluded_reason is None), key=lambda s: -s.score)
    return ranked, [s for s in scored if s.excluded_reason is not None]


# --- Log and learning -------------------------------------------------------

LOG_FIELDS = [
    "date", "search_id", "listing_id", "title", "url", "price_eur", "place",
    "score", "features", "status", "rating", "rating_reason",
]


class LoggedDeal(BaseModel):
    date: str
    search_id: str
    listing_id: str
    title: str
    url: str
    price_eur: str = ""
    place: str = ""
    score: str = ""
    features: str = ""
    status: str = "proposed"  # training | proposed | bought | skipped
    rating: int | None = Field(default=None, ge=1, le=5)
    rating_reason: str = ""

    def feature_list(self) -> list[str]:
        return [f for f in self.features.split(FEATURE_SEPARATOR) if f]


def read_log(path: Path = DEFAULT_LOG_PATH) -> list[LoggedDeal]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as fh:
        return [
            LoggedDeal.model_validate({**row, "rating": int(row["rating"]) if row.get("rating") else None})
            for row in csv.DictReader(fh)
        ]


def write_log(rows: list[LoggedDeal], path: Path = DEFAULT_LOG_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=LOG_FIELDS)
        writer.writeheader()
        for row in rows:
            data = row.model_dump()
            data["rating"] = "" if row.rating is None else row.rating
            writer.writerow(data)


def add_to_log(
    scored: list[ScoredListing], search_id: str, search: Search, status: str, today: date,
    path: Path = DEFAULT_LOG_PATH,
) -> int:
    """Adds listings not yet logged for this search; returns how many were added."""
    rows = read_log(path)
    known = {(r.search_id, r.listing_id) for r in rows} | {(r.search_id, r.url) for r in rows}
    added = 0
    for s in scored:
        lst = s.listing
        if (search_id, lst.id) in known or (search_id, lst.url) in known:
            continue
        rows.append(LoggedDeal(
            date=today.isoformat(), search_id=search_id, listing_id=lst.id, title=lst.title, url=lst.url,
            price_eur="" if lst.price_eur is None else f"{lst.price_eur:.2f}", place=lst.place or "",
            score=f"{s.score:.1f}", features=FEATURE_SEPARATOR.join(listing_features(lst, search)), status=status,
        ))
        added += 1
    write_log(rows, path)
    return added


def rate(search_id: str, listing_id: str, rating: int, reason: str, path: Path = DEFAULT_LOG_PATH) -> None:
    rows = read_log(path)
    for row in rows:
        if row.search_id == search_id and row.listing_id == listing_id:
            row.rating = rating
            row.rating_reason = reason
            write_log(rows, path)
            return
    raise KeyError(f"{search_id}/{listing_id} not in log")


def feature_stats(rows: list[LoggedDeal], search_id: str) -> dict[str, list[int]]:
    stats: dict[str, list[int]] = defaultdict(list)
    for row in rows:
        if row.search_id == search_id and row.rating is not None:
            for feat in row.feature_list():
                stats[feat].append(row.rating)
    return dict(stats)


def feature_bonuses(rows: list[LoggedDeal], search_id: str) -> dict[str, float]:
    return {
        feat: (sum(r) / len(r) - NEUTRAL_RATING) * POINTS_PER_RATING_STEP
        for feat, r in feature_stats(rows, search_id).items()
        if len(r) >= MIN_RATINGS
    }


def summary(rows: list[LoggedDeal], search_id: str) -> list[str]:
    stats = feature_stats(rows, search_id)
    lines = []
    for feat, r in sorted(stats.items(), key=lambda kv: -abs(sum(kv[1]) / len(kv[1]) - NEUTRAL_RATING)):
        avg = sum(r) / len(r)
        status = "actief" if len(r) >= MIN_RATINGS else f"nog {MIN_RATINGS - len(r)} beoordeling(en) nodig"
        lines.append(f"{feat}: gemiddeld {avg:.1f} uit {len(r)} ({status})")
    return lines


# --- CLI --------------------------------------------------------------------

def _format_ranking(ranked: list[ScoredListing], excluded: list[ScoredListing], top_n: int) -> str:
    out = []
    for i, s in enumerate(ranked[:top_n], 1):
        price = "bieden" if s.listing.price_eur is None else f"€{s.listing.price_eur:.0f}"
        dist = "onbekend" if s.distance_km is None else f"{s.distance_km} km"
        parts = ", ".join(f"{k} {v:+g}" for k, v in s.breakdown.items())
        flag = "" if s.listing.verified else " [niet geverifieerd]"
        out.append(f"{i}. {s.listing.title} — {price}, {s.listing.place or '?'} ({dist}) — score {s.score} ({parts}){flag}")
    for s in excluded:
        out.append(f"Afgevallen: {s.listing.title} — {s.excluded_reason}")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="tools.deal_score")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_score = sub.add_parser("score", help="rank listings from a JSON file")
    p_score.add_argument("listings_json", type=Path)
    p_score.add_argument("search_id")
    p_score.add_argument("--top", type=int, default=DEFAULT_TOP_N)
    p_score.add_argument("--log", choices=["proposed", "training"], help="also add the ranked listings to the log")

    p_rate = sub.add_parser("rate", help="store Tim's 1–5 rating")
    p_rate.add_argument("search_id")
    p_rate.add_argument("listing_id")
    p_rate.add_argument("rating", type=int, choices=range(1, 6))
    p_rate.add_argument("reason", nargs="*")

    p_learned = sub.add_parser("learned", help="what has been learned so far")
    p_learned.add_argument("search_id")

    p_dist = sub.add_parser("distance", help="distance from home to a place")
    p_dist.add_argument("place")

    args = parser.parse_args(argv)
    wishlist = load_wishlist()
    places = load_places()

    if args.cmd == "score":
        search = wishlist.searches[args.search_id]
        listings = [Listing.model_validate(x) for x in json.loads(args.listings_json.read_text(encoding="utf-8"))]
        learned = feature_bonuses(read_log(), args.search_id)
        ranked, excluded = rank_listings(listings, search, wishlist, places, learned)
        print(_format_ranking(ranked, excluded, args.top))
        if args.log:
            to_log = ranked if args.log == "training" else ranked[: args.top]
            n = add_to_log(to_log, args.search_id, search, args.log, date.today())
            print(f"{n} advertentie(s) toegevoegd aan {DEFAULT_LOG_PATH}")
    elif args.cmd == "rate":
        rate(args.search_id, args.listing_id, args.rating, " ".join(args.reason))
        print(f"Cijfer {args.rating} opgeslagen voor {args.listing_id}")
    elif args.cmd == "learned":
        lines = summary(read_log(), args.search_id)
        print("\n".join(lines) if lines else "Nog geen beoordelingen.")
    elif args.cmd == "distance":
        d = distance_km(args.place, wishlist.home, places)
        print("onbekende plaats (voeg toe aan knowledge/deal_places.json)" if d is None else f"{d} km")


if __name__ == "__main__":
    main()
