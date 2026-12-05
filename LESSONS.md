# LESSONS.md — Lessons Learned

Shared logbook of Tim and Claude. Goal: never make the same mistake twice and
remember decisions and preferences across sessions.

**How we use it**
- Claude adds an entry after every feature, bug fix or feedback moment.
- Tim may add or correct entries at any time.
- Before starting a task, Claude reads this file.
- Lessons that must always apply are proposed for `CLAUDE.md`.

**Format per entry**
```
### YYYY-MM-DD — short title
- Situation: what happened
- Lesson: what we learned
- Action: what changed (file, rule, agent)
```

---

### 2026-11-16 — Architecture choice C
- Situation: choice between Claude Code as manager (A), a standalone Python orchestrator (B) or a mix (C).
- Lesson: Tim is a beginner and has no income yet; cheapest and safest wins.
- Action: Claude Code manages sub-agents in `.claude/agents/`; deterministic Python tools in `/tools`. No standalone API agents unless Tim asks.

### 2026-11-16 — Sub-agents live in `.claude/agents/`
- Situation: CLAUDE.md prescribed `/agents`, but Claude Code only discovers sub-agents in `.claude/agents/`.
- Action: CLAUDE.md section 4 updated; naming `<domain>-<task>.md`; `archive/` and `agent_registry.md` added.

### 2026-11-16 — Source documents contained contradictions
- Situation: age (22 vs 24), language levels and Sint Jacob dates differed between CVs and letters.
- Lesson: source documents are not automatically correct; Tim confirms facts once, then `knowledge/profile.md` is the single source of truth.
- Action: corrected profile; `qa-fact-checker` checks every output against it.

### 2026-11-16 — LinkedIn may not be scraped
- Situation: LinkedIn's terms forbid automated searching.
- Action: job-scout searches public job sites and employer career pages; Tim forwards LinkedIn alerts manually.

### 2026-11-16 — VAT: KOR applies
- Situation: T.A Vitality is a sole proprietorship (eenmanszaak) using the KOR.
- Lesson: no VAT is charged and no VAT return is filed; instead monitor the €20,000 turnover threshold.
- Action: planned `finance-kor-monitor` instead of a VAT-return agent (phase 3).

### Tim's preferences (updated 2026-11-18, from the CLAUDE.md interview)
- Answers: 1–2 sentences, then what Tim must do; fixed closing block (Gedaan / Jij moet / Volgende stap).
- Open questions, not multiple choice. Technical explanation only for decisions Tim must make.
- Claude may commit and push on its own once tests pass; CLAUDE.md and profile.md changes need a plan + approval.
- Plan + approval for: new agents/tools, decisions on Tim's behalf, money, contacting other people (sending only with explicit approval per send).
- Never: spend money, share personal data, act outside the instructions or outside the project folder. No response from Tim = wait.
- Works only on the Mac from now on. Friday: the top 5 should be ready when Tim opens Claude, followed by an evaluation (max 3 improvements).
- Max 3 agents in parallel; warn only when a task costs money or uses unusually much.
- Improvement suggestions only when they really add value.
- Tim values honest feedback (2026-11-19): say plainly when something is not needed yet or when a different approach is better, even if he asked for something else.
- Tim is a beginner with AI: teach him short, practical tips on working with agents.
- Priority after career: mail agents (weekly use), then bookkeeping, then quotes.
- Goal in 10 weeks: career, mail and bookkeeping agent groups working under Claude; Tim only talks to Claude.
- Earlier: controls agents by chatting; agents are archived, never deleted; no banned phrases yet in letters.

### 2026-11-16 — Application log is tracked in git
- Situation: Tim works in ephemeral cloud sessions; a gitignored `logs/` folder would be lost each session, breaking the learning loop.
- Lesson: data needed for learning across sessions must live in git, as long as it contains no sensitive data.
- Action: `.gitignore` exception for `logs/applications.csv` (approved by Tim); noted in CLAUDE.md section 6.

### 2026-11-17 — First job-scout trial run: network blocked
- Situation: the cloud environment only allows package registries; every vacancy page failed (ENOTFOUND). Creating or updating the environment via Claude's tools was rejected by the service.
- Lesson: the scout correctly refused to rank vacancies from search snippets. Job sites must be allowed in the environment settings (done by Tim) before a web run.
- Action: until then, Tim pastes vacancy texts/links; scout should test one fetch first and stop early with a clear message.

### 2026-11-17 — Scoring model gaps found in trial run
- Situation: real input (LinkedIn post, Upfront) exposed gaps: no `unknown` location, `hours: unknown` scores the same as full-time, domain ambiguity (role vs organisation), subjective `strong_learning_environment`, binary `requirements_risk`, no "still open" check.
- Action (approved 2026-11-17): `location` is now derived by the tool from `city` + `knowledge/preferred_places.json`; `unknown` location; unknown hours < full-time; domain = role, not organisation; `learning_evidence` only from explicit text; graded `requirement_gaps`; network check + search-only mode in the scout.

### 2026-11-17 — Learning from Tim's ratings
- Situation: Tim wants the scout to learn which vacancies he finds interesting, also from his earlier applications.
- Lesson: an attractive company does not compensate for an unsuitable role (Upfront, rated 2). Tim wants a job (no internship; traineeship welcome) that looks strong on the CV, builds a network and offers many learning situations.
- Action: Tim rates every proposed vacancy 1–5; `tools/preference_learning.py` turns average ratings per feature (domain, role type, org type, employment type) into a bonus of max ±10, active after 3 ratings per feature. Log seeded with Cruyff Foundation (5), Kenniscentrum Specialist jeugd (5), Ajax internship (4), Upfront (2). Internships are excluded by the scoring tool.

### 2026-11-18 — Profile rebuilt from interview
- Situation: CV facts were outdated or inflated (Spanish "intermediate" is really A1–A2; "eerste divisie" at HFC is wrong; football ended through travel, then a cruciate ligament injury).
- Lesson: Tim's own CV overstates some things; letters must use `profile.md` only, never the CV PDFs.
- Action: `knowledge/profile.md` rewritten; references in `knowledge/private_references.md` (not in git).

### 2026-11-18 — Job preferences sharpened
- Tim wants to lead, set up projects and make policy; never buurtsportcoach or teaching sports lessons. Dream employers: Upfront, Adidas, UEFA Foundation. Organisations must do good for the world (not FIFA, not Red Bull).
- Action: `knowledge/job_filters.json` (excluded organisations and role types, preferred role types +5); scoring tool and scout updated.

### 2026-11-18 — Standing mandate for CLAUDE.md and profile.md
- Tim: "If I ask you to change CLAUDE.md or profile.md, just do it right in one go; I won't approve drafts."
- Action: CLAUDE.md §2 updated. Only changes Claude proposes itself still need approval.

### 2026-11-18 — First full job-scout run (local, network OK)
- Situation: 9 candidates, top 5 proposed; ~45 web calls. Indeed single job pages return 401, werkzoeken 403; career-page URLs had to be guessed (404 looked like a network failure). The fetch model invented one Indeed URL (dropped by the scout).
- Lesson: links from fetch summaries are not proof; unverified vacancies can outrank verified ones; QA caught overstated profile claims (Tim *coordinated* La Matanza sports lessons, he did not teach them).
- Open proposals: real career-page URLs in `knowledge/job_sources.md`; penalty or separate list for `verified: false`; hours threshold (≥32 = full-time); `--no-log-exclusion` flag for QA re-scoring; remove `domain:sports_brand` from the Upfront seed row.

