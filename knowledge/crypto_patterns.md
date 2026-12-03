# Crypto patterns logbook (paper trading)

Hypotheses the `invest-crypto-analyst` tracks week by week. A pattern only counts as real after **at least 20 cases over at least 8 weeks**, and only becomes a rule proposal after a test on unseen data. Source of every number: `tools.crypto review` (journal in `logs/crypto_trade_journal.csv`, local).

## P1 — Borderline signals reverse quickly (whipsaw)
Idea: when the 24-hour average is only just above the 7-day average (`buy_margin_pct` < 0.2%), the price often turns back and the rule sells within ~12 hours with a loss plus double fees.
- 2026-11-26: ETH buy 24-11 07:00 UTC, margin 0.074%, sold after 5 h, -€0.62 (fees €0.40). Supports P1.
- 2026-12-03: no borderline buys. Control cases (clear signals): BTC and ETH bought 27-11 08:00 UTC with margins 0.936% / 0.902%, both sold after 27 h at a loss (-€2.21 / -€2.76). Clear signals reversed too, just more slowly — so a margin filter alone would not have prevented this week's losses. To check on the 4-year history: do borderline buys reverse more often than clear buys? (needs a tool option)
- Count: 1 supporting, 0 against (+2 clear-signal control cases, both losses). Status: te weinig gegevens.

## P2 — Mac sleep changes the trades
Idea: when the watch misses hours, it trades at a different moment than the rule intended; this changes results by luck, not skill.
- 2026-11-26: with full data the rule would have bought 24-11 02:00 (€1561.09) and sold 11:00 (€1537.39); the watch bought at 07:00 (€1559.39) and sold at 12:00 (€1552.41). The late sell got a higher price this time (helped).
- 2026-12-03: BTC full data buy 26-11 17:00 (€55,112.22) / sell 28-11 08:00 (€54,683.50); watch bought 27-11 08:00 (€56,108.66) and sold 28-11 11:00 (€54,052.54). ETH full data buy 26-11 19:00 (€1,548.26) / sell 28-11 05:00 (€1,519.40); watch bought 27-11 08:00 (€1,578.86) and sold 28-11 11:00 (€1,502.77). Late buy at a higher price and late sell at a lower price on both (hurt, 2 cases). The 01-12 buys happened at the same hour as full data (no effect). Open: the full-data sell signals of 03-12 (BTC 05:00 €54,208.01, ETH 08:00 €1,455.90) were missed because the watch was asleep; effect shows next week.
- Count: 3 round trips affected — 1 helped, 2 hurt. Status: te weinig gegevens.

## P3 — Selling after a turn protects the pot
Idea: after a sell signal the coin keeps falling (`after_sell_24h_pct` < 0).
- 2026-11-26: ETH -3.63% in the 24 h after the sell. Supports P3.
- 2026-12-03: BTC -1.0% and ETH -1.66% in the 24 h after the 28-11 sell. Supports P3 (2 cases).
- Count: 3 supporting, 0 against. Status: te weinig gegevens (and all cases are from a falling market, so this may just mean "the market fell").
