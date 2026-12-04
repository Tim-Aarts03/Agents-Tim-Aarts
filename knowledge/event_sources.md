# Event sources

Search only public pages. Never log in, never scrape LinkedIn, never register or buy tickets.
Never propose events organised by organisations in `knowledge/job_filters.json`.

**How to use:** open the agenda pages below first (one fetch each), then use WebSearch for extra events
(e.g. "netwerkevent sport Amsterdam december 2026", "sport en maatschappij congres 2027",
"traineeship event 2027"). Only propose events whose own page you opened. When a page stops
working, move it to "Not working" with the date and record it in `LESSONS.md`.

## Agenda pages (to check; status filled in after each run)
| Source | URL | Status |
|---|---|---|
| Kenniscentrum Sport & Bewegen — events | https://www.kenniscentrumsportenbewegen.nl/events/ | works (2026-12-04; only online events in the window; /agenda/ gives 404, use /events/) |
| Sportinnovator — agenda | https://www.sportinnovator.nl/agenda/ | not useful (2026-11-27): page loads without events (filled by script); /evenementen/ gives 404 |
| Vereniging Sport en Gemeenten — agenda | https://www.sportengemeenten.nl/agenda/ | works (2026-12-04; nothing new before 15 Jan; Kennisdag Sportaccommodaties on 20 Jan 2027 enters the window next week) |
| Johan Cruyff Foundation — agenda | https://www.cruyff-foundation.org/en/agenda/ | works (2026-12-04; next event April 2027), but event pages give almost no details (time, access, price) |
| Eventbrite (search: sport networking, Amsterdam) | https://www.eventbrite.nl/d/netherlands--amsterdam/sport-networking/ | works (2026-12-04), but mostly general/tech networking; no sport events |
| Meetup (search: sport, Amsterdam) | https://www.meetup.com/find/?keywords=sport&location=nl--Amsterdam&source=EVENTS | works (2026-11-20), but only sports activities, no professional events |
| NOC*NSF — agenda (added 2026-11-30, Tim approved) | https://www.nocnsf.nl/sportbonden/agenda | works (2026-12-04; kennissessies and themabijeenkomsten: nothing in the window, only for sport federations); open the sub-agendas: /sportbonden/agenda/kennissessies, /sportbonden/agenda/themabijeenkomsten, /sportbonden/agenda/verenigingsoverleggen (the last is mainly for sport federations) |
| VU Amsterdam — events (Movement Sciences) | https://vu.nl/en/events | not useful (2026-11-20): page loads without events (filled by script) |
| Hogeschool van Amsterdam — alumni events | https://www.hva.nl/ | unchecked (search found no HvA events in the window) |
| I amsterdam business calendar | https://www.iamsterdam.com/en/business/calendar | works (2026-12-04): many Amsterdam startup/impact events, no sport; add ?page=2 and ?page=3 for later dates |
| Net Impact Amsterdam (Eventbrite organiser) | https://www.eventbrite.com/o/net-impact-amsterdam-18879016474 | works (2026-11-27; added), but nothing planned |

## LinkedIn
- Many events are announced on LinkedIn. Tim pastes or forwards those into the chat; the scout does not search LinkedIn.

## Not working
| Source | URL | Status |
|---|---|---|
| Mulier Instituut — agenda | https://www.mulierinstituut.nl/agenda/ | not working (2026-11-20): 404, and the homepage has no agenda |
| Johan Cruyff Institute | https://www.cruyffinstitute.org/ | not working (2026-11-20): connection refused |
| Topsport Amsterdam | https://www.topsportamsterdam.nl/ | not reachable (2026-11-30): connection refused |
| Eventbrite category search (sport--business--events) | https://www.eventbrite.nl/d/netherlands/sport--business--events/ | not working (2026-11-27): 404 |