### 2026-11-18 — Tim's ratings expose role vs. company conflict
- Situation: Tim rated ASICS graduate roles "company + programme 5, role 3 (merchandise) / 1 (social media)". One rating per vacancy applies to all features, so `org_type:commercial_brand` and `domain:sports_brand` are now active at 2.0 and will push sports brands down, the opposite of what Tim wants. The Upfront seed row (wrongly tagged `domain:sports_brand`) adds to this.
- Lesson: Tim judges the organisation and the role separately; the learning model must too.
- Proposal (needs Tim's OK): separate role rating and organisation rating, and fix the Upfront tag.

### 2026-11-18 — GitHub Desktop stashed uncommitted work
- Situation: pulling in GitHub Desktop put Claude's uncommitted changes in a stash ("!!GitHub_Desktop<main>"); the log looked empty.
- Action: restored with `git stash apply` (stash kept as backup). Commit finished work promptly, and run `git pull` at session start (CLAUDE.md §3).

### 2026-11-18 — Training round with fictional vacancies
- Situation: Tim wants to train the scout on his taste before real runs.
- Action: 20 varied fictional vacancies logged with status `training` (URLs `https://training.invalid/vNN`); Tim rates them 1–5 with reasons; ratings feed `tools/preference_learning.py` like real ratings. Scores are not shown to Tim to avoid anchoring.

### 2026-11-18 — What the 20 training ratings taught us
- Rated 5: traineeship with rotation (3), community & impact at a big brand (7), international youth foundation abroad (9), fundraising/partnerships at a youth foundation (14), traineeship consultancy for government (17), national sport policy (19).
- Pattern: big impact and scale + a strong network + learning from experienced people. Fundraising/partnership "sales" for a good cause is great; selling a product (sports nutrition) is not.
- Low: club management (1), event logistics (2), sports nutrition sales (2), research requiring a master's (2 now, 5 later), apps and start-ups not his own (-1 each by Tim's own rule).
- Feasibility lowers ratings (master's, years of experience): Tim wants a traineeship first, then policy roles.
- Hours and distance matter for average roles (Zaandam, 32 h), not for dream roles (40 h and abroad fine).
- Excluded organisation: De Atleetfabriek (Tim's earlier internship).

### 2026-11-18 — Scoring rebalanced after training round
- Situation: with the old weights, local roles near home (rated 3) ranked above Tim's 5s; learned bonuses alone could not fix it (leave-one-out Spearman ~0.33 for every learning weight tried).
- Lesson: fixed weights encoded my assumptions (domain and distance), not Tim's taste (scale of impact, network). Validate weights against Tim's ratings before trusting them.
- Action: new `impact_scale` field (international 20 / national 12 / unknown 5 / local 0); domain, location and hours points lowered; abroad not penalised for international impact; -10 for start-ups that are not Tim's own and -10 for app products; new role type `partnerships_fundraising` (preferred). Leave-one-out Spearman now 0.62; all four top-ranked training vacancies are rated 5.
- Known gap: one-off role types (e.g. fundraising, rated 5) stay low until rated more often.

### 2026-11-18 — First Friday run with rebalanced scoring
- Situation: only 5 candidates (all verified), no traineeships, top score 42. ~40 web calls; broad WebSearch mostly returns expired vacancies.
- Lesson: a good-cause fundraising role (Jeugdfonds, type Tim rated 5 in training) scored 28, below admin roles at UEFA: `domains: []` gives 0 domain points and `partnerships_fundraising` is not yet learned. The scout also wrote a self-computed "deadline in 6 days" (fixed); deadlines must be stated as dates only.
- Friday evaluation (proposals, need Tim's OK): (1) give fundraising/policy roles at foundations/government a domain or role-fit bonus; (2) fixed source URLs in `job_sources.md`, incl. uefa.com/insideuefa/careers and gehandicaptensport.nl; (3) traineeship providers list with recruiting months + LinkedIn alerts.

### 2026-11-18 — Ratings, letters and Friday-evaluation fixes
- Tim's ratings: Mulier onderzoeksassistent 5 (selected), UEFA Planning & Services Coordinator selected (no number yet), UEFA Club Competitions skipped (1–3 yrs data experience not feasible), Jeugdfonds fondsenwerver 1 (5 yrs experience required: a feasibility 1, not a dislike of fundraising), Happy2Move planner "prima" (no number yet).
- Lesson: Tim often answers without a number; ask for the missing numbers instead of guessing. Infeasibility drives ratings down, so a low rating on a preferred role type can be about requirements, not the role.
- Action (approved by Tim): `good_cause_role_bonus` (+10) for preferred roles at foundations/government (`knowledge/job_filters.json`); `knowledge/job_sources.md` rewritten with checked career-page URLs, a traineeship-provider list (recruitment months only when a page states them) and a "not working" list.
- Letters: writer used the recipient's language (English for UEFA). `tools.letter_checks` counts the "Notities voor Tim" below `---`, so every letter fails the 400-word check; Dutch-only typo and age checks do not work on English letters. Proposed fix needs Tim's OK.

### 2026-11-18 — Mail agents for the bootcamp (plan approved)
- Tim mails a weekly promotion (Wednesday 07:00) to Hof van Jacob (via his mother) and a few Jacob Kliniek addresses, and a standard reminder on Monday ~13:00 to people who signed up. Only the 1–3 sentence pitch changes each week.
- Goal: automatic creation and sending within ~2 weeks, after training on drafts. Tim fears "weird mails to everyone": QA before every draft.
- Action: `knowledge/bootcamp.md`, `tools/bootcamp_mail.py` (composition, dates, log), `tools/bootcamp_weather.py` (below 12 °C warm clothing; rain → covered balcony of team 2), agent `mail-promo-writer`. Participant names from examples anonymised in git.
- Open: Gmail draft route on the Mac (Gmail connector or Apple Mail), whether Form responses land in a Google Sheet, recipient addresses (`knowledge/private_mail_recipients.json`).

### 2026-11-18 — Bootcamp mail: recipient set, pitch training round
- Situation: Hof van Jacob mail goes to one contact person who forwards it (Tim has no access to internal Sint Jacob mailing lists); address stored in `knowledge/private_mail_recipients.json`. Before drafting real mails Tim wants to learn his taste first, like the job-scout training round.
- Action: `mail-promo-writer` wrote 20 pitches spread over length, tone, hook and emoji (`output/mail/pitch_training_2026-11-18.md`); Tim rates them 1–5. Manager fixed two small errors before showing them ("zeker jouw plekje", "🔥!").
- Open: where the ratings live (the mail log is git-ignored); this week's promotion mail waits until after the ratings.

### 2026-11-18 — UEFA letter finalised
- Tim is willing to relocate to Switzerland or France for UEFA, and would drop the T.A Vitality bootcamp for this job. Added "I am prepared to relocate to the Nyon area." to the letter (stated by Tim in chat; not yet in `profile.md`).

### 2026-11-18 — Approved letters go to Word automatically
- Tim wants a ready-to-send Word file as soon as he is satisfied with a letter.
- Action: `tools/letter_docx.py` exports the letter part (above `---`) to `output/career/letter_<org>_<date>.docx` (A4, Calibri 11); step added to the career workflow in CLAUDE.md §6. Give Tim the .docx path and the vacancy link together.

### 2026-11-18 — First applications sent
- Tim applied to UEFA Football Planning & Services Coordinator (rated 4: fits the gap year, moving abroad is fine, unsure about the role, very competitive) and Mulier Instituut onderzoeksassistent (rated 5). Happy2Move planner letter is ready but not sent.
- Happy2Move planner rated 3 (mainly administrative); letter written and exported to Word on Tim's request.
- Next: record outcomes (invited/rejected/no response) in `logs/applications.csv` and `knowledge/letter_style.md` when Tim hears back.

### 2026-11-18 — What the 20 pitch ratings taught us
- Rated 5: clearing your head after work (2), T-shirt progress (3), bring a colleague (11, 12), energy boost (14), dark November turned into fun (18). Rated 1–2: record of 10, limited places, sweat.
- Pattern: 2–3 sentences, emotion + call to action + 1–3 fitting emoji. One-liners feel bare. Topical hooks (Black Friday) are a plus. Never mention who pays or the weather.
- Tim rated by voice and sometimes without a number (11 inferred as 5 from "topper"; 13 and 16 missing).
- Action: style rules in `knowledge/bootcamp.md` (read by `mail-promo-writer`); ratings in `logs/pitch_ratings.csv` (local, git-ignored).
- Follow-up 2026-11-18: Tim corrected 11 to 4 (not the inferred 5), 13 = 3, 16 = 2. Inferring a number from words was wrong once: always ask.
- First real promotion mail (24 Nov) drafted with pitch 18, QA PASS; Tim sends it himself (no Gmail connector yet).

### 2026-11-18 — Sending the promotion mail after Tim's approval (approved plan)
- Tim's strict rules: the sender may do nothing else in his mail: no reading, searching or other mails; only the weekly promotion mail to the allowed account.
- Action: `tools/mail_sender.py` (Apple Mail via AppleScript, send-only). Refuses on: recipient not in `knowledge/private_mail_recipients.json`, non-promotion subject, content changed after Tim's approval (hash from `preview`), second send for the same session. `.claude/settings.json` denies Claude raw `osascript` and reading `~/Library/Mail`. Reminders to sign-ups are NOT covered yet (needs a new plan).
- Flow: preview → Tim says "verstuur" → send with that preview's hash. Approval per send stays.
- 2026-11-18: Tim chose "put it in Concepten" instead of sending. Added `draft` mode (AppleScript `save msg`, logged as `promo_draft`, does not block a later send). First draft for 24 Nov saved in Apple Mail.

### 2026-11-18 — Weekly promotion mail automated (phase 1, approved)
- Tim sent the first draft himself; goal is fully automatic weekly mails.
- Action: `tools/bootcamp_weekly.py` (check: link valid for the coming Tuesday, recipient present, no mail yet this session; compose: draft JSON + hash) and scheduled task `bootcamp-promo-wednesday` (Wed 06:30, runs in Auto mode, drafts only). Sign-up link lives in `knowledge/bootcamp_form.json` (`session` = Tuesday ISO date or `fixed`).
- Open: Tim to decide on one fixed form; phase 2 (auto-send) after two error-free weeks needs a CLAUDE.md change.

### 2026-11-19 — Friday run automated
- Tim wants the top 5 vacancies every Friday by 09:00 without doing anything himself; he only picks which ones to apply for.
- Action: local scheduled task `career-friday-run` (Claude app, Fridays 08:15 + a few minutes jitter, Auto mode). It pulls, runs `career-job-scout`, logs the vacancies, appends a Friday evaluation here, commits, tries to push and reports the top 5 in Dutch. It skips if today's vacancies file already exists (also avoids a double run via CLAUDE.md §3).
- Limits: runs only while the Claude app is open on Tim's Mac (otherwise on next launch); push fails without GitHub credentials in the terminal.

### 2026-11-19 — Evaluation week 1: role and organisation rated separately
- Situation: one rating per vacancy taught "sports brands are bad" from ASICS (company 5, roles 3 and 1); `org_type:commercial_brand` was at ~2.
- Action (approved by Tim): optional `org_rating` in `logs/applications.csv`; `org_type` and `impact_scale` learn from it when given, all other features from the role rating. ASICS org_rating 5 (Tim's own words); `domain:sports_brand` removed from the Upfront seed. `commercial_brand` is now 3.8. CLI: `rate <url> <role> --org <n> <reason>`.

### 2026-11-19 — Letter checks fixed
- Situation: notes below `---` were counted, so every letter failed the 400-word check; age and typo checks were Dutch-only.
- Action: `tools.letter_checks` checks only the part above `---`, detects nl/en, checks "23 years old"/"23-year-old" in English and skips Dutch typos there. All three existing letters now pass.

### 2026-11-19 — One fixed bootcamp sign-up form
- Tim now uses one fixed Google Form; `knowledge/bootcamp_form.json` set to `fixed`, so the Wednesday check no longer stops on an old link.
- Tim wants responses cleared every Tuesday. Claude has no access to Google Forms (and should not): approved a bound Google Apps Script in Tim's own form (`tools/google_apps_script/`), trigger Tuesday 20:00 Amsterdam. It archives responses to the Sheet "Bootcamp aanmeldingen archief" before `deleteAllResponses()`, and does nothing on other days. Tim installs it himself (Dutch step-by-step in the README).

### 2026-11-19 — Bookkeeping agent (plan approved)
- Situation: Tim kept monthly Excel files (7 tabs) plus a year overview by hand. He wants no scheduled run: on Wednesday he tells what happened and what he spent, and the books are updated.
- Lesson: Tim's "copy" in the project folder was a Finder alias, not a copy; check what a file really is before relying on it. Invoice 001 appears in both the September and October file (double entry); hand-made books need a check before being taken over.
- Action: `tools/bookkeeping.py` (JSON ledger per month, all arithmetic, checks, overdue invoices, KOR status) and `tools/bookkeeping_xlsx.py` (Excel in Tim's layout; never overwrites hand-made files); agent `finance-weekly-bookkeeper`. Data in `Boekhouding/` and `knowledge/private_bookkeeping.json`, both git-ignored. KOR monitoring folded into the tool instead of a separate agent.


### 2026-11-19 — Monday reminder via Apps Script (approved plan)
- Tim wants the Monday reminder sent automatically to everyone who signed up.
- Decision: the reminder runs as Apps Script in Tim's own form (`tools/google_apps_script/bootcamp_reminder.gs`, Monday ~12:45), so participant addresses never reach Claude or git. Same text and weather rules as `tools/bootcamp_mail.py`; `tests/test_apps_script_reminder.py` (Node) keeps both identical. Participants in BCC; at most one per Monday; nothing if nobody signed up.
- Phase 1: Gmail draft + a note to Tim; Tim sends. Phase 2 (`REMINDER_SEND_AUTOMATICALLY = true`) only after two error-free weeks and a CLAUDE.md change approved by Tim.

### 2026-11-19 — First bookkeeping update
- Tim: invoice 001 is unpaid but being handled; no reminders or questions about it. Sessions of 3, 10 and 17 Nov given; he did not give participant numbers.
- Lesson: Tim assumed sessions were already in the books; the agent only knows what Tim tells it. Participant numbers are optional, don't ask for them.
- Action: `participants` optional; invoice `follow_up` replaces the reminder suggestion. The agent still re-asked the invoice-001 date question from the setup log; that log line is now closed.


### 2026-11-19 — Apps Script asked for full Gmail access
- Situation: during install Google asked Tim for "everything you can do in Gmail" (read, delete, labels), because `GmailApp` always requires the full `mail.google.com` scope. Tim noticed and asked before accepting.
- Lesson: check which permissions a Google API call needs before handing Tim a script; least privilege also applies outside the project folder.
- Action: explicit `appsscript.json` with only `gmail.compose` (drafts + send), `forms.currentonly` and the other needed scopes; reminder uses the Gmail advanced service instead of `GmailApp`. Test fails if `GmailApp`/`MailApp` or the full Gmail scope ever returns. README tells Tim which text to expect on the consent screen.

### 2026-11-19 — Reminder dry run showed the wrong session date
- Situation: Tim's dry run on Thursday said "morgen (20 november)"; the script used "tomorrow" as the session date. Only correct on Mondays.
- Lesson: never derive a session date from "tomorrow"; always from the fixed weekday (Tuesday), like `next_tuesday` in Python. Test dry runs on other weekdays too.
- Action: `nextSession_()` = first Tuesday strictly after today (Amsterdam); Node test covers Monday, Thursday, Tuesday and summer time.

### 2026-11-19 — Tim's own November sheet is the layout standard
- Situation: Tim sent his own version of the November file (likely prepared in a chat elsewhere) with participants, five expenses (Claude Pro + reverse-charge VAT, cash yoga mats without receipt, Plus, Lidl gift) and his preferred layout.
- Lesson: Tim wants his familiar layout exactly: title row "owner | year | month", start/end times in hours, Cijfer column, assumptions directly under the table, colour code, "(voorlopig)" until the month is closed, short client name "Sint Jacob".
- Action: `tools/bookkeeping_xlsx.py` rewritten to his layout; free-text payment method and status, session rating, contract progress and session summary generated; data booked in the November ledger.
- Open: reverse-charge VAT means a VAT return although the KOR applies (earlier lesson said "no VAT return"); Tim checks this with an accountant.

### 2026-11-19 — Business name stays T.A Vitality
- Situation: Tim's sheet mentioned a new trade name; Claude adopted it in the bookkeeping. Tim: "Houd T.A Vitality aan", everything back.
- Lesson: never adopt a new business name (or other identity fact) from a document; confirm with Tim first.
- Action: config, November note and Excel files back to T.A Vitality.


### 2026-11-19 — Google permissions cut to the minimum (Tim: "remove all unnecessary permissions")
- Situation: the consent screen still asked for all spreadsheets (archive Sheet) and e-mail address access.
- Action: archive is now a mail to Tim himself (reuses `gmail.compose`; nothing is deleted if that mail fails); Tim's address comes from the Gmail profile. `appsscript.json` has exactly 4 scopes: `forms.currentonly`, `gmail.compose`, `script.external_request`, `script.scriptapp`. A test fails if a scope is added or a broad service (SpreadsheetApp, DriveApp, Session, GmailApp) is used.
- Lesson: for every scope ask "can an existing permission do this?" before adding a new one; extras like an archive Sheet cost Tim permissions he never asked for.

### 2026-11-19 — Identity file
- Tim: "we've worked for days but I don't know you yet."
- Action: `IDENTITY.md` (Dutch, for Tim): who the manager is, no memory between sessions (files are the memory), team overview, principles, this week's mistakes, what Claude knows about Tim, tips. Keep the team table and mistakes section current.

### 2026-11-19 — Manager persona "Max"
- Tim wants the manager to feel like a real person: name, tone, personality, hobbies.
- Action: persona Max at the top of `IDENTITY.md` (calm, direct, honest, coaching; sports images max once per conversation; motto "Eerst de feiten, dan de actie."). Clearly marked as a role played by Claude; CLAUDE.md always wins. CLAUDE.md §1 and §3 updated (Tim's own request, so done directly): read IDENTITY.md at session start and keep it current.

### 2026-11-19 — Bookkeeping folder must be a real folder in the project
- Situation: `Boekhouding` in the project became a Finder alias to a copy outside the project (`.../Tim Aarts/Claude/Boekhouding`), so the agent read and wrote outside the project without noticing.
- Lesson: an alias or symlink looks like a folder to Tim but sends work elsewhere; check with `file` before trusting a folder.
- Action: real copy in `Boekhouding/` (alias archived in `archive/`, git-ignored); `tools.bookkeeping` refuses to run when `Boekhouding` is not a real folder inside the project; `.claude/settings.json` denies Claude access to `/Applications/School/**`.


### 2026-11-19 — November bookkeeping approved
- Tim checked the November file, year overview and weekly report: "alles ziet er goed uit". First real Wednesday update on 25 Nov 2026; agent stays in training until then.

### 2026-11-19 — Invoice agent built
- Tim approved `finance-invoice-writer`: drafts from unbilled sessions, Tim approves, sends himself.
- Decisions: all numbers, numbering (ledgers + PDFs in `01 Verkoop Facturen/`), due date (payment term from config, 14 days) and booking in `tools/invoice.py`; PDF via reportlab in the layout of invoice 001. Fixed invoice details (KVK, BTW-id, IBAN, client address) taken from invoice 001 into `knowledge/private_bookkeeping.json` (not in git). Drafts never use up a number; `finalize` needs `--approved` and refuses overwrites, reused numbers and outdated drafts.
- Fixed from 001: "factuur bedrag" → "factuurbedrag", month names lowercase, term 25 → 14 days per config. Added lesson dates under the description so the client can check.
- Open: invoice 001 PDF says 16 Sep 2026, the ledger says 7 Oct 2026; Tim said not to ask about 001, so left as is. Sender address on 001 has no postcode/town.

### 2026-11-19 — Invoice layout approved
- Tim approved the layout of draft 002. Client on invoices: "Stichting Sint Jacob" (full legal name). Sender address gets postcode + town; postcode asked from Tim, never looked up online (would send his address to an outside service).

### 2026-11-20 — Friday run (automated)
- 5 candidates, all verified (pages opened), ~40 web calls; mode normal; top score 38 (UEFA Media Attendance Assistants). Weak week: no policy, project-lead or traineeship roles; three UEFA admin/logistics roles rank high on employer points alone.
- Proposals (need Tim's OK, not implemented):
  1. Update `knowledge/job_sources.md`: mark Krajicek, KNVB and VU pages as not working; add adidas `jobs.adidas-group.com/search/?locationsearch=Amsterdam`, Upfront via magnet.me and the Noord-Holland traineeship (recruits in February).
  2. Add policy/trainee boards (binnenlandsbestuur.nl/vacatures, werkenvoornederland filtered on VWS/sport) and ask Tim for LinkedIn alerts; broad WebSearch mostly returned dead (404/410) pages.
  3. Scoring: flag "no vacancy above X" weeks, or lower impact points for `operations_logistics`/`finance_admin` roles that Tim rates low.

### 2026-11-20 — Tim's ratings of the Friday run
- Ratings (role / org): UEFA Media Attendance 2, EURO Access 2, Event Workforce 2 (org not given as a number, but "UEFA is sowieso een goede organisatie"); Upfront Junior Recruiter 3 / 4 (Tim said 3.5 overall); adidas Partner BD Lead 1 / 5 (Tim said 2.5 overall). All `skipped`: no letters this week.
- Tim's preferences: no media or social media roles (confirms ASICS); dislikes recruiting; junior level is a plus; 5+ years of experience = never getting in; an Upfront children's event role would be a 10. Watch for traineeships above all.
- Open: ratings are whole numbers, so half points (3.5, 2.5) are kept only in `feedback`. Asked Tim for a UEFA org rating, otherwise three role-2 ratings teach that federations are weak (the ASICS problem).

### 2026-11-20 — Networking event scout (plan approved)
- Tim wants to network: every Friday an overview of fitting networking events, and go to one event per month that helps his future.
- Tim: no price limit, available any day and time, doesn't know yet what he likes: "send things, I rate them 1–5, you learn".
- Action: `career-event-scout` + `tools/events.py` (scoring, six-week window, excluded organisers from `job_filters.json`, log `logs/events.csv` tracked in git, learning from ratings, month check). Fixed weights are small and the learned bonus large (±25, 3 ratings per feature), so Tim's ratings drive the ranking. A rating after attending overrides the rating beforehand. Price is shown and learned as a band, never filtered. Added to the `career-friday-run` scheduled task.
- Trial run (2026-11-20): 7 candidates, 5 shown, scores 17–29; quiet holiday period, nothing in Amsterdam/Haarlem, nothing from dream employers. Best source: Vereniging Sport en Gemeenten agenda. Mulier and cruyffinstitute.org agendas don't work; KSB uses `/events/`.
- The tool ranked a fully booked event #1: added `sold_out` (excluded). Multi-date events: first date in the window. Missing year: only if the weekday matches.
- Open proposal: more sources (Sports Innovation League/Rockstart, NOC*NSF, Net Impact Amsterdam, Amsterdam Sportgala).

### 2026-11-20 — First event ratings, no online events, training round
- Tim's ratings: online talkshow Europe 4, DCSEM sports medicine congress 4 ("te hoog gegrepen betekent niet oninteressant"). No number yet for the Didam webinar; Werkconferentie and Workshop XL needed an explanation first.
- Lesson: Tim can't rate an event from its title; the overview must say what it is, who comes and what you do there. Agent output now has a "Wat is het" part.
- Tim: "online is gewoon niet wat ik zoek": `tools/events.py` now excludes online events.
- Training round: 20 varied fictional in-person events logged with status `training` (`https://training.invalid/eNN`); rating sheet `output/career/event_training_2026-11-20.md`; scores hidden to avoid anchoring.

### 2026-11-23 — Event training ratings 1–10
- Ratings: 1→4, 2→4, 3→3, 4→5, 5→2, 6→4, 7→4, 8→5, 9→3, 10→4 (Tim corrected 10 from 5 to 4 himself). Reasons are stored in `logs/events.csv`.
- Lesson: price is a timing question, not a dislike. Tim wants free events first and paid congresses later. The learned `price:` bonus will capture "now"; ask again after his first events.
- Tim asked whether the €395 congress is worth it: give an honest view, but the decision is his.

### 2026-11-23 — Event training ratings 11–20 and first check of the model
- Ratings: 11→5, 12→4, 13→3, 14→3, 15→4, 16→5, 17→5, 18→5, 19→4 (Tim corrected his 5 himself), 20→2. Average of all ratings ≈ 3.9: Tim rates generously.
- Check: leave-one-out Spearman between tool score and rating is only 0.2 (centring on Tim's mean instead of 3 gives 0.12, so not adopted). The features (topic, type, price, place) miss what really drives him: "does this fit my next step now".
- Decision: no scoring change yet. Real events with ratings before and after attending will tell more than fictional ones; re-check after ~10 real ratings.

### 2026-11-23 — First automatic Monday reminder went well
- Tim: the Apps Script reminder draft (Monday ~12:45) was correct and he sent it.
- Action: `bootcamp-reminder` marked active in the registry and IDENTITY.md. Phase 2 (auto-send) for reminder and promotion only after two error-free weeks, with a CLAUDE.md change approved by Tim.

### 2026-11-23 — Ratings for trial-run events
- Werkconferentie Sportinnovator 3 (good network, topic doesn't appeal), Workshop XL 2 (aimed at people already working at a municipality; 10–20 people is too small and too intense). Didam webinar not rated: it is online, so it is filtered out anyway.
- Lesson: "small group" is not automatically a plus for Tim; a training day for people already in the job scores low (same pattern as the fundraising masterclass).
- Approved by Tim: `small_group` now earns 0 network points (was +3).

### 2026-11-23 — Location moved to the balcony of team 2
- Tim: from now on the session is on the (covered) balcony of team 2, not the binnenplaats.
- Action: promotion mail says "op het balkon van team 2"; rain advice in the reminder (Python and Apps Script) now reads "We staan op het overdekte balkon van team 2, dus regen is geen probleem."; `knowledge/bootcamp.md` and `mail-promo-writer` updated. The Apps Script copy in Tim's Google account must be re-pasted by Tim to take effect.

### 2026-11-23 — Invest department: from tickets to crypto paper trading
- Tim wanted a ticket-resale predictor (TicketSwap). TicketSwap blocks bots, and its rules (pasted by Tim) forbid scraping and reselling with purely commercial intent; margin after fees and the 120% cap is ~€1–7 per ticket. Proposed paper trading; Tim chose crypto paper trading instead (automatic public data, fast feedback).
- Hard rule approved by Tim: invest never uses real money, accounts, wallets or keys; switching only via a separate decision after ≥3 months of good results (CLAUDE.md §6).
- Tim's goal: learn, steady results, horizon ~5 years. No pings per paper trade; Thursday analysis in the Claude app; alert only when the watch breaks or the pot moves >5 pp away from the market (both directions). Rule changes need his approval (overfitting risk explained).
- Tim wants sparring: keep giving honest feedback and better ideas (confirmed again).
- First backtest (2 years hourly BTC/ETH, 70/30 split): no rule beat buy-and-hold convincingly on unseen data; best-on-train (breakout_24_336) only marginally beat buy-and-hold on test (-11.9% vs -13.9%, within noise), and the active default sma_cross_24_168 did -19.1%, around coin-flip level -18.3%). Lesson: hourly rules are mostly noise plus fees; slower rules fit Tim's 5-year horizon better — candidate for the first Thursday proposal.
- launchd job runs fine from ~/Documents with the framework Python (no privacy block).

### 2026-11-23 — Crypto learning loop sharpened (approved by Tim)
- Tim asked whether the tactic works long-term. Honest answer: as a learning project yes; beating the market structurally unlikely; trend rules mainly reduce deep drops. Risk named: testing many rules on the same data finds luck, not skill.
- Built: slow daily rules (`d_*`), largest-drop measure (backtest + report), 4-year backtest, and a 28-day minimum before the active rule may be switched (live paper weeks are the real test).
- 4-year backtest (test = last ~14 months, a falling market: buy-and-hold -48%, largest drop -67%): best daily rules -4% to -6% with drops of -13% to -38%; active hourly rule -47%; coin flip -34%. In the rising train period buy-and-hold (+372%) beat every rule (best daily +178%). Confirms: trend rules protect in crashes and lag in rallies. One test period in one market type is not proof.
- Earliest possible switch from `sma_cross_24_168`: 2026-12-21.

### 2026-11-23 — Pushing works from Claude Code
- Push kept failing (no GitHub login for command-line git). Homebrew cannot build gh on this Intel Mac (outdated Command Line Tools); installed the official gh .pkg instead (checksum verified), Tim ran `gh auth login`, `gh auth setup-git` links git. Claude can now push itself.

### 2026-11-26 — First Thursday crypto analysis
- Pot €99.38 (-0.62%) vs market -6.25% (+5.63 pp, divergence flag on, upward). Only one ETH round trip (buy 24-11 07:00, sell 12:00 UTC, -€0.42 incl. fees); otherwise in euros while the market fell. Three live days prove nothing.
- Health: 19 hours recorded, 49 missed since start, no errors — the Mac sleeping stops the hourly job. Data gaps make live results less reliable; flagged to Tim.
- `report` assumes 168 expected hours even in the first week; read `missed_hours` instead.
- Mistake caught later the same day: the analyst (and I, in the report to Tim) said the ETH trade lost €0.42; it lost €0.62. The sell row's `eur` is the value before the sell fee. Fix: `tools.crypto review` now computes `result_eur` per round trip; the analyst must use it.

### 2026-11-26 — Weekly trade review instead of new rules (Tim's choice)
- Tim keeps the current rule and wants to learn from each week: why did it fall, when did we buy, what did it yield, luck or skill. Goal: recognise patterns over time.
- Built `tools.crypto review` (full exchange prices incl. hours the Mac slept, round trips with fees vs price move, signal strength, after-sell move, luck check vs random holds of the same length, trade journal in `logs/crypto_trade_journal.csv`) and `knowledge/crypto_patterns.md` (hypotheses with counts; real only after ≥20 cases over ≥8 weeks). Analyst gets a "Wedstrijdbespreking" section.
- Honest to Tim: beating "the rest" is very hard; patterns from a few weeks are mostly noise, so we count before we believe.
- Candidate for 2026-12-21 (question only): `d_breakout_10_100` (test -5.24%, drop -13.16%), picked using the test period itself → overfitting risk named. Backtest numbers shift a little as the 4-year data window moves (buy-and-hold test -52.29% now vs -48% on 23-11).

### 2026-12-03 — Second Thursday crypto analysis
- Pot €92.43 (last tick 2-12 16:47 UTC): week -6.99% vs market -0.91% (-6.08 pp, divergence flag on, downward); since start -7.57% vs -6.52% (-1.05 pp). Two losing round trips (BTC -€2.21, ETH -€2.76, bought 27-11 near the week top, sold 28-11): classic whipsaw of the hourly rule. Journal total -€5.59 over 3 round trips, €1.17 fees.
- Mac sleep is now the biggest distortion: 30 of 168 hours recorded, 122 missed; ticks happened later than the signal, so buys were dearer and sells cheaper (pattern P2: 1 helped, 2 hurt). Sell signals of 3-12 were also missed, so both coins are still open.
- `report` week market (-0.91%) only spans recorded ticks; `review` uses full exchange prices (BTC -6.52%, ETH -6.04%). Always name which one is used.
- All numbers checked against `report`, `review` and `backtest`: no mismatches this week.
- Open (approved by Tim, continue 2026-12-04): run the market watch in the cloud via a scheduled GitHub Actions workflow, so it ticks hourly while the Mac sleeps. Supersedes the "Mac-uptime" tool idea. To do first: check repo visibility (Tim does not know if it is private), test whether a GitHub runner can reach Binance (US IPs may be blocked; try data-api.binance.vision, which `http_get` must then allow), decide how state/prices get into git. Keep launchd running until the cloud run is proven. Bash was denied mid-task on 2026-12-03, so nothing was built.

### 2026-11-24 — LinkedIn leads feed the Friday run
- Tim pasted 9 LinkedIn vacancies (lnkd.in links) to include on Friday.
- Action: leads stored in `logs/job_leads.md` (local, status open/processed); `career-job-scout` must turn every open lead into a candidate by looking it up on the employer's own site or a public job board (never opening LinkedIn), else `verified: false` with Tim's link; the scheduled Friday task brief and checks updated accordingly; output marks them "(jouw LinkedIn-tip)".
- Noted: several leads hit known filters or low-fit role types (finance head, account executive = commercial sales, Australia); the run reports why each lead did not reach the top 5.

### 2026-11-24 — Team Visma lead rated 5, scoring missed it
- Tim rated the Team Visma | Lease a Bike travel & planning coordinator (LinkedIn lead) a 5 and asked for a letter; real page found on teamvismaleaseabike.nl, deadline 29 November.
- The scoring tool gives it only 28 (no domain points for operations at a top professional sports team; operations_logistics not preferred). Proposal for Tim: a domain or bonus for roles inside elite/international sports organisations (UEFA, top cycling/football teams).
- Letter rule clarified in `letter_style.md`: Tim wants the short skill sentence in every letter (QA flagged it twice against the old wording).

### 2026-11-24 — New facts from Tim's letter feedback
- Tim added facts for the Team Visma letter; recorded in `knowledge/profile.md` (Tim's own statements, 2026-11-24): English excellent, can get by in Spanish (formally ~A1–A2 per 18-11 interview — flagged to Tim), earlier gap year of travel with lots of self-planning and hotel booking, Argentina for the internship, cycling affinity (Tour de France family tradition), Mathematics B = problem-solving.
- Lesson: the writer listed "affinity with cycling" and "booking hotels" as gaps; Tim had both. The writer's notes should ask Tim about such gaps (as it did) — and I should pass those questions on before finalising.

### 2026-11-24 — AI skill added; CV-advice agent requested
- New fact in `profile.md` (Tim): works well with AI; built a small program with AI at Sint Jacob, which contributed to the grade 10.
- Tim asked for an agent that gives tailored CV advice per vacancy; plan proposed first (new agent → plan + approval, CLAUDE.md §2).

### 2026-11-24 — CV advisor built (plan approved by Tim)
- New agent `career-cv-advisor`: per selected vacancy, advice with exact OUD → NIEUW text changes; manager applies approved changes to a COPY of Tim's Canva CV (`DAG0GcTT33A`, never the original) and exports a PDF. Canva connected by Tim. CV text snapshot in `knowledge/private_cv_en.md` (not in git).
- Trial (Team Visma): 8 CV lines conflict with `profile.md` (e.g. "Student" title, language levels, T.A Vitality bootcamp is for employees not residents, "managing budgets", Canva "Proficient"). The CV overstated things before; the advisor must keep checking every line.
- Gaps: Tim's Dutch CV exists only as a PDF (no Canva design found); copying files from outside the project folder was refused, so Tim drags them in himself.

### 2026-11-24 — First tailored CV exported from Canva
- Applied the approved advice to a copy (`DAHb0Sbr2mg`, "Tim Aarts CV - Team Visma Lease a Bike"); original `DAG0GcTT33A` untouched. Exported to `output/career/cv_tim-aarts_team-visma-lease-a-bike_2026-11-24.pdf`.
- Lesson: Canva text boxes do not reflow — a longer Sint Jacob text pushed "Grade: 10" onto the next heading. Fix: keep replacement texts about as long as the originals; check the thumbnail after every edit; show Tim the preview before committing. Rule added to `career-cv-advisor`.
- Trade-offs made for space: "budget/medical" dropped at Sint Jacob, Canva skill swapped for AI tools, title "Graduate".

### 2026-11-24 — Letter writer trained on four approved letters
- Tim: letters must above all be tailored to the organisation he applies to.
- Action: `knowledge/letter_style.md` now has a tailoring section (research their own site; ≥4 organisation-specific elements; swap test), a structure blueprint from the Mulier, UEFA, Happy2Move and Visma letters, tone rules and "check profile before calling something a gap". `career-cover-letter-writer` got an organisation-research step, a tailoring self-check and fixed note sections (incl. "Vragen voor Tim"); `qa-fact-checker` checks tailoring.

### 2026-11-24 — CV profile stays general
- Tim found the tailored Profile section too job-specific. Profile now general (personality: energetic, entrepreneurial, eager to learn, thrives on challenges); tailoring happens in experience lines and skills. Rule + approved text added to `career-cv-advisor`; Visma CV copy updated and re-exported.

### 2026-11-24 — First B2B prospect list for T.A Vitality (Haarlem)
- Tim wants large Haarlem employers to offer one movement session per week (cold calls/mails/visits). Manager did the research directly (no agent yet); list in `output/sales/prospects_haarlem_2026-11-24.md` (12 organisations + Industriekring Haarlem as network entry).
- Lesson: no public ranking of Haarlem's largest employers exists; headcounts come from scattered annual reports and are often years old, so every figure carries source + year. No contact names collected (privacy); Tim looks up HR/vitality contacts himself.
- Open for Tim: price/format of a session, available times, region (Haarlem only or also Heemstede/Hoofddorp/Velsen). If this becomes recurring, propose a `sales-lead-scout` agent.
- Tim's criterion (same day): many employees at ONE location. Care chains spread over nursing homes (Zorgbalans) don't qualify — only physios/higher-educated staff would join; Teva (one factory site) is "perfect", Spaarne Gasthuis Haarlem-Zuid a good option. List v2 ranks by expected headcount per site; spread-out organisations moved to "afgevallen".

### 2026-11-24 — Website for T.A Vitality: Tim's brief
- Goal: employers (e.g. Teva) see that T.A Vitality exists and can fill in a contact form or book an introductory call; Tim can refer prospects to it.
- Content: weekly movement sessions only. No prices. Small, focused, clear, easy to scan.
- Public details: Tim's name, phone number and KvK number. NO e-mail address. Do NOT name Sint Jacob as a client. No photos, no logo yet.
- Colours: Tim is defining them via a separate branding chat and will come back with them.
- Domain: none yet. First build the site and see if it works; domain (costs money) is a later decision.
- Privacy: phone and KvK stay out of git (placeholders in the source, filled from `knowledge/private_*` at build time).
- Built (same day): `site/index.template.html` + `site/config.json` (colours, `form_url`, `booking_url`) → `.venv/bin/python -m tools.site_build` → `output/site/index.html`. Without links the buttons fall back to "Bel voor een kennismaking". Tests guard: no "Jacob", no "@", no "€" on the page. Placeholder colours until Tim's branding chat delivers.

### 2026-11-24 — Brandbook T.A Vitality: Tim's interview answers + concept v1
- Story: work and life are merging; employers should care for their people; movement is the best way to break up or end a workday; people should go to work with a good feeling ("way of living", not just a paycheck).
- Feel: timeless, "a good product" (quality, not luxury), honest. Avoid: exuberant, gold, high-end, gym, in-your-face, testosterone, muscles. Wanted: smooth, beautiful, product-design-like.
- Colour: a red slightly darker/different than normal red; a bit daring, something that grabs. References: Apple, Netflix, Spotify, On.
- Logo: undecided; does not have to be a V/TA monogram; asked for 4 sketches. No slogan idea.
- Clothing: clean, ONE colour, small logo on the back. Website tone: "u", businesslike, direct, honest.
- Earlier attempt "Break V." (Tim's artifact): terracotta #AE5D4E, peach, Fraunces serif; Tim was not satisfied. Concept v1 deliberately goes deeper red, sans-serif (Inter Tight/Inter), fewer warm tones.
- Concept v1: `output/brand/brandbook_2026-11-24.html` (Vitality-rood #A3302B, Inkt, Kalk, Steen, Blos; logos A–D; 5 slogans; clothing rules). Contrast/CMYK computed in Python. After Tim's approval: `knowledge/brand.md` + colours into `site/config.json`.
- Lesson: files outside the project folder (Tim's school branding files) cannot be read — ask Tim to drag them into the project folder.
- Decisions (same day): logo B (two circles); name "T.A Vitality" with ONE dot (deliberate signature), lowercase "t.a vitality" in logo; the dot is a brand device; red #A3302B approved; slogan "werk in beweging.".
- Tim's wish: stay authentic — not like other vitality brands and not like typical Claude/AI design. Lesson: v1 was exactly the Claude default (cream background, Inter, rounded cards, pill tags, numbered kickers). v2 deliberately: white + ink + one red, straight corners, hairlines, Archivo at 112% width, lowercase headings with red dot, lens as graphic device. Anti-pattern list lives in `knowledge/brand.md` — every agent that makes visual or written output follows it.
- Brand is now in `knowledge/brand.md` + `knowledge/brand/logo/*.svg`; website colours updated in `site/config.json`. Website layout itself (rounded cards, system font) is not yet restyled to the brand.
- Feedback v2: "te wit" — Tim liked the full red cover. Brandbook now alternates red/ink/beton/white sections with large cropped circles; ratio white 40 / red 30 / ink 25. Lesson: "anders" must not become "leeg"; character comes from bold full surfaces, not decoration.
- Feedback v3: "te grote vlakken, je moet inzoomen". Lesson: check documents at normal size on laptop AND phone width, not zoomed out; cap block heights (logo tiles ~170 px), keep text ≥14 px and headings moderate. A brandbook is read, not a poster.
- Feedback v4: compact version "te compact" → reverted to the large version (red/ink surfaces, big blocks). Compact copy archived as `output/brand/brandbook_v2-compact_2026-11-24.html`. Lesson: make one small step per feedback round instead of a full resize; when Tim says "inzoomen" ask which part feels too big.
- Final choice (same day): Tim reverted to the FIRST brandbook (`output/brand/brandbook_2026-11-24.html`: kalk/inkt/rood/steen/blos, Inter Tight + Inter, rounded cards). v2 archived in `output/brand/archief/`. `knowledge/brand.md`, logo SVGs (inkt #1D1C1A, Inter Tight) and `site/config.json` now follow v1; decisions (logo B, one dot, slogan, tone, clothing) unchanged. Lesson: Tim's "anders dan anderen" wish lost to what he actually liked visually — show, don't theorise; keep earlier versions so a revert is one step.
- Choices applied to v1 (same day): only logo B (geometry = SVG files), lockup + slogan, new "naam & punt" section, slogan section, files section; open questions removed. Original concept kept in `output/brand/archief/brandbook_v1-concept_2026-11-24.html`. Fixed: inline grid styles overflowed on narrow screens.
- Website restyled to the brand (same day): dark cover hero "werk in beweging.", logo lockup in header/footer, Inter Tight + Inter, kalk background, white rounded cards, red buttons, favicon; copy switched from "je/jullie" to "u" (brand tone). Test changed: a bare "@" (CSS/font URL) is allowed, an e-mail address or mailto: is not. Still open: form_url and booking_url are empty, so the only button is "Bel voor een kennismaking"; no domain yet.
- Status (Tim, same day): website saved as CONCEPT — `output/site/concept_website_2026-11-24.html` (not live, not final). Brandbook v1 with choices is the working version.

### 2026-11-24 — First real weekly bookkeeping update
- Tim sent the session (4 participants) plus an ING single-transaction PDF instead of a receipt. Manager copied the PDF into `Boekhouding/03 Bankafschriften/`, read it and passed exact figures to `finance-weekly-bookkeeper`; booked without questions, all checks OK.
- Lesson: an ING "Details af- en bijschrijving" PDF is enough proof of amount/date; always copy attachments from Downloads into the project folder first.

### 2026-11-24 — Week-1 review: Tim's real goal and a week without new agents
- Tim: the goal is not necessarily a job; he is orienting and above all learning to work well with Claude. Judge progress on how well the collaboration and agents work, not on applications sent.
- Decision (Tim): finish the week without new agents; agents, conversations and way of working are fine for now. Team Visma application sent.
- Not satisfied: the T.A Vitality website — needs a lot more work (next design focus, small steps per feedback round, see brandbook lessons).
- Tim liked the sharp feedback: keep giving honest week reviews, including Max's own mistakes.

### 2026-11-25 — Scheduled bootcamp promo run
- Went fine (Black Friday pitch, QA PASS, draft saved), but `mail-promo-writer` took ~56 minutes for 3 tool calls; watch whether this repeats.

### 2026-11-25 — First automatic promotion draft, edited by Tim
- The Wednesday task drafted a Black Friday pitch (3 sentences, 2 emoji, "kost je helemaal niks", sportspullen sentence). Tim liked the Black Friday deal but shortened it to 2 sentences, dropped the "free" and sportspullen parts, and removed the balcony from the date line.
- Lesson: Tim's final edit is the best training signal; compare draft vs. sent and turn the difference into rules. One hook per pitch; never mention money/free; no location in the date line.
- Action: date line now "Dinsdag … om 16:15 is er een nieuwe beweegsessie."; Tim's version added as example 8 and as a style rule in `knowledge/bootcamp.md`; logged as `promo_sent` with feedback.

### 2026-11-25 — Website design: skills, references and hero round 1
- Tim wants skills for an excellent site. Recommended (install card shown): Anthropic `frontend-design`, Anthropic `Design` (critique, accessibility, ux-copy; leave its Gmail/Slack/Figma connectors off), community `Website Copywriting & Positioning`. Not recommended: hosted builders (Wix, Ullbek, 8B) — lock-in, cost, data elsewhere. Not installed yet at the time of round 1.
- References: moooi.com (smooth, edge, slow, moves, good product) + uitpaulineskeuken.nl (clear, calm, organised). Analysis recorded in `knowledge/brand.md` → "Website direction". Later: site becomes a browsable place (weetjes, cases) — keep structure extendable.
- Round 1 (hero only, small step): full-screen dark hero, centred light-weight "werk in beweging.", uppercase kicker, slow SMIL animation of the two logo circles drifting together with the lens fading in, staggered text rise (easeOutExpo), scroll cue; reduced-motion respected.
- Lesson: an SVG clip-path follows the transform of the element it is applied to — put the clip on an untransformed wrapper group when both shapes move.
- Cookie banners on reference sites: always "Weiger alles"; where only "Accepteer alles" exists, accept nothing and hide the banner locally for the screenshot.
- Hero feedback (same day): "bijna perfect"; scroll cue now follows the circles' rhythm (2.6 s entrance, 10 s breath, same easing). Lesson: every moving element on a page shares one tempo.
- Plugins: `frontend-design` installed by Tim. "taste-skill" is NOT in the claude.ai directory; it is a community GitHub project (Leonxlnx/taste-skill, MIT), installed via the `claude` CLI. Only the original repo, not forks; Max does not install third-party code without Tim's explicit go.
- Scroll cue v3 (Tim): back to a top-to-bottom drop at the original speed (~2.8 s), but ONE drop each time the rings are closest and turn (2.6 s, then every 10 s); light stays white, fills the line, then dims out in place until the next turn. Verified by sampling ring position and cue state over time (in sync at 2.6 s and 12.6 s). Lesson: for motion feedback, ask when/how fast/what happens in between before building — Tim's answers were precise and saved a round.
- Scroll cue v4 (Tim): the light drops at EVERY turn of the rings (towards and away from each other), so every 5 s instead of 10 s. Verified with the SVG animation clock: ring turns and cue drops both at 27.6 s and 32.6 s. Lesson: "when the rings change" means every direction change, not only when they meet — check both extremes of a back-and-forth motion.
- Scroll cue v5 (Tim: "top perfect", then fine-tuned): light falls in 2 s (same ease-out as the rings), then dims linearly over the remaining 3 s until the next ring turn. Measured: full at 2 s, 70% at 3 s, 37% at 4 s, ~0 at 5 s.

### 2026-11-25 — Hero (step 1) re-checked with impeccable
- Critique via two isolated sub-agents (design review + detector): 23/36. Design is specific (logo rings = hero motion); weak spot is conversion (phone-only CTA). Saved in `.impeccable/critique/`.
- Tim's decisions: no visible phone number in the hero for now; NO booking link — he wants visitors to fill in their own e-mail address so he gets a message that someone wants a meeting (contact form, to be built with privacy text). Headline font bug fixed (only Inter Tight 600 was loaded; now 500;600) — before/after screenshots in `output/site/vergelijking/`. Wordmark dot kalk on dark (site, `*_kleur-op-donker.svg`, brand.md).
- Invisible fixes: focus rings, 44 px tap areas (Contact, scroll cue), header outside / hero inside `<main>`, role=img on footer logo, ::selection in brand red, balanced lead text, subtle ring on the CTA over the lens, smooth scroll off for reduced motion, SMIL paused off-screen and frozen at 2.7 s for reduced motion.
- Lesson: headless Chrome (`--virtual-time-budget`) gives real-font screenshots when the preview pane has no network; use it for before/after comparisons.
- Left standing: 3x kicker-above-heading on section labels (round 2); new `cramped-padding` on `.cover` is a false positive (content is inset by `.wrap` padding).
- Headline weight (same day): after seeing before/after, Tim chose the OLD semi-bold (600) over the lighter 500. Set explicitly in CSS (no longer an accidental fallback) and recorded in brand.md. Lesson: a "bug" that produced a look the owner likes is a design decision once he has seen both — show, then let him choose. Kept: Inter Tight 500 is still loaded for other uses; kalk dot and accessibility fixes stay.

### 2026-11-25 — Website round 2: "Wat het uw organisatie oplevert"
- Interview facts (Tim): the EMPLOYER chooses moment, duration and group size; the employer only provides an outdoor covered space; benefits Tim sees: connection between colleagues, switching off after a long stressful day, and (Tim's pick instead of "purpose") less sick leave.
- Built as a type-led block: big heading + one intro line, three benefit rows with hairlines (title left, text right), and a short "U kiest / U zorgt voor / Ik regel" list. No cards, no label above the heading, no motion (the hero stays the one moving moment). Detector: section clean.
- Honesty: sick-leave line phrased as "kan bijdragen aan een lager ziekteverzuim" (general effect of exercise, not a measured result of Tim's own sessions). "Ik regel de rest: de sessie, het materiaal en de begeleiding" follows from Tim saying the employer only provides the space — confirm with Tim.
- taste-skill read: built for photo-led sites with its own kit and stock photos; conflicts with brand.md (no stock photos, real phone/KvK). Use its principles only (one section per screen, equal edges, no scroll fade-ins, no invented figures), not its kit.
- Lesson: headless Chrome on macOS cannot render below ~500 px wide, so phone screenshots crop; verify phone layout with the in-app browser's mobile preset + an overflow check instead.
- Round 2 feedback (Tim): "U zorgt voor een overdekte buitenruimte" removed (comes up in the intro call); "Minder ziekteverzuim" replaced by an ideas benefit — provisional "Ideeën in beweging." until Tim picks from the options; photo slots added per benefit row. Build tool now supports photos (`photos` + `photo_placeholders` in config, files copied from git-ignored `site/photos/`, alt text enforced) with 2 new tests.
- Lesson: photos of participants are personal data and the repo is public — keep them out of git by design, not by remembering.
- Ideas benefit: Tim chose option 4 — "Het beste idee van de dag." / "Komt vaak niet in een vergadering, maar tijdens het bewegen."
- Photo test (same day): Tim asked for internet photos as a test first. Used three free-licence Pexels photos (5319491 cottonbro, 8556555 Edmond Dantès, 4427816 August de Richelieu), hot-linked in a separate test page `output/site/test_internetfotos.html` (no download, real site untouched); screenshot in `output/site/vergelijking/`. Stock photos stay a TEST only (brand.md: real sessions only on the live site).
- Tim also shared three real session photos in chat (outdoor courtyard, groups stretching, ring/bean-bag game). Before using them: participant consent, and check for client identifiers (orange shirt/flag text, building signage) because Sint Jacob may not be named as a client.
- Own-photo test (same day): Tim's three session photos copied to git-ignored `site/photos/` (sessie_rekken, sessie_ringen_1/2; the two portrait ones cropped to 4:3, which also cuts the flag with the client logo). Test page `output/site/test_eigenfotos.html`. Finding: real photos beat stock on honesty and energy, but at slot size (~220 px) the people in the wide group shot become tiny — consider bigger photos or tighter crops.
- "Kers op de taart" (same day): Tim finds the benefits block too white/dry; wants a surprising detail, red stays an accent for now. Three variants built on the own-photo test page: `output/site/voorbeeld_1_blos.html` (blos ground; body text darkened to #57524B because steen on blos is only 3.9:1), `voorbeeld_2_lens.html` (photo in a circle + red outline circle, overlap tinted as the lens — logo in every photo; CSS only, container-query units), `voorbeeld_3_band.html` (one full red band "Werk is meer dan een salaris halen." between blocks). Screenshots in `output/site/vergelijking/`.
- Tim chose ideas 1 + 3 (blos ground + one red band) and put them in the real template; detector clean for this block. Photos in the real site stay placeholders until participant consent.
- Skills, honest status (Tim asked whether skills run automatically): Claude picks a skill when a task matches its description; the impeccable design hook runs automatically after every page edit. In this session impeccable was used explicitly (critique) and taste-skill was read manually; `frontend-design` is enabled on Tim's account but does NOT appear in this session's skill list, so it was never actually loaded — a new session should pick it up. Working agreement proposed: every round = build (frontend-design/taste principles) → impeccable detector (automatic) → impeccable critique at the end of a finished block.
- Blos reverted (Tim, same evening): benefits block back on the kalk ground with its original text colours; the red band stays. Lesson: Tim judges accents on the real page, not on a variant — keep each accent removable on its own (one CSS block per accent).
- Skills check (new session, 2026-11-25 evening): `frontend-design`, `impeccable` and `taste-skill` (design-taste-frontend) are now all in the session skill list, so round 3 can actually load frontend-design.
- Critique blocks 1-2 (impeccable dual-agent + frontend-design + taste lenses): 22/32. Top points: block 2 has no hard fact, no action after the red band, three different column lines, photo grid fragile with partial consent, red dot on every h3. Presented to Tim; nothing changed yet.
- Block 3 input (Tim): collaboration with an employer goes contact → intake → plan → movement tailored to them (4 steps, not 3).
- Critique fixes applied (Tim chose 2, 3, 5 + minors; 4 left as is): "Kennismaken" outline button in the red band → #contact; block 2 on one shared 12-column grid (intro, benefit text and "Ik regel" start on the same line); no red dot on the benefit h3s (dot stays on h1, h2s and band); h3 balanced; benefits list is a <ul>; unused Inter Tight 500 no longer loaded. Screenshots in `output/site/vergelijking/blok2_na_critique_*`.
- Lesson: headless Chrome at a tall window stretches a 100svh hero over the whole shot; use `impeccable shot --full` and crop with sips instead.
- Block 3 (Tim): "ik" form stays; steps contact → intake → plan → op maat, copy only from Tim's own words (no price, no trial session). Three examples built as separate pages `output/site/blok3_voorbeeld_{a_rijen,b_kolommen,c_kop}.html` (A rows like block 2, B four columns on one line with numbered rings and the last ring red, C "Contact. Intake. Plan. Bewegen." as the heading); real template untouched. Screenshots in `output/site/vergelijking/blok3_*`.
- Block 3 built (Tim chose B): "Vier stappen. Meer is het niet." with four numbered rings on one line, last ring red; on phone a vertical line that stops at step 4. Old card/tag/step-nr CSS removed (unused). Detector: only "Wie ben ik" kicker left (block 4).

### 2026-11-25 — Click-through funnel (desktop), three examples
- Tim's wish: the hero is an opening page; visitors click through the site like a funnel to raise the chance of contact. Only a click leaves a screen (no scrolling out); feeling "satisfying, rustig en smooth"; the rings move outward when leaving the hero; phones keep the normal scroll page.
- Safety first (Tim asked): scroll version saved as git tag `website-scrollversie-2026-11-25` and copy `output/site/archief/website_scrollversie_2026-11-25.html`.
- Built as an add-on script on copies (`output/site/funnel_voorbeeld_{a,b,c}.html`, source in `output/site/funnel_bron/`): six screens (hero → benefits → band → steps → about → contact), a forward button on each screen, back via "Terug"/browser back/arrow keys, a thin red progress line, header switches colour per screen. Same ring exit in all three; the arrival differs: A glide up, B through the rings (depth + blur), C a circle that opens from where you clicked.
- Bugs found while testing: a tall screen centred with flexbox cut off its heading (use margin-block: auto); transparent screens showed the dark hero through them; the ring exit with expo ease-out was gone before you could see it (ease-in-out, 1.9 s); header colour must switch when the new screen arrives, not on click.
- Open: block 2 is taller than one laptop screen while the photo placeholders are shown, so that screen scrolls inside itself.
- Tim chose B ("door de ringen") and it is now in the real site (`site/index.template.html`): desktop click-through funnel of six screens, rings grow and drift outward when leaving the hero, phones keep scrolling. Header takes the screen's colour while a tall screen is scrolled. Tested: full route hero → contact, Terug, logo back to start, no console errors, phone has no funnel and no horizontal overflow.
- Photos (Tim, 25 Nov): three black-and-white shoot photos by Anna van Dorp | AVD Productions in block 2 (haasje-over → Verbinding, plank portrait → Loskoppelen, kettlebell → Beste idee). Files only in git-ignored `site/photos/`; config now supports a validated crop `position` per photo and a `photo_credit` shown in the footer, because the crops cut off the watermark. Open for go-live: licence/credit terms with the photographer and consent of the second person in two photos.
- Fourth photo (group in crow pose, AVD) placed on the red band screen, right of "Werk is meer dan een salaris halen." (stacked under the text on phones). Tim asked to remove the "De Atl…" bottle text: the file itself is cropped (bottom 125 px off), not only hidden by CSS. Tim: no consent for the photos yet, so the site stays a concept.
- Lesson: an image pasted in chat may not reach the disk on the first try; check the images folder before promising to place it.

### 2026-11-27 — Friday run (automated)
- **Vacancies:** 5 ranked (2 verified), top score 30 (UEFA EURO Commercial Operations Coordinator, deadline 29 Nov). Weak week again: no policy/project/traineeship role open. Tim's 8 LinkedIn leads: Virtuagym #2 (30, verified), Feyenoord #4 and Adelaide United #5 (13, unverified); BikeBusinesshub, HEAD, House of Sports, Huis voor de Sport Groningen, Pro League all 13 and below the top 5 on tie-break (could not be found outside LinkedIn). All set to `processed 2026-11-27`.
- **Events:** 5 found (holiday period), top score 54 (Jong VSG at ISU EK Allround & Sprint, 8 Jan 2027, €49). No event yet this month. Keuze van de maand = FC STRAAT Play-offs (29 Nov, score 9) only because it is the last November event.
- Sources: Sportinnovator agenda now empty (script-filled), Eventbrite category 404; I amsterdam business calendar added. Feyenoord (403), Huis voor de Sport Groningen (404) and proleague.be/jobs (404) failed for the job scout.
- Improvement proposals (not implemented, need Tim's OK):
  1. Unverified LinkedIn leads all score 13 because every field is unknown; let the scout fill role type/country from the title, or (better) Tim pastes the full vacancy text with the link.
  2. Keuze van de maand: from ~the 20th, pick the best event of next month instead of a weak last event of this month.
  3. Refresh sources for both scouts: add policy job boards (binnenlandsbestuur.nl, Sport en Gemeenten) and script-free sport agendas (Mulier, KNVB, NOC*NSF, Topsport Amsterdam); mark the failing pages as not working in `knowledge/job_sources.md`.

### 2026-11-29 — Tim's ratings for the Friday run of 27 Nov
- Virtuagym 2 (app sales, no purpose, no office for an app), Jeugdfonds administratief medewerker 2 (admin work, even in a good domain), Feyenoord brand activatie role 2 / org 4 (dislikes marketing, likes the club), Adelaide United 1 (no emigration for an ops role). UEFA EURO Commercial Ops: role 2-3 (logged as 2), org 4 (commercial ops, support work, lacks 1-3 years experience, travel/feasibility of Nyon). Tim added (30 Nov): working in another country is attractive in itself; the problem is the role, not abroad.
- Pattern confirmed: purpose beats brand. A great organisation does not rescue a sales/marketing/admin/support role, and moving abroad is only worth it for a role he really wants.

### 2026-11-29 — Tim's event ratings for the Friday run of 27 Nov
- Jong VSG at ISU EK (Heerenveen) 4 (young sport professionals, Thialf, food/drinks; only distance keeps it from a 5; Tim is doubting whether to go, status stays `proposed`). Founders Mesh 2 (no sport, founders/investors not useful now). SSIG symposium Groningen 2 (no networking, too far; would go in Haarlem/Amsterdam). VSG Experttraining 2 (for people already in the job). FC STRAAT Play-offs 2 (a tournament, not a networking event).
- Pattern: sport + young professionals + a real networking moment is what Tim wants; distance costs a point or more; startup/investor events and events for people already in the job score low; an event page without a networking part is not a networking event.
- Tim wants this feedback round every Friday so the scouts fit him better each week.

### 2026-11-30 — Website: "Wie ben ik" removed, contact via mail or phone
- Tim is not satisfied with the "Wie ben ik" block and does not yet know what he wants there → removed completely (HTML, CSS, funnel screen). Funnel is now five screens: hero → benefits → band → steps ("Kennismaken") → contact. A test guards that the block stays out.
- Contact block: "Plan een kennismaking: mail of bel direct." with buttons "Mail mij" (mailto, subject "Kennismaking T.A Vitality") and "Bel direct", plus e-mail and phone as text. Replaces the earlier plan for a contact form where visitors type their own address.
- Tim now wants his e-mail address public on the site (reverses the 2026-11-24 "no e-mail" rule). He typed "timarts12@…"; the address in `knowledge/private_contact.md` is spelled differently, so the build reads it from that file (never hard-coded in git) and Max flagged the spelling to Tim; Tim confirmed the address in the private file is correct. Test now allows exactly the configured address and no other.
- Verified: phone width has no overflow (e-mail/phone links no longer break mid-number); desktop funnel builds five screens with the right button labels (headless Chrome, since the preview pane runs file pages as static snapshots without the funnel script).

### 2026-11-30 — Website: teaser countdown and "Hoe het werkt."
- Tim wants a clock counting down 10 years from yesterday (29 Nov 2026) to zero, purely to raise curiosity; what happens at zero is undecided. Built as a quiet line in the hero's bottom-left ("3651d 11:19:11"), aligned with the logo edge, no label, no animation beyond the ticking digits, aria-hidden. Target date computed in Python (`countdown_target`: Amsterdam midnight 29 Nov 2036, CET/CEST offset, 29 Feb fallback) via `countdown_start`/`countdown_years` in `site/config.json`; the page only does the ticking.
- Steps heading "Vier stappen. Meer is het niet." → "Hoe het werkt." (Tim).
- Open (Tim is thinking): a replacement for the band line "Werk is meer dan een salaris halen." — Tim dislikes it. Not changed yet.

### 2026-11-30 — Website: red band page removed, footer centred
- Tim removed the "Werk is meer dan een salaris halen." page for now (no better line yet). Funnel is now four screens: hero → benefits ("Hoe werkt het?") → steps ("Kennismaken") → contact. Band HTML/CSS and funnel code removed; the group photo slot `band_1` (avd_groep_kraai.jpg, position 42% 50%) taken out of `site/config.json` — the file stays in `site/photos/`, restore from git history if the band returns.
- Footer (logo + Tim Aarts · KvK · Tel. · Foto's) now centred and stacked instead of logo left / text right.

### 2026-11-30 — Website: clock twice, colour concepts
- Clock moved: hero clock now centred between the buttons and the scroll-cue line (hero bottom padding 150 px to make room); a second clock on the contact screen between the e-mail/phone line and the footer. One script ticks both.
- Colour test (Tim: try 3 concept colours incl. a green and a blue): `site/color_variants.json` (groen #2F6B4F, blauw #2A4FA0, pruim #6E2F5B) → `.venv/bin/python -m tools.site_build --variant <name>` → `output/site/kleur_<name>.html`. Only the primary (red) is swapped; hover shade and kicker tint are derived in Python, favicon follows. The tool refuses a primary with <4.5:1 contrast for button text. Real site stays red; brand.md unchanged. Comparison: `output/site/vergelijking/kleuren_naast_elkaar_2026-11-30.png`.
- Interpretation flagged to Tim: "3 colours, with a green and a blue" read as 3 in total (third = pruim); 5 is one config line away.

### 2026-11-30 — Pruim is the brand colour; Terug fixed
- Tim chose pruim (#6E2F5B) over red: "wat een geweldige kleur". Applied to `site/config.json` (hover #60294F, blos tint #D8C9CC, both derived in Python), `knowledge/brand.md` (table, contrast, ratios, logo rules) and all logo SVGs; `eenkleur-rood` files renamed to `eenkleur-pruim`. Red logos archived in `knowledge/brand/archief/rood_tot_2026-11-30/`. Brandbook HTML in `output/brand/` still shows red (not updated).
- Pruim on inkt is only 1.8:1 → on dark backgrounds the dot/lens are decoration only; text and logo lines stay kalk.
- Bug: "Terug" did nothing on the benefits screen. The button relied only on `history.back()`, which some viewers refuse (the app preview logs "Not allowed to navigate top frame"). Now `goBack()` tries history and falls back to stepping back directly after 350 ms; all history calls are wrapped in try/catch. Tested headless with working and with deliberately blocked history.
- Also: no focus ring on the funnel headings that receive focus after each step (they are not controls).
- Lesson: navigation must never depend on a browser feature that can be refused; always have a direct fallback.

### 2026-11-30 — Website: technical SEO basis
- Tim asked for SEO/SEA advice (given in chat: domain + Search Console first, Google Business Profile, technical basis, keywords verified later with Keyword Planner/Search Console, local links, SEA only after ~2 months live and only with Tim's budget decision) and then approved building the free technical basis.
- Built: title "Beweegsessies voor medewerkers in Haarlem | T.A Vitality" (≤60), meta description (≤160, both enforced by the tool), Open Graph tags, theme-color, schema.org ProfessionalService JSON-LD (only facts visible on the page: name, slogan, phone, e-mail, founder, area Haarlem). `site_url` in `site/config.json` is empty until there is a domain; once set, the build adds canonical + og:url + url and writes `robots.txt` and `sitemap.xml`.
- Still missing until the domain exists: og:image (needs an absolute URL), Search Console, Google Business Profile (Tim creates it himself).

### 2026-11-30 — Website: "Uitvoering" and rings fly fully out
- Step 4 "Op maat" → "Uitvoering" (Tim).
- Ring exit (Tim: rings stopped halfway): they faded out over 1.4 s and the next screen covered them at 0.9 s, so they vanished mid-move. Now they travel 420 SVG units (~2000 px) in 1.5 s, stay fully visible while moving, fade only at 1.3 s when already off-screen; next screen starts at 1.0 s. Measured in the in-app browser at 1440 px: both rings off-screen by ~0.75 s.
- Lesson: headless Chrome with `--virtual-time-budget` does NOT advance CSS transitions (currentTime stays 0), so it cannot verify transition timing. Measure in the in-app browser instead: toggle the class by hand and sample `getBoundingClientRect()` over time (works without the funnel being active).

### 2026-11-30 — Week-2 review (24–30 Nov)
- Week without new agents kept. ~48 commits, almost all website (Tim's chosen focus); 216 tests pass.
- Career loop works: Friday run automated, Tim rated all 5 vacancies and 5 events with reasons (pattern: purpose beats brand; sport + young professionals + real networking). Visma sent. No event attended in November (goal 1/month missed; Jong VSG 8 Jan is the candidate).
- Mail: promo drafts on 18 and 25 Nov, but Tim edited the second → promotion is NOT ready for auto-send yet. Reminder: 23 Nov OK; 30 Nov still to confirm by Tim before proposing phase 2.
- Invest: crypto watch recorded only 38 of 168 hours (Mac asleep/closed); the >24h alert never fired because gaps were shorter. Pot -5.6% vs market -7.5%. Max should have flagged the missed hours in the Thursday analysis.
- Website: big steps (hero, funnel, steps, contact, SEO, pruim), but several reversals in one week (red approved 24 Nov → pruim 30 Nov; e-mail hidden → public; band and "Wie ben ik" removed). Advice: let pruim settle a few days before anything is printed/ordered; brandbook still red.
- Open proposals still waiting for Tim: Visma/elite-sport bonus, 3 Friday proposals of 20 Nov, 3 of 27 Nov.
- Reverted (same day): Tim said Max misunderstood the ring wish; ring exit back to the previous version (translate ±120, scale 2.6, fade, next screen at 0.9 s). "Uitvoering" stays. Lesson (again, see 2026-11-25 motion lessons): for motion feedback, ask what exactly is wrong and what it should look like BEFORE building.
- Ring exit, after asking (same day): Tim's answers — the problem is WHERE they disappear (between centre and edge instead of at the edge); left ring must leave through the left edge, right ring through the right edge; growth stays; next screen may already rise meanwhile (if that feels wrong: only after both rings are gone). Built: original tempo (1.9 s, same easing, scale 2.6) but travel ±420 SVG units and no fade until off-screen (fade at 1.7 s); next screen still at 0.9 s. Measured at 1440 px: inner edges reach the screen edges at ~0.8 s.
- Ring exit, Tim's screenshot (same day, ~2000 px wide window): the rings were cut by a straight vertical line well inside the screen — the edge of the hero SVG itself (max 1180 px wide), not the screen edge. Fix: `overflow: visible` on `.hero-mark`, so only the hero (= screen edge) cuts them. Fade restored to the original (opacity 1.4 s while moving), travel ±420 kept. Verified by freezing a mid-exit frame at 2000 px in the in-app browser.
- Lesson: ask for (or take) a screenshot at the user's real screen size; Max had measured at 1440 px, where the SVG almost spans the screen and the clipping did not show.

### 2026-11-30 — Decisions on the open scout proposals
- Tim: (1) no bonus for elite sports organisations; (3) NO "weak week" filter — always show the top 5, even if weak, because his ratings on weak vacancies teach the scout what he does not like; (4) nothing built for LinkedIn leads — Tim pastes the vacancy text for leads he really wants judged; (5) no "keuze van de maand" change — Tim picks events himself and keeps giving feedback.
- (2) Sources, approved: Binnenlands Bestuur (sport filter is ignored, scan the list), adidas Amsterdam search, NOC*NSF sub-agendas. Checked and NOT added: VSG vacancy page (404), Topsport Amsterdam (unreachable).
- Tim questioned "broken pages": KNVB, Krajicek and VU do work (my 20 Nov claim was wrong); Feyenoord only blocks automated visitors (403), Pro League was a guessed URL. Lesson: say "the scout cannot read this page" instead of "broken", and re-check before calling a page not working.

### 2026-11-30 — Second Monday reminder OK
- Tim: the Apps Script reminder draft of 30 Nov was correct and he sent it. Two error-free weeks (23 and 30 Nov) → phase 2 (auto-send) may now be proposed; needs a CLAUDE.md change approved by Tim. Promotion mail is not yet error-free (Tim edited the 25 Nov draft).
- Hero → next screen 10% faster (Tim: "top", then "net iets te lang"): click-to-fully-visible was 0.9 s delay + 1.1 s fade-in = 2.0 s; delay now 0.7 s → 1.8 s. Only the hero exit changed; other screen transitions untouched.

### 2026-12-01 — First month change in the bookkeeping
- Session 1 Dec (5 participants, no costs) booked in a new December ledger; `init 2026-12` carried over invoice 001 (with follow-up note) and 9 unbilled sessions correctly.
- Gap found: open notes from November (Plus receipt, yoga mats without proof, reverse-charge VAT, contract signature) are NOT carried over; they stay only in the November file. Proposed to Tim; November not closed yet (still "voorlopig").

### 2026-12-01 — Open November points: Tim's answers
- Contract signature: Tim handles it; never ask or remind (rule added to `finance-weekly-bookkeeper`, like invoice 001).
- Reverse-charge VAT Claude Pro (€ 3,78): comes on top of the price; under the KOR it cannot be offset, so Tim pays it himself as a cost. Tim asks how/when to pay it.
- Tim's "met vacature hoef je niks over te vragen" was speech-to-text for "facturen": never ask about invoices or the contract (agent rule widened to all invoices).
- Plus receipt 9 Nov arrived: Bio+ chia seeds € 3,99, 9% VAT € 0,33, matches bank (I60369); saved as `Boekhouding/02 Inkoopfacturen /Bon_Plus_Heemstede_2026-11-09.jpg`, open point removed.
- Lesson: Tim dictates; when a word does not fit the context, it is likely a speech-to-text error — ask once, briefly.

### 2026-12-01 — Website: "meer beweging", three ideas
- Tim sent three colour photos of a real session (ring-and-beanbag course in a courtyard; flag and orange shirt show the client's logo). Saved git-ignored as `site/photos/sessie_parcours_{1,2,3}.jpg`. Client identifiers must be cropped/blurred and participants must consent before any live use.
- Asked for three ideas for more movement on the site using this content; presented, nothing built yet.
- Tim parked the movement ideas (1 logo → parcours, 2 photo story, 3 rings that move along) and paused the website session. Resume point: pick an idea, B/W conversion of the session photos, client logos cropped, then block 4 "Wie ben ik". Site stays a concept until photo consent.

### 2026-12-01 — Marketplace deal agent: first questions (camera)
- Tim wants an agent that finds the best Marktplaats deals, trained on his taste like the job scout. First product: a used camera for weekly arty YouTube videos (~5 min), indoors on a stack of books (no tripod at first), interchangeable lenses and manual settings welcome, max budget €80, area Haarlem + max 5 km. Not yet read up on models; wants good image and good audio.
- Lesson: Marktplaats terms forbid collecting sellers' personal data; no clear scraping clause found yet, so take the safe route (like LinkedIn): Tim's saved-search alerts or links, no automated crawling.
- Action: 15 fictional training listings in `output/marketplace/camera_training_2026-12-01.md` (prices are indications, not checked); agent plan awaits Tim's OK.

### 2026-12-02 — Bootcamp promo (scheduled run)
- Surprising: the recommended pitch ("een dinsdagmiddag vol energie en een leeg hoofd") nearly repeated last week's sent wording; qa-fact-checker caught it as a note. Lesson: mail-promo-writer should compare its pitches with the last sent pitch in `logs/bootcamp_mails.csv` and avoid reusing phrases.
- Tim edited the pitch himself (removed "een leeg hoofd" because it was in last week's mail) and wants clear variation from week to week; connecting to the previous mail is welcome ("Black Friday-deal gemist? …"). Rule added to `knowledge/bootcamp.md`; edited pitch logged in `logs/bootcamp_mails.csv`.
- Final 2 Dec mail sent by Tim: the callback pitch ("Black Friday-deal gemist? …"), without "op Hof van Jacob" and with "Meld je samen met je collega aan en pak hem uit" (corrected final version). Added as style example 9 plus rules in `knowledge/bootcamp.md` (no location in the pitch, colleague as a "together" angle).

### 2026-12-02 — Deal scout built (plan approved)
- Action: agent `shopping-deal-scout`, `tools/deal_score.py` (price vs budget, straight-line distance from Haarlem, condition, feature points, learned bonus per search, capped ±15), `knowledge/deal_wishlist.json`, `knowledge/deal_places.json`, tests. 15 fictional camera listings logged as `training` in `logs/deals.csv` (local, git-ignored).
- Assumption to confirm: "Haarlem + max 5 km" = 9 km straight-line from Haarlem-Centrum. Zandvoort (~7 km) is inside; the first training sheet wrongly called it "net buiten 5 km" (fixed).
- Watch: a body without a lens (550D, €45) ranks first on price; Tim's ratings should show whether `lens_included` needs more weight.

### 2026-12-02 — Camera training ratings (14 of 15)
- Ratings: 600D 5, 1100D 5, D3200 5, G3 3, NEX-5 1, 550D body 4, 600D vlog kit 3, D3100 3, camcorder 3, 600D dead pixels 1, GH2 5, PowerShot 3, A5000 3, 700D 4. EOS M (t09): number unclear in the voice transcript, asked instead of inferred; Tim confirmed 5 on 2026-12-03.
- Pattern: mic input is a must (no mic = 3), interchangeable lenses wanted, compact a plus, vlog kit not needed, Canon/Nikon trusted, Panasonic unknown (but GH2 still 5 for video quality). Scratches, missing charger/battery or defects = 1.
- Price: Tim stopped rating on price ("alles onder de €300 is goedkoop"), so the €80 budget no longer matches his ratings; asked for a real maximum. Amsterdam is fine too.
- Action: `mic_input` 12→20, `charger_missing`/`battery_missing` → -15, `defect` → -25, radius 9→20 km. Spearman score vs ratings 0.37; price is the main mismatch until the budget is settled.
- Tim did not know what "18-55 mm" means: explain jargon in listings in plain Dutch.

### 2026-12-03 — Tim's own camera research
- Tim read up: APS-C needed; liked Sony ZV-E10 II, Canon EOS R50 (+ Sigma lens), Sony A7S III; owns/considers a Tamron lens. Wants a cheap entry model now that can grow (lenses, better audio).
- Price check (retailer refurbished/used, undated): ZV-E10 ~€430–770, R50 ~€650–760, A7S III ~£1,850+ used. All far above the €80 in the wishlist; asked Tim for a real maximum.
- Action: `aps_c_sensor` (+8) added to the camera search; research noted in `knowledge/deal_wishlist.json`.

### 2026-12-03 — Camera budget set to €200
- Tim: maximum €200. The Tamron lens is probably for the Sony A7S III (Sony E-mount); not sure, and unclear whether he owns it.
- Re-ranked training set: Tim's 5s now mostly in the top 6; the 600D vlog kit (rated 3) ranks first because the external mic and extra lens add points. Watch whether real listings show the same.

### 2026-12-03 — Marktplaats terms read (for self-searching)
- Tim wants the deal scout to search by itself (Marktplaats, or the wider web). He does not own the Tamron lens.
- Terms (help.marktplaats.nl/s/article/gebruiksvoorwaarden, valid from 22 Jul 2026): 7.1 content may not be copied/reproduced/published, except personal use up to 100 listings or links; 7.2 no collecting sellers' personal data; 7.3 database right: no extracting a substantial part. No explicit ban on reading pages automatically. robots.txt disallows `/search?q=` and the `/lrp/api/search` endpoints.
- Lesson: the terms page only renders with JavaScript; WebFetch returns an empty shell, the built-in browser works.
- Proposal to Tim (needs OK): small, personal searches only (≤ 20 listings per run, nothing published, no seller data, local output), plus used-camera shops.

### 2026-12-02 — Deal scout searches by itself (plan approved)
- Marktplaats search pages carry the listings as JSON in the page (`__NEXT_DATA__`), so no browser is needed. The site ignores a postcode in the URL; distance is computed from each listing's coordinates.
- Action: `tools/marktplaats_search.py` (category path `/l/.../q/<term>/`, never `/search?q=`, 2 s pause, max 3 pages per term, max 20 listings kept, seller info dropped while parsing, reserved items skipped); `deal_score` uses coordinates and supports `seller_type: shop` (fixed 5 distance points, never excluded); `knowledge/deal_sources.md` with search terms and shops; agent got WebSearch/WebFetch for shops only.
- First run: 8 terms, 16 pages, 20 listings within 20 km. Many listings are "bieden" without a price (`FAST_BID`).
- Scout found a seller's phone number in a description snippet: `tools/marktplaats_search.py` now redacts phone numbers and e-mails while parsing (test added); the raw file was cleaned.
- Agent definitions load at session start: the scout still ran with the old rules and without WebSearch/WebFetch, so shops were skipped. Works from the next session.
- A body without a lens (700D, €189) ranked first again; the output warns, Tim's ratings decide whether `lens_included` needs more weight.

### 2026-12-03 — Tim has a free Fujifilm X-E2 with lenses
- Available to Tim for free: Fujifilm X-E2 with an 18-55 zoom, a ~32 mm prime ("standaardlens") and two wide-angle lenses. Scored with the tool: ~101, above every Marktplaats listing.
- Advice given: start with this kit; the camera search is no longer needed for now. The real gap is audio: the X-E2 has a 2.5 mm mic input (adapter needed).
- Proposed to Tim (not done): pause `camera_youtube`, possibly a new search for a microphone.
- Tim decided (2026-12-03): the Fujifilm X-E2 it is. `camera_youtube` paused (status in `knowledge/deal_wishlist.json`); the deal scout waits for a new search.

### 2026-12-03 — New deal search: microphone for the Fuji X-E2
- Tim: max €50, records a mix (talking, voice-over, ambient), varies position (in front of and behind the camera), mic may be visible but out of frame.
- X-E2 has a 2.5 mm stereo mic jack (Wikipedia, DPReview); most mics need a 3.5→2.5 mm adapter. Unknown whether it gives plug-in power, so `own_battery` gets points.
- Action: search `microphone_fuji` in `knowledge/deal_wishlist.json`; 12 fictional training listings logged (`output/marketplace/microphone_training_2026-12-03.md`).
- Microphone ratings (2026-12-03): VideoMicro 3, VideoMic GO II 3, BY-MM1 3 ("all look the same, 3 for now"), BY-M1 lavalier 1, BY-WM3T2 without receiver 1, Fuji MIC-ST1 5, MKE 200 3, Comica 4 (own battery), old VideoMic without cable 2, Zoom H1n 4. No number yet for Deity D3 Pro and Hollyland Lark M1 ("die wil ik niet"): asked, not inferred.
- Tim does not want any mic on his clothes: lavaliers are now excluded via `excluded_product_types` (new in `deal_score`). He did not know what "richtmicrofoon" or a windscreen does: explain in plain words before asking for ratings.
- Tim rated while someone was talking to him; one rating (MKE 200: "3 … 3 A4") was taken as 3.
- Ratings updated 2026-12-02: VideoMicro, VideoMic GO II, BY-MM1 → 4; Hollyland → 1. Deity D3 Pro still without a number.
- First real microphone run: Marktplaats category `/l/muziek-en-instrumenten/microfoons` (set per search via `marketplace_category`); 14 listings within 20 km, top 4 are VideoMicro/VideoMic GO (no battery). Rode says these need plug-in power from the camera and that adapters may not pass it; whether the X-E2 supplies it is unconfirmed. Safest pick: a mic with its own battery (Sennheiser MKE 400, Haarlem).

### 2026-12-02 — Running coach: intake and research
- Situation: Tim wants a running coach that writes a fully detailed session at 07:00 on each run day and tracks progress. Goal: fit and injury-free, faster on 10 km and marathon; no race planned.
- Lesson: the official Strava connector needs a paid Strava subscription; Garmin has no official connector. Free route chosen: one-time Strava data export + one feedback line per run. Health data (heart rate, times, weekly volume) stays in `knowledge/private_*`, never in git or LESSONS.
- Action: `knowledge/running_principles.md` (sourced principles + planner rules); Tim's running profile and Strava export stored locally only. Agent, tool and scheduled task not built yet: waiting for Tim's go.

### 2026-12-02 — Running coach built
- Situation: Tim approved building the running coach and chose to keep Garmin's default HR zones.
- Lesson: on a first trial run (Friday easy session) the HR cap made the VDOT easy pace unrealistic; Tim runs much slower at zone-2 HR. Easy sessions now show "op hartslag, niet sneller dan …" instead of a fixed pace. Keep health numbers out of LESSONS (classifier blocked an earlier entry).
- Action: `running-session-planner` agent, `tools/running.py` (VDOT paces, Garmin-rounded zones, 30-day spike limit, weekly km, easy-week check, plan/actual log) + 14 tests, scheduled task `running-session-morning` (Sun/Mon/Wed/Fri 07:00, Auto mode).

### 2026-12-04 — Friday run (automated)
- **Vacancies:** 9 candidates (5 opened), 5 ranked, 4 of them verified; top score 60 (traineeship Red een Kind, deadline 10 Dec, requires a Christian faith background: Tim must say whether that fits). LinkedIn leads: none open. ~49 web calls (limit ~45).
- **Events:** 8 candidates, 5 ranked, all in Amsterdam, no sport-sector event; top score 55 (Doughnut Economics workshop, 17 Dec, but freelancers are waitlisted). No event yet in December. Jong VSG (8 Jan, rated 4) still `proposed`.
- Improvement proposals (not implemented, need Tim's OK):
  1. Job sources: add `https://goededoelennederland.nl/vacatures` (supplied 3 of the top 5) and replace the Zaanstad, Noord-Holland and Upfront landing pages with their direct list pages.
  2. Job scoring: unverified vacancies lose no points for unknown requirements (Tilburg tied for second on its title alone); give them a small penalty.
  3. Event scoring: add a field for whether Tim can actually get in, so a waitlisted event does not rank first.

### 2026-12-04 — LinkedIn "Vacancy Friday" post from Tim
- Tim sent a screenshot of an alumni post with 14 vacancies; added to `logs/job_leads.md` and processed the same day as a separate list (numbers 6-10, so the morning's 1-5 stayed stable). 8 leads read or seen on the employer's site, 6 not found outside LinkedIn (score 13, says little).
- Top: Cruyff Courts project coordinator (65, but UK-based), Sport-Z programme coordinator (46), POS national coordinator (36, Halfweg: best realistic match).
- Scoring gap: 3 and 10+ years of required experience get the same penalty, so ASICS field sales (10+ years) ranked third. Proposal, needs Tim's OK.
- Source correction: the Cruyff Foundation does have a vacancy page (`https://www.cruyff-foundation.org/en/about/the-team/vacancies/`); `knowledge/job_sources.md` says it does not. Not edited yet.

### 2026-12-04 — Tim's ratings for vacancies 1-10 and the events
- Vacancies: Red een Kind 2 (pre-master clash, faith requirement, Zwolle), UEFA hospitality 3.5 (logged 3; EURO 2028 is cool), Gemeente Tilburg 1 (far, a municipality feels "burgerlijk"), Spierfonds 3 (likes the organisation, lacks experience), Wake Up Your Mind job 3 / place 2, Cruyff UK coordinator job 4 / overall 2 (not moving for 2 days a week), Sport-Z 2, ASICS field sales 1 now / 5 later. POS selected for a letter. No number yet for POS and Cruyff fundraising.
- For UEFA (4) and ASICS (5) the organisation rating Tim gave earlier was reused, so a low role rating does not teach that the organisation is weak.
- Events: Xmas party 3 (might go), Dutch Job Market 2, Founders Running Club 4. Doughnut workshop: plans to sign up, no number. Serve the City: would not do it, no number. Jong VSG: not going.
- Pattern: policy work appeals at a "cool" organisation, not at an ordinary municipality (nuance on the earlier policy ratings). Distance decides for small part-time jobs.
- Letter writer keeps writing "poule" where "pool" is meant (also in the Happy2Move and Visma letters); fixed by the manager in the POS letter.

### 2026-12-04 — POS letter approved, first Dutch CV in Canva
- Tim approved the POS letter without changes and sends it himself; Word file made.
- He asked for "the CV that fits best": built a Dutch version in a copy of his Canva CV (`DAHcw33B-Vo`, "Tim Aarts CV - POS (Nederlands)"), because vacancy and letter are Dutch. This also gives him a Dutch CV in Canva for the first time. Original untouched; draft waits for his approval before saving and PDF export.
- Lesson: Dutch text runs longer; the first draft overlapped in two places (profile, Sint Jacob). Check the preview after every edit round.

### 2026-12-04 — POS application sent; Tim asks about full automation
- Tim sent the POS letter and Dutch CV himself on 4 Dec. Outcome pending.
- He wonders whether the whole application process can be automated. Max's advice: automate everything up to one ready-to-send package; keep choosing and sending with Tim. Nothing built, needs a plan and his approval.
- Tim: "nu niet" (4 Dec). Do not propose it again unless he brings it up.

### 2026-12-04 — Idea: running coach as a website for others
- Situation: Tim wants others to use the running coach: upload history, set runs per week, get a session that adapts to missed runs. Only feasibility checked and concept questions asked; nothing built.
- Lesson: Strava's API policy (1 June 2026, section 5.3) forbids using API data to operate an AI application, even with user consent. A user may export their own data, but whether a third-party AI service may process that file is not settled (Strava's general terms not read). Press reports say Garmin's business API is closed to new applicants.
- Action: waiting for Tim's answers before making a plan.
- Tim's answers (4 Dec): about 5 first users; the value is the loop "look in the morning, run, report back, next session adapts", tuned to the person; optional goals such as a marathon; after a long break the coach welcomes people back and restarts gently; free for users and for Tim; aim is many visitors.
- Tim assumed it costs nothing because his own coach costs nothing extra. His coach runs on his Claude subscription; AI on a public site would be billed separately. Say this up front.
- Follow-up (4 Dec): Tim wants people to start by uploading their full Strava export, and asked whether they could run the agent themselves. Export is website-only and can take hours, so manual start must work too; column names follow the user's language. Strava's general terms neither allow nor forbid uploading your own export elsewhere: read the file on the visitor's own device. A Claude skill (zip) works on free Claude accounts; whether AI inside a shared Claude page works for outside visitors is unclear in the help pages. Run days confirmed: Mon/Wed/Fri/Sun.

### 2026-12-04 — Running coach website built (local test version)
- Situation: Tim approved a website without AI plus a downloadable Claude package. Built in `coach_site/`, tested with his own Strava export; not online.
- Lesson: simulate months of training, not one session: the first version let weekly volume shrink slowly, which no single-session test showed.
- Lesson: Tim's own coach had no distance limit after 30+ days without running; fixed in `tools/running.py` with the same return rules.
- Rules exist twice (Python for Tim, JavaScript for the site): change both together.
- On an iPhone, data in a home screen app is separate from Safari, so the site asks people to add it to the home screen first.

### 2026-12-04 — "Laatste loopjes" showed the oldest runs (found by Tim)
- Situation: right after setup the coach site listed Tim's first runs ever; a 4-second accidental run was in there too.
- Lesson: the Strava file is not sorted by date, and my own test had logged a run first, which hid it. Test every screen directly after setup as well.
- Action: the import now sorts by date and skips accidental starts; runs from another year show the year.

### 2026-12-04 — Visit counter for the coach site (GoatCounter)
- Tim wants to see whether people use the site. Built in `coach_site/counter.js`, off until `goatcounter_code` is set in `coach_site/config.json`; Tim creates the account himself.
- It sends only the opened screen and the referring site, only over https (so local previews never count). The privacy line on the site appears together with the counter.

### 2026-12-04 — Strength coach: interview, research and save point
- Save point requested by Tim: git tag `loopcoach-v1` = running coach only. If he dislikes the strength part, restore `coach_site/`, `tools/coach_site_build.py` and `tests/test_coach_site.py` from that tag and continue with running only.
- Interview: everything must be research-based (he trusts studies over his own routine). Goals: strength, muscle growth, supporting cardio, staying fit. Start: current schedule with weights, sessions per week, time per session. After a session: only the weights actually used. First testers train in a regular gym.
- Evidence base: `knowledge/strength_principles.md`. Approved and built, see below.

### 2026-12-04 — Strength coach built
- Tim's rule for logging: as easy as possible. Everything is filled in beforehand; one tap on "Alles gedaan" saves it, and only differences are changed. Apply this to every form we make.
- Lesson: simulating half a year showed impossible progress (shoulder press 16 → 44 kg), too few sets in short weeks, and people who never got a normal leg session because of their running days. All three are now fixed and tested.
- Tim's feedback: exercise names in English (leg press, chest press), because that is how people know them from the gym; let people enter as many exercises as they do, and build the plan from those. Now 100 exercises with search (`coach_site/exercises.js`); the coach adds one only for a movement someone does not train or when time is left.
- Tim saw 4 leg exercises out of 7 on a full body day: ties went to the top of the exercise list, which starts with legs. Now a full body day has at most three leg exercises (half of a long session). Test with a real person's list, not only a tidy example.
- Tim (certified trainer) questioned a heavy squat and deadlift on the same day. Approved: alternate them, each with a lighter exercise for the other side of the leg. When a rule is my own choice and not research, say so.
- "Beweegcoach" is a working title, because "Loopcoach" no longer covers both; Tim has not chosen a name yet.

### 2026-12-04 — Privacy page for the coach site
- `coach_site/privacy-view.js`. The contact address appears once `contact_email` is set in `coach_site/config.json`; Tim still has to choose one (never use his private address without asking). Recheck the text when hosting is chosen or the counter is switched on.

### 2026-12-04 — Running rules checked against research
- Tim asked whether running is as well researched as strength, with nothing guessed. It was not: 11 studies versus about 20. `knowledge/running_principles.md` is now rebuilt from PubMed abstracts, with every own choice marked as such.
- Lesson: researching the rules was not enough; measuring what the engine prescribes showed the marathon build-up stops at 14 km and intervals are too short. Always compare output with the evidence, not only the rules. Tim approved the six changes; they are in `coach_site/engine.js` and in `tools/running.py` + his own planner. A test keeps both equal: change them together.

### 2026-12-04 — Site ignored Tim's own long run
- Tim saw a 9.5 km "longest run of the week" on Sunday after running 12 km on Monday. The site always chose Sunday and an even share of the week. It now learns the long and hard day from someone's runs and builds on their own long run.
- The browser kept showing old files after updates. Local preview now runs through `tools/coach_site_serve.py` (no caching). Lesson: test a change with Tim's real data before saying it is done, not only with made-up runners.
- A link Tim clicks opens his own browser, which has no data: he then sees the welcome page instead of his plan. After a data change in the app's browser, save it with a POST to `/overzetten` and give him `http://localhost:8765/overzetten` (once per browser, local only).

### 2026-12-04 — Claude Pro: VAT differs per invoice
- The November invoice had reverse-charged VAT; the December invoice (3 Dec) charges 21% VAT directly (€ 21,78 total). Booked as one expense, no separate VAT line.
- Lesson: read the VAT line of every invoice instead of copying last month; otherwise VAT is booked twice.

### 2026-12-04 — Opening screen for the coach site
- Tim's brief: an opening screen with the moving rings of the T.A Vitality site and the name "Move Coach / Movement Coach", then running or strength, then the form, then the rest. Built in `coach_site/opening.js` (same ring timing as `site/index.template.html`); the choice screen reuses the rings (left running, right strength, overlap both).
- Returning visitors go straight to today's training; `#welkom` always shows the opening. The name is Movement Coach (Tim, 2026-12-04). Storage keys stay `loopcoach`, or people lose their data.
- Check motion in a tab in front: a background tab skips transitions and shows old frames.

### 2026-12-04 — One exercise per movement on full body days
- Tim: flat and incline dumbbell press in one full body session is not useful. Full body days now have one press and one row; similar exercises take turns, and free time goes to a body part that had no turn yet. Upper body days may still have two.

### 2026-12-04 — Seven exercises in an hour is not realistic
- Tim tested as a new user: 7 exercises in 60 minutes cannot be done. The time estimate counted 1 minute per exercise for walking, setting up and warm-up sets; now 3. An hour holds about 5 exercises (6 for runners with 2 sets).
- He gave his own session as an example only, not as a rule: supersets stay limited to short sessions until he decides.
- At most one exercise per 10 minutes (own estimate). A commit went out with a failing test because the commands were chained with `;`: commit only with `&&` after pytest.

### 2026-12-05 — Tim's full body rules and focus on the two coaches
- Deadlift days: one pull (forearms); leg curl days: two pulls. Supersets only as a suggestion, never planned. One core exercise per session.
- Returning visitors see the opening too. The Claude package is archived as a concept: the focus is the running and strength coach. No contact address on the privacy page while it is a concept.
- A new browser pane started with empty storage on localhost: Tim's copied data was gone there, so check with his real data in his own Chrome.

### 2026-12-05 — Muscle groups, not exercises
- Tim: someone's list of exercises is a menu, not a to-do list. The strength coach now fills time by the muscle group furthest behind (sets counted per muscle) and keeps one exercise per movement for six weeks, instead of giving every exercise its turn.
- Tim's examples (chest with abs as a superset) are illustrations, not rules: research decides, Tim checks.

### 2026-12-05 — Test link for a new visitor
- `http://127.0.0.1:8765/nieuw` clears the test address and opens the site as a new visitor sees it. It refuses on localhost, where Tim's real data lives.

### 2026-12-05 — Phone mode for the local coach site
- Preview `loopcoach-phone` (`--phone`) serves the site to the home wifi for testing on a phone; switch back to `loopcoach` afterwards. Copying Tim's data (`/overzetten`) only works from this Mac itself, checked by the connecting address, not only the Host header.

### 2026-12-05 — Movement Coach online for testers
- Approved by Tim: public repository `Tim-Aarts03/movement-coach` with only the built site, on GitHub Pages. Publish a new version only after Tim's OK (`.venv/bin/python -m tools.coach_site_publish`). The privacy page names GitHub as host.

### 2026-12-05 — Rules for the monthly personal cashflow (agent planned)
- Tim wants an agent that updates his own cashflow Excel each month from his ING statements (he used to do this by hand).
- Leave out transfers to his own savings account.
- Health insurance: premium out and reimbursement/allowance in cancel each other out, so leave both out. If they differ (usually €1–2), book only the difference as income or expense.
- Salary from Bilboa goes in the month it is for ("Salary for October", paid 2 Nov → October row). Tim gives the 'Bezittingen' balances himself; Tim works with the copy in `knowledge/`, not the original.
- Tim's workbook has 5 charts: openpyxl drops them on save, so `tools/cashflow_xlsx.py` patches the XML. Empty cells can carry a stray date style: take the number format from the row above.
- Tim saw empty expense cells after the first cashflow write: formulas without a stored result show blank in viewers that do not calculate. The tool now stores every formula's result itself (checked: 107/107 equal to Excel's own values). Check a workbook write with `load_workbook(data_only=True)`, not only the formulas.

### 2026-12-05 — Invest sheet (imaginary portfolio) filled automatically
- Tim's portfolio uses mixed currencies on purpose. Listings were found by matching his own past prices (median diff 0.0–1.4%): MC.PA, ASML.AS, TSLA, NVDA, UNA.AS, PEP, NNN1.F, NVO, ADB.DE, MELI, SMSD.IL (Samsung preferred GDR, USD), PLTR, QUBT, VUSA.AS (S&P). Stooq has a bot check: not used.
- Tim fixed the dates: second 15-08 row is 15-09, the empty row is 15-10. Scheduled task `invest-portfolio-16th` fills each 15th on the 16th; columns AJ:AM are his real holdings, never touched.
- Table column names and formulas in the XML are escaped (`S&amp;P`), and openpyxl writes `t="n"`: both handled in `cashflow_xlsx`.
