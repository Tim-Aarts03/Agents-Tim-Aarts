# Agent Registry

Overview of all sub-agents. Claude Code (the manager) routes work to them.
Definitions live in `.claude/agents/`; archived agents live in `archive/`.

## Active

| Agent | Domain | Task | Tools | Status |
|---|---|---|---|---|
| `career-job-scout` | Career | Weekly (Friday) top 1–5 job vacancies; learns from Tim's 1–5 ratings (role, plus optional separate organisation rating) | `tools/job_scoring.py`, `tools/preference_learning.py`, `tools/applications_log.py` | active |
| `career-event-scout` | Career | Weekly (Friday) top 1–5 networking events in the next six weeks; goal one event per month; learns from Tim's ratings before and after an event; never registers | `tools/events.py` (scoring, log `logs/events.csv`, learning, month check) | training |
| `career-cover-letter-writer` | Career | Cover letters (recipient's language) for vacancies Tim selects; manager exports approved letters to Word | `tools/letter_checks.py`, `tools/applications_log.py`, `tools/letter_docx.py` | active |
| `career-cv-advisor` | Career | Per selected vacancy: CV tailoring advice with exact text changes; manager applies approved changes to a copy of Tim's Canva CV and exports a PDF | Canva connector (manager), `knowledge/private_cv_en.md` | trial |
| `mail-promo-writer` | Mail | Weekly 1–3 sentence pitch for the bootcamp promotion mail | `tools/bootcamp_mail.py` (log) | training |
| `mail-sender` (Python tool, no LLM) | Mail | Sends ONE approved weekly promotion mail via Apple Mail; send-only, allowlist, approval hash, max 1 per group per session | `tools/mail_sender.py` | active |
| `bootcamp-form-cleaner` (Google Apps Script, no LLM) | Mail | Tuesday 20:00: mails the sign-ups to Tim as archive, then clears the fixed form | `tools/google_apps_script/clear_bootcamp_responses.gs` (runs in Tim's Google account) | active (first run OK 2026-11-23) |
| `bootcamp-reminder` (Google Apps Script, no LLM) | Mail | Monday ~12:45: reminder with weather advice to all sign-ups (BCC); phase 1 Gmail draft for Tim | `tools/google_apps_script/bootcamp_reminder.gs` (runs in Tim's Google account) | active (first run OK 2026-11-23) |
| `finance-weekly-bookkeeper` | Finance | Books Tim's Wednesday update (sessions, expenses, invoices, payments) into the monthly ledger; builds the monthly Excel in Tim's layout + year overview; flags overdue invoices and KOR status | `tools/bookkeeping.py`, `tools/bookkeeping_xlsx.py` | training |
| `finance-invoice-writer` | Finance | Drafts a sales invoice (Markdown + PDF in Tim's 001 layout) from unbilled sessions; manager finalizes after Tim's approval (PDF to `01 Verkoop Facturen/`, invoice booked) | `tools/invoice.py` | training |
| `finance-monthly-cashflow` | Finance | Tim's personal monthly cashflow: ING statements (PDF af + bij) → preview per column → after Tim's OK a new month row in his own workbook (charts kept); savings and health insurance left out, only the health difference counts; salary in the month it is for; month-end balances only when Tim gives them | `tools/cashflow.py`, `tools/cashflow_xlsx.py`, `knowledge/private_cashflow.xlsx` + `knowledge/private_cashflow_rules.json` (local) | training |
| `invest-portfolio-sheet` (Python tool + scheduled task, no LLM logic) | Finance | Monthly on the 16th 09:00: closing prices of the 15th (last close before it on weekends) for Tim's imaginary portfolio (13 stocks + Vanguard S&P 500, mixed currencies as Tim used them) into the 'Invest' sheet; flags moves >30% | `tools/invest_sheet.py` (Yahoo Finance public chart endpoint), scheduled task `invest-portfolio-16th`, log `logs/invest_sheet.md` (local) | active (from 5 Dec 2026) |
| `invest-crypto-analyst` | Invest | Thursday analysis of the paper-trading market watch (pot vs market, trades, health), max 1 rule proposal tested on unseen data | `tools/crypto.py` (report, review, backtest) | training |
| `crypto-market-watch` (Python, launchd, no LLM) | Invest | Hourly: BTC/ETH prices from the public Binance API, active rule, paper trades in a virtual €100 pot; alerts only when no prices for >24h | `tools/crypto.py tick` | active (from 23 Nov 2026) |
| `site-builder` (Python tool, no LLM) | Sales | Builds the one-page T.A Vitality website for employers (weekly movement sessions); phone/KvK filled from `knowledge/private_*`, output `output/site/index.html` (not online yet) | `tools/site_build.py`, `site/` | concept (brand style, 5-screen funnel, contact via mail/phone; not live: photo consent and domain pending) |
| `shopping-deal-scout` | Shopping | Searches Marktplaats (via `tools/marktplaats_search.py`: personal use, ≤20 listings, no seller data, robots.txt respected) and used-camera shops for a search (camera for YouTube: paused 2026-12-03, Tim uses his Fujifilm X-E2); ranks deals and learns from Tim's 1–5 ratings; on request only; never buys or contacts sellers | `tools/marktplaats_search.py`, `tools/deal_score.py`, `knowledge/deal_wishlist.json`, `knowledge/deal_sources.md`, `knowledge/deal_places.json`, log `logs/deals.csv` (local) | training |
| `running-session-planner` | Running | 07:00 on run days (Mon long, Wed quality, Fri/Sun easy): writes today's fully detailed session (warm-up, pace/km, HR zone, recoveries, cool-down) from principles + recent runs; logs plan vs actual; no medical advice | `tools/running.py` (paces, zones, spike/volume checks, log `logs/running.csv`, local), `knowledge/running_principles.md`, `knowledge/private_running*` (local) | training |
| `coach-site` (website, no LLM) | Running | Free coach for others (named Movement Coach). Running: Strava export or own input. Strength: own exercises and weights, logged with one tap. Sessions adapt to what was really done; data stays in the visitor's browser; the downloadable Claude skill is archived as a concept in `archive/coach_claude_package/` | `coach_site/` (rules in `engine.js` and `strength.js`), `tools/coach_site_build.py` → `output/coach-site/` | test phase (online for about five testers at https://tim-aarts03.github.io/movement-coach/, approved by Tim 2026-12-05; publish each new version only after Tim's OK with `tools/coach_site_publish.py`) |
| `qa-fact-checker` | QA | Checks every output against `/knowledge` | `tools/letter_checks.py` | active |

## Mail workflow (bootcamp, training phase until ~2 Dec 2026)
- **Wednesday 07:00 promotion mail:** `mail-promo-writer` → Tim picks a pitch (+ gives the new form link) → `tools/bootcamp_mail.py promo` per group → `qa-fact-checker` → `tools/mail_sender.py preview` → Tim approves this exact mail → `tools/mail_sender.py send --approved-hash` (logs automatically).
- **Monday ~12:45 reminder:** Apps Script `bootcamp_reminder.gs` in Tim's form makes a Gmail draft (BCC sign-ups, weather advice) → Tim sends. Text kept identical to `tools/bootcamp_mail.py reminder` by a test.
- **Automatic (phase 1, from 25 Nov 2026):** scheduled task `bootcamp-promo-wednesday` (Wed ~06:40, Mac app must be open) runs `tools/bootcamp_weekly.py check` → `mail-promo-writer` → `compose` → `qa-fact-checker` → `mail_sender draft`. Never sends. One fixed sign-up form since 19 Nov 2026 (`session: fixed`); responses must be cleared after each Tuesday session.
- After two error-free weeks: propose automatic sending (needs a CLAUDE.md change approved by Tim).

## Bookkeeping workflow (from 19 Nov 2026)
- **Wednesday, on Tim's message** (no scheduled run): Tim says what happened and what he spent → `finance-weekly-bookkeeper` → `tools.bookkeeping add` per entry → `build` (Excel in `Boekhouding/Maandelijkse administratie/`) → `report` (`output/finance/week_<date>.md`) → manager reports in Dutch, with questions for anything not booked.
- Source of truth: `Boekhouding/data/<YYYY-MM>.json` (git-ignored); config in `knowledge/private_bookkeeping.json`. KOR monitoring is part of the tool (no separate agent).

## Personal cashflow workflow (from 5 Dec 2026)
- **Monthly, on Tim's message:** Tim sends the ING 'af' and 'bij' PDFs → manager copies them to `knowledge/private_bank/<YYYY-MM>_{af,bij}.pdf` → `finance-monthly-cashflow` runs `tools.cashflow preview` → Tim answers the questions and approves → `tools.cashflow apply --approved` (backup in `knowledge/private_cashflow_backups/`). Corrections become rules via `tools.cashflow rule`. Balances only via `tools.cashflow assets` with Tim's numbers.

## Invoice workflow (from 19 Nov 2026)
- Tim asks for an invoice → `finance-invoice-writer` runs `tools.invoice draft` → `qa-fact-checker` on the Markdown → Tim approves the PDF → manager runs `tools.invoice finalize <nr> --approved` → Tim sends it himself; payment is booked later via the bookkeeper.
- Contract Sint Jacob: invoice afterwards, after 15 Dec 2026 (the tool warns when invoicing earlier).

## Invest workflow (paper trading only, from 23 Nov 2026)
- Never real money, exchange accounts, wallets or API keys (hard rule in CLAUDE.md §6).
- launchd job `com.agents.crypto-watch` runs `tools.crypto tick` hourly (Mac must be awake; missed hours are skipped, not traded afterwards). Disable with `.venv/bin/python -m tools.crypto uninstall-watch` (plist kept as `.disabled`).
- Thursday 09:00 scheduled task `invest-crypto-thursday` → `invest-crypto-analyst` → `output/invest/crypto_week_<date>.md` → Max reports. Rule changes only via `tools.crypto activate <rule> --reason ... --approved` after Tim's yes, and at least 28 days after the previous switch (enforced). Backtest covers 4 years, hourly and daily (`d_*`) rules, with return and largest drop.
- Data: `logs/crypto_state.json`, `logs/crypto_paper_trades.csv`, `logs/crypto_equity.csv`, `logs/crypto_history_*.csv` (git-ignored). Rules + rule history: `knowledge/crypto_rules.json` (in git).

## Planned

| Agent | Domain | Phase |
|---|---|---|
| `sales-quote-writer` | Sales | 2 |
| Bootcamp sign-up website (one fixed link, max 12, attendance) | Mail | 2b |
| `finance-income-tax-preparer` | Finance | 3 |

## Archived

_None yet._

## Running workflow (from 4 Dec 2026)
- **Mon/Wed/Fri/Sun 07:00** (scheduled task `running-session-morning`, Mac app must be open; runs on next launch otherwise): `running-session-planner` → `output/running/session_<date>.md`, shown in the scheduled run.
- **After the run:** Tim sends Max one line (km · time · avg HR · feel 1–5) → manager runs `tools.running actual`.
- History: one-time Strava bulk export in `knowledge/private_strava_export/` (free account; official Strava connector needs a paid subscription). Refresh the export now and then.
- After ~4 weeks of data: propose a weekly review agent.
