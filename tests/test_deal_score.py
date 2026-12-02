from datetime import date

import pytest

from tools.deal_score import (
    MAX_LEARNED_BONUS,
    MIN_RATINGS,
    Condition,
    Listing,
    Search,
    Wishlist,
    add_to_log,
    distance_km,
    feature_bonuses,
    load_places,
    load_wishlist,
    price_band,
    price_points,
    rank_listings,
    rate,
    read_log,
    score_listing,
)

PLACES = {"haarlem": (52.3812, 4.6368), "heemstede": (52.3510, 4.6110), "amsterdam": (52.3728, 4.8936)}
SEARCH = Search(description="test", budget_eur=80, points={"mic_input": 12, "defect": -15, "lens_included": 6})
WISHLIST = Wishlist(home="Haarlem", max_km_from_home=9.0, searches={"cam": SEARCH})


def listing(**kw) -> Listing:
    base = {"id": "x", "title": "Cam", "url": "https://example.invalid/x", "price_eur": 80, "place": "Haarlem",
            "condition": Condition.GOOD}
    return Listing.model_validate({**base, **kw})


def test_price_points_budget_edges():
    assert price_points(0, 80) == 30
    assert price_points(80, 80) == 20
    assert price_points(100, 80) == pytest.approx(5)
    assert price_points(400, 80) == -20
    assert price_points(None, 80) == 8


def test_price_band():
    assert price_band(40, 80) == "well_below_budget"
    assert price_band(80, 80) == "within_budget"
    assert price_band(95, 80) == "slightly_over_budget"
    assert price_band(120, 80) == "over_budget"
    assert price_band(180, 80) == "far_over_budget"
    assert price_band(None, 80) == "unknown"


def test_cheaper_scores_higher_all_else_equal():
    cheap = score_listing(listing(price_eur=60), SEARCH, WISHLIST, PLACES)
    dear = score_listing(listing(price_eur=110), SEARCH, WISHLIST, PLACES)
    assert cheap.score > dear.score


def test_distance_known_unknown_and_case_insensitive():
    assert distance_km("Haarlem", "Haarlem", PLACES) == 0
    assert 3 < distance_km("heemstede", "Haarlem", PLACES) < 5
    assert distance_km("Nergenshuizen", "Haarlem", PLACES) is None
    assert distance_km(None, "Haarlem", PLACES) is None


def test_outside_radius_is_excluded():
    ranked, excluded = rank_listings([listing(place="Amsterdam")], SEARCH, WISHLIST, PLACES)
    assert ranked == []
    assert "buiten zoekgebied" in excluded[0].excluded_reason


def test_unknown_place_is_kept_with_zero_distance_points():
    s = score_listing(listing(place="Nergenshuizen"), SEARCH, WISHLIST, PLACES)
    assert s.excluded_reason is None
    assert s.breakdown["distance"] == 0


def test_features_add_points_and_unknown_feature_raises():
    plain = score_listing(listing(), SEARCH, WISHLIST, PLACES)
    mic = score_listing(listing(features=["mic_input"]), SEARCH, WISHLIST, PLACES)
    assert mic.score - plain.score == pytest.approx(12)
    with pytest.raises(ValueError):
        score_listing(listing(features=["teleporter"]), SEARCH, WISHLIST, PLACES)


def test_learned_bonus_is_capped():
    learned = {"brand:canon": 100.0}
    s = score_listing(listing(brand="Canon"), SEARCH, WISHLIST, PLACES, learned)
    assert s.breakdown["learned"] == MAX_LEARNED_BONUS


def test_log_rate_and_learn(tmp_path):
    log = tmp_path / "deals.csv"
    listings = [listing(id=f"t{i}", url=f"https://example.invalid/{i}", brand="Canon") for i in range(MIN_RATINGS)]
    ranked, _ = rank_listings(listings, SEARCH, WISHLIST, PLACES)
    assert add_to_log(ranked, "cam", SEARCH, "training", date(2026, 12, 1), log) == MIN_RATINGS
    assert add_to_log(ranked, "cam", SEARCH, "training", date(2026, 12, 1), log) == 0  # no duplicates
    for i in range(MIN_RATINGS - 1):
        rate("cam", f"t{i}", 5, "mooi", log)
    assert "brand:canon" not in feature_bonuses(read_log(log), "cam")  # not enough ratings yet
    rate("cam", f"t{MIN_RATINGS - 1}", 5, "mooi", log)
    assert feature_bonuses(read_log(log), "cam")["brand:canon"] == pytest.approx(5.0)
    assert feature_bonuses(read_log(log), "other_search") == {}
    with pytest.raises(KeyError):
        rate("cam", "missing", 3, "", log)


def test_real_knowledge_files_load_and_home_is_known():
    wishlist = load_wishlist()
    places = load_places()
    assert wishlist.home.lower() in places
    assert wishlist.searches["camera_youtube"].budget_eur == 200
    # Tim: Haarlem + 5 km, plus Amsterdam.
    assert distance_km("Zandvoort", wishlist.home, places) <= wishlist.max_km_from_home
    assert distance_km("Amsterdam", wishlist.home, places) <= wishlist.max_km_from_home  # Tim: Amsterdam is fine
    assert distance_km("Leiden", wishlist.home, places) > wishlist.max_km_from_home


def test_coordinates_win_over_place_name():
    s = score_listing(listing(place="Nergenshuizen", lat=52.3812, lon=4.6368), SEARCH, WISHLIST, PLACES)
    assert s.distance_km == 0
    assert s.breakdown["distance"] == 10


def test_shop_delivery_is_never_excluded_and_gets_fixed_points():
    ranked, excluded = rank_listings([listing(place="Amsterdam", seller_type="shop")], SEARCH, WISHLIST, PLACES)
    assert excluded == []
    assert ranked[0].breakdown["distance"] == 5


def test_excluded_product_type_is_dropped():
    search = SEARCH.model_copy(update={"excluded_product_types": ["Wired_Lavalier"]})
    ranked, excluded = rank_listings([listing(product_type="wired_lavalier")], search, WISHLIST, PLACES)
    assert ranked == [] and "niet wil" in excluded[0].excluded_reason
