# Running principles — evidence base for the running agents

Researched 2026-12-02. The running agents base every training decision on these
principles and on `knowledge/private_running_profile.md`. Nothing else: no
invented rules. Evidence strength: **strong** (several studies/reviews),
**moderate** (one good study or consistent reviews), **coaching** (expert practice,
little research). All pace and load numbers are calculated in Python
(`tools/running.py`), never estimated by the agent.

Tim's goal sets the priority: 1) stay fit and injury-free, 2) get faster on 10 km
and marathon. When principles conflict, injury prevention wins.

## 1. Intensity distribution: mostly easy, a little hard (moderate)
- Most running should be easy (HR zone 1–2); a small part hard (zone 4–5); little in
  between. Polarized (~80% easy / ~5% moderate / ~15% hard) and pyramidal
  (~70/20/10) both beat lots of "medium-hard" running. Polarized is slightly better
  for VO2max; the performance advantage over pyramidal is not consistent.
- A 16-week RCT in 120 recreational marathon runners favoured polarized for marathon
  time; novices did slightly better on pyramidal (single study).
- **Rule for the planner:** per week ≥ 75% of running time in zone 1–2; at most one
  hard run (Wednesday). Easy days are truly easy: by HR, not by pace.

Sources: [Rosenblat et al. 2024 meta-analysis, Sports Med](https://link.springer.com/content/pdf/10.1007/s40279-024-02034-z.pdf) ·
[Muñoz et al. 2014, recreational runners 10 km](https://pubmed.ncbi.nlm.nih.gov/23752040/) ·
[Filipas et al. 2022, 16 wk pyramidal vs polarized](https://pubmed.ncbi.nlm.nih.gov/34792817/) ·
[Recreational marathon RCT (PMC)](https://pmc.ncbi.nlm.nih.gov/articles/PMC12644540)

## 2. Load progression: watch the single longest run (moderate)
- The "10% per week" rule is not supported by research: injury rates were similar with
  10% and 50% weekly increases.
- A large cohort (~5,200 runners, 18 months) found injury risk rises when **one session
  is more than 10% longer than the longest run of the last 30 days**. Weekly changes
  and acute:chronic ratios showed no clear link.
- **Rule for the planner:** a run may be at most 10% longer than Tim's longest run in
  the past 30 days. Weekly volume grows gradually (guideline, not a hard limit: ≤ ~10%
  per week), with an easier week after every 3 build weeks (coaching).

Sources: [Single-session spike study, BJSM (PMC)](https://pmc.ncbi.nlm.nih.gov/articles/PMC12421110) ·
[JAMA summary](https://jamanetwork.com/journals/jama/fullarticle/2837357) ·
[Review on training load and injury (PMC)](https://pmc.ncbi.nlm.nih.gov/articles/PMC9528699) ·
[Outside: myth of the 10 percent rule](https://www.outsideonline.com/health/running/training-advice/running-101/myth-of-the-10-percent-rule/?scope=anon)

## 3. Training paces from a recent race (coaching, widely used)
- Daniels' VDOT system converts a race result into five paces: Easy (E), Marathon (M),
  Threshold (T), Interval (I), Repetition (R).
  - **E:** aerobic base, recovery. **M:** marathon-specific. **T:** "comfortably hard",
    raises the pace you can hold (~1 hour race pace). **I:** hard, ~pace you could race
    for 10–15 min, raises VO2max. **R:** short, fast, relaxed form; speed and economy.
- Interval running in one session: max 8% of weekly volume and max 10 km.
- **Rule for the planner:** paces come from `tools/running.py` using Tim's most recent
  race result (in the private profile) and are updated when a new race or time-trial result
  arrives. Easy runs are steered by HR zone, quality runs by pace.

Sources: [VDOT O2 training definitions](https://vdoto2.com/LearnMore/TrainingDefinitions) ·
[Daniels on paces (Active)](https://www.active.com/triathlon/Articles/Proper_training_pace.htm)

## 4. Faster on 10 km and marathon (coaching + moderate)
- 10 km: alternate I sessions (e.g. 5×1000 m at I pace, 2–3 min jog) and T sessions
  (e.g. 3×10 min at T pace, 2 min jog) on the hard day. VO2max responds best to the
  polarized model (section 1).
- Marathon: the long run is the key session. Guideline: long run ≈ 25–30% of weekly
  volume and at most ~2.5–3 hours; longer adds little and raises injury risk. Without a
  marathon planned, keep the long run easy with occasionally a few km at M pace.

Sources: [Daniels via Outside, long run](https://www.outsideonline.com/health/running/training-advice/running-101/mastering-the-long-run/?scope=anon) ·
[Strength Running, long run vs weekly mileage](https://strengthrunning.com/2016/02/how-long-should-my-long-run-be-relative-to-my-weekly-mileage/) ·
[University of Utah Health, long run](https://healthcare.utah.edu/healthfeed/2023/02/how-train-long-run)

## 5. Running combined with strength training (moderate)
- Combining strength and endurance training works for recreational runners and improves
  performance and body composition. The "interference effect" (smaller strength gains)
  shows mainly in trained people and when both are done in the same session; a gap of
  6–24 h reduces it.
- After hard strength work (to failure), 24–48 h of easier activity is advised
  (coaching). No studies found on training to failure specifically.
- **Rule for the planner:** a hard run the day after strength work to failure starts
  with a longer warm-up; when Tim reports heavy legs, swap to a T session or easy run
  instead of pushing intervals. A run the day after failure work otherwise stays easy.
  Gym days are in the private profile.

Sources: [Concurrent training review 2014](https://pubmed.ncbi.nlm.nih.gov/24728927/) ·
[Concurrent training meta-analysis, Sports Med 2021](https://link.springer.com/article/10.1007/s40279-021-01426-9) ·
[Optimizing concurrent training (PMC)](https://pmc.ncbi.nlm.nih.gov/articles/PMC11688070/) ·
[TrainingPeaks: risks of concurrent training](https://trainingpeaks.com/blog/risks-of-concurrent-training/)

## 6. Warm-up and cool-down (moderate for performance, coaching for injuries)
- Dynamic warm-up (easy jog + drills such as A-skips, leg swings) improves running
  economy in recreational runners; static stretching belongs after the run.
- Before quality sessions: 10–15 min easy jog, drills, 4×20 s strides, start the hard
  part shortly after. Cool-down: 5–10 min easy jog.
- Evidence that warm-ups prevent running injuries is weak.

Sources: [Dynamic stretching and running economy (PMC)](https://pmc.ncbi.nlm.nih.gov/articles/PMC9583136)

## 7. Returning after a break (coaching)
- Fitness drops about 3% after 2 weeks and 7% after 4 weeks without running (VDOT table).
- **Rule for the planner:** from 10 days off, restart at half the pre-break distance, everything
  easy; 75% halfway through; rebuild for as long as the break lasted (10 days, the 75% step and the
  rebuild time are our own choice). After 4+ weeks off: 3 min running, 1 min walking for two weeks.

Sources: [VDOT adjustments for time off](https://news.vdoto2.com/2018/02/vdot-adjustments-time-off/) ·
[RunnersConnect, return to running](https://runnersconnect.net/return-to-running/) ·
[Marathon Handbook, return after time off](https://marathonhandbook.com/adjust-your-training-plan-after-time-off/)

## 8. Learning from Tim (system rule)
- After each run the planner compares plan vs actual (pace, HR, feel 1–5). Feel ≤ 2
  twice in a row, or HR clearly higher than usual at the same pace → next session
  easier. This is a safety rule, not research.
- The agent never gives medical advice. Pain that lasts more than a few days → advise
  Tim to see a physio or doctor and plan only easy runs or rest.
