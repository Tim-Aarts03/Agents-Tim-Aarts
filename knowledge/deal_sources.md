# Deal sources

## Marktplaats (via `tools/marktplaats_search.py` only)
- Never fetch marktplaats.nl with WebFetch or other tools: the tool keeps us within the terms
  (personal use, max 20 listings, no seller data) and robots.txt (no `/search?q=`).
- Max one search run per day, on Tim's request.

### Search terms — `camera_youtube` (budget €200, APS-C, mic input, interchangeable lens)
Models that usually have a 3.5 mm mic input, an APS-C sensor and interchangeable lenses, and
that may be found used around €200 (unchecked assumption; Tim's ratings and real prices decide):
- `canon 600d`, `canon 650d`, `canon 700d`, `canon 750d`, `canon eos m`
- `nikon d3200`, `nikon d5200`, `nikon d5300`
Add or drop terms after each run based on what Tim rates high.

### Search terms — `microphone_fuji` (budget €50, on-camera or separate recorder, no lavaliers)
Category: `/l/muziek-en-instrumenten/microfoons` (set in the wishlist).
- `rode videomicro`, `rode videomic`, `deity v-mic`, `comica`, `fujifilm mic`, `sennheiser mke`, `zoom h1n`, `boya mm1`

## Used-camera shops (WebSearch / WebFetch allowed)
Shops ship to Haarlem and usually give a warranty; set `seller_type: "shop"`.
Not yet checked whether these pages load for the agent; note in the run output what worked.
- MPB (used camera dealer): https://www.mpb.com/nl-nl/
- Kamera Express occasions: https://www.kamera-express.nl/
- Cameranu tweedehands: https://www.cameranu.nl/
