import json

from tools.marktplaats_search import MAX_LISTINGS, filter_listings, parse_listings, run_search, search_url

HOME = (52.3812, 4.6368)


def page(listings, total):
    data = {"props": {"pageProps": {"searchRequestAndResponse": {"listings": listings, "totalResultCount": total}}}}
    return f'<html><script id="__NEXT_DATA__" type="application/json">{json.dumps(data)}</script></html>'


def item(i, lat=52.39, lon=4.64, cents=9500, ptype="FIXED", reserved=False, condition="Zo goed als nieuw"):
    return {
        "itemId": f"m{i}", "title": f"Canon {i}", "vipUrl": f"/v/x/m{i}",
        "priceInfo": {"priceCents": cents, "priceType": ptype},
        "location": {"cityName": "Haarlem", "latitude": lat, "longitude": lon},
        "attributes": [{"key": "condition", "value": condition}, {"key": "delivery", "value": "Ophalen"}],
        "categorySpecificDescription": "met lader",
        "sellerInformation": {"sellerName": "Jan", "sellerId": 123},
        "reserved": reserved,
    }


def test_parse_drops_seller_data_and_maps_fields():
    listings, total = parse_listings(page([item(1)], 1))
    assert total == 1
    lst = listings[0]
    assert "seller" not in json.dumps(lst).lower() and "Jan" not in json.dumps(lst)
    assert lst["price_eur"] == 95 and lst["condition"] == "as_new"
    assert lst["url"] == "https://www.marktplaats.nl/v/x/m1"


def test_parse_bid_without_price_is_none_and_no_data_is_empty():
    listings, _ = parse_listings(page([item(1, ptype="SEE_DESCRIPTION")], 1))
    assert listings[0]["price_eur"] is None
    assert parse_listings("<html></html>") == ([], None)


def test_filter_distance_price_reserved_and_duplicates():
    listings, _ = parse_listings(page([
        item(1), item(1), item(2, lat=51.69, lon=4.74), item(3, cents=99900), item(4, reserved=True),
    ], 5))
    kept = filter_listings(listings, HOME, 20, 250)
    assert [k["id"] for k in kept] == ["m1"]
    assert kept[0]["distance_km"] < 2


def test_search_url_uses_category_path_not_disallowed_search():
    assert search_url("Canon 600D", 1) == "https://www.marktplaats.nl/l/audio-tv-en-foto/fotocamera-s-digitaal/q/canon+600d/"
    assert search_url("canon", 2).endswith("/q/canon/p/2/")
    assert "/search?q=" not in search_url("x", 1)


def test_run_search_stops_paging_and_caps_results():
    calls = []

    def fake_fetch(url):
        calls.append(url)
        return page([item(i + 100 * len(calls)) for i in range(30)], 45)

    kept, requests = run_search(["a", "b"], HOME, 20, 250, pages=5, fetcher=fake_fetch, pause=0)
    assert requests == 4  # 2 pages per term covers 45 results; pages capped at 3 anyway
    assert len(kept) == MAX_LISTINGS


def test_contact_details_are_redacted_from_descriptions():
    from tools.marktplaats_search import REDACTED, redact_contacts

    for text in ["bel 06-12345678", "bel 0612345678", "app +31 6 12345678", "tel 023 1234567", "mail jan.d@x.nl"]:
        assert REDACTED in redact_contacts(text), text
    assert redact_contacts("Canon 600D, 18-55 mm, 1502 clicks, €179") == "Canon 600D, 18-55 mm, 1502 clicks, €179"
    raw = item(1)
    raw["categorySpecificDescription"] = "Bel 06 1234 5678 voor info"
    listings, _ = parse_listings(page([raw], 1))
    assert "1234" not in listings[0]["description"]


def test_run_search_uses_given_category():
    urls = []
    run_search(["rode"], HOME, 20, 250, pages=1, fetcher=lambda u: urls.append(u) or page([], 0), pause=0,
               category_path="/l/muziek-en-instrumenten/microfoons")
    assert urls == ["https://www.marktplaats.nl/l/muziek-en-instrumenten/microfoons/q/rode/"]
