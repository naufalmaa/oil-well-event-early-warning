# Data card: 3W Dataset 2.0.0 (Petrobras)

Format inspired by *Datasheets for Datasets* (Gebru et al.): https://arxiv.org/abs/1803.09010
All numbers below are for the **real** instances we use (simulated and hand-drawn instances are excluded), computed in `notebooks/01-eda.ipynb`.

| Field | Value |
|---|---|
| Source | https://github.com/petrobras/3W |
| Licence | CC BY 4.0 (data), Apache 2.0 (toolkit) |
| Attribution | Petrobras, 3W Dataset 2.0.0 (Vargas et al., 2019, https://doi.org/10.1016/j.petrol.2019.106223) |
| Version / download date | 2.0.0 (`dataset.ini`), git commit `c86cc7c`, downloaded 23 Nov 2026 |
| What one file is | One **instance**: a continuous recording of one well, 1 row per second, labelled by Petrobras experts |
| Size (real only) | 1,119 instances from 40 wells · 32.9 M rows (seconds) ≈ 9,131 hours ≈ 380 well-days · 29 columns (27 sensors + `class` + `state`), plus a `timestamp` index |
| Instances per event | 0 (normal): 594 · 1: 4 · 2: 22 · 3: 32 · 4: 343 · 5: 11 · 6: 6 · 7: 36 · 8: 14 · 9: 57 |
| Time span | 30 Aug 2011 → 26 Sep 2023. Most instances are from 2014 (177) and 2017 (726). |
| Instance length (median) | Normal 6 h · events 2, 4, 6 ≈ 3 h · events 3, 5, 9 ≈ 6–9 h · event 1 ≈ 17 h · event 7 ≈ 46 h · event 8 ≈ 79 h |
| Sampling frequency | 1 Hz. No gaps > 1 s and no duplicated timestamps **inside** an instance. |
| Sensors | 27: pressures [Pa], temperatures [°C], flows [m³/s], choke openings [%], valve states (`ESTADO-*`) |
| Labels | `class`: 0 normal, 101–109 transient (the event is developing), 1–9 steady state (the event is fully developed); events 3 and 4 have no transient. `state`: operating status of the well (open, shut-in, …), not a label. |
| Split used | Group split by well (ADR 0002): 28 train wells (749 instances), 12 test wells (370 instances) |

## Known quality issues (from EDA)

| # | Issue | Evidence | How we handle it |
|---|---|---|---|
| 1 | **Events are very imbalanced.** | Event 4 is 343 of the 525 event instances (65%). Events 1 and 6 have only 4 and 6 instances. | Report macro recall (mean over events) next to pooled recall. |
| 2 | **"Present" does not mean "usable".** Many sensors have values but never move. | P-PDG is non-null in 73% of instances but alive in only 16% (8% of normal ones). QGL: 40% vs 13%. All `ESTADO-*`: alive in < 1%. | A sensor is *alive* if < 20% missing **and** < 99% frozen. P-PDG is dropped from the baseline. |
| 3 | **Sensor availability depends on the event.** | P-PDG alive in 97% of event-3 vs 8% of normal instances; QGL in 100% of event-8 vs 1% of normal. A tree that only sees which sensors are alive scores 0.58 balanced accuracy (GroupKFold, folds 0.50–0.76). | Shortcut risk. No missing-indicator features; check SHAP for availability-driven features. |
| 4 | **Normal data comes from only 9 wells.** | WELL-00001…00008 and 00019; 4 of them in test (≈ 39 well-days). | False alarms per well-day get wide CIs. |
| 5 | **Some event instances carry no event label.** | 43 of 57 event-9 instances contain only 0/NaN. | Counted and reported, not scored (ADR 0005). |
| 6 | **Many event instances never reach steady state.** | No steady state: event 9 = 95%, 7 = 86%, 2 = 50%, 5 = 36%, 8 = 14%. | Lead time is defined only where a steady state exists (ADR 0005). |
| 7 | **The first hour of every instance is unlabelled.** | Median 60 unlabelled minutes at the start of every event type; overall 17–34% of `class` is NaN. | Unlabelled minutes feed rolling features but are never scored. |
| 8 | **Consecutive instances of a well overlap by about 1 hour.** | 910 of 1,119 instances start ≈ 1 h before the previous one of the same well ends (median overlap 0.98 h), almost always within the same event folder (903 of 910). This is the unlabelled first hour of #7. | Never score the same minute twice: false alarms are counted on labelled normal minutes only (ADR 0005). Overlap never crosses train/test, because the split is by well. |
| 9 | **Events 3 and 4 have almost fixed lengths.** | Steady state: event 3 ≈ 297–300 min, event 4 ≈ 116–120 min. | These windows are curated, not natural durations. We do not interpret them as how long the event lasts. |
| 10 | **One well dominates.** | WELL-00002 holds 326 of 1,119 instances (29%), 112 of them event 4. | Bootstrap CIs resample wells, not instances. |
| 11 | **The test set is thin for some events.** | Test instances: events 1, 3, 7 = 1 each; event 8 = 2; events 2, 6 = 3. Event 4 = 172 of 370. | Per-event results with n < 5 are flagged *low confidence*. |
| 12 | **Some sensors are empty.** | P-MON-SDV-P, P-JUS-BS, QBS and PT-P are empty in every real instance; P-MON-CKGL, P-JUS-CKP and T-MON-CKP are alive in ≤ 1.3%. | Excluded from features. |

> How to read `frozen_*`: a sensor that is 100% NaN has `diff() == 0` False everywhere, so it looks "not frozen". Always read frozen together with missing. That is why *alive* uses both.

Most-alive sensors (share of instances): T-TPT 90% · P-TPT 82% · P-ANULAR 82% · P-MON-CKP 64% · P-JUS-CKGL 59% · T-JUS-CKP 50%. These are the feature candidates.

## What this data cannot support

- **Per-event conclusions for events 1, 3 and 7 on the test set.** Each has a single test instance, so its recall is either 0% or 100%.
- **Lead time ≥ 60 min for event 6.** No event-6 instance has a transient that long.
- **Lead time for most event-7 and event-9 instances**, because they never reach steady state. We can only say whether they were detected.
- **Claims about how long events 3 and 4 last**, because their windows were cut to fixed lengths.
- **Strong claims about the false-alarm rate on new wells**, because normal data comes from 9 wells (4 in test).
- **Anything that needs the empty sensors** listed in issue #12.
