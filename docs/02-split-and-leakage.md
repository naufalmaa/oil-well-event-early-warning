# 4 · Split strategy & leakage audit

> Decided **before** feature engineering. The split decides whether every later number is honest.

## Split

- **Strategy:** group split by well, real instances only ([ADR 0002](decisions/0002-split-by-well-real-only-test.md)).
- **Why:** instances from the same well share a fingerprint (calibration, operating regime, which sensors exist). A random split lets the model memorise wells and makes the scores look better than they will be on a new well. Splitting by well tests exactly the situation we deploy into: a well the model has never seen.
- **How:** 30% of wells go to test (seed 42). Rare events are placed first, so every event found in two or more wells has at least one test well. The split lives in `configs/split.yaml` and is frozen.
- **Model selection** happens inside the train wells with `GroupKFold` by well. The test wells are used once per approach.

| Set | Period | Wells | Instances | Rows (seconds) | Normal data |
|---|---|---|---|---|---|
| Train | Aug 2011 → Jun 2021 | 28 | 749 | 25.7 M (≈ 298 well-days) | ≈ 102 well-days from 5 wells |
| Test | Jan 2014 → Sep 2023 | 12 | 370 | 7.1 M (≈ 83 well-days) | ≈ 39 well-days from 4 wells |

Instances per event (wells in brackets):

| Event | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|---|---|---|
| Train | 430 (5) | 3 (2) | 19 (5) | 31 (1) | 171 (3) | 7 (2) | 3 (1) | 35 (5) | 12 (7) | 38 (10) |
| Test | 164 (4) | 1 (1) | 3 (2) | 1 (1) | 172 (4) | 4 (1) | 3 (1) | 1 (1) | 2 (2) | 19 (5) |

Every event has at least one test instance, but events 1, 3 and 7 have only one, so their test recall can only be 0% or 100% ([ADR 0005](decisions/0005-event-metric-definitions.md) flags them *low confidence*). The periods overlap in calendar time. That is fine here, because leakage in this problem travels through the well, not through the calendar.

## Feature availability at prediction time

| Feature | Source column(s) | Available at minute t? | Notes |
|---|---|---|---|
| Minute mean / std / last | sensor at 1 Hz | ✅ | Computed from seconds inside minute t only. |
| Rolling mean / std (5, 15, 60 min) | minute means | ✅ | `shift(1)` before `rolling`, so only minutes ≤ t−1. |
| z-score vs last 60 min, slope over 15 min | minute means | ✅ | Uses minute t and the past only. |
| `class` / `y` | label | ❌ | Target only, never a feature. |
| Which sensors are alive (missing indicators) | all sensors | ⚠️ | Leaks how the dataset was curated (data card, issue #3). Not used. |

## Leakage checklist

- [x] No well in both train and test (`tests/test_leakage.py::test_no_well_in_both_sides`)
- [x] Test contains real wells only (`test_only_real_wells_in_test`)
- [x] Minute features use only the past and present (`test_minute_features_use_only_past_and_present`)
- [ ] Rolling features use only the past (`tests/test_features.py`, Week 2)
- [ ] Scalers, imputers and thresholds fitted on train wells only (Week 2)
- [x] Label is not derivable from a feature (`class` and `state` are not features)
- [x] Overlapping instances checked: consecutive instances of a well overlap by ≈ 1 h, always inside the same well, so the overlap never crosses train/test. Unlabelled overlap minutes are never scored (ADR 0005)

## References

- Kaufman, Rosset & Perlich (2012), *Leakage in Data Mining*: https://doi.org/10.1145/2382577.2382579
- Roberts et al. (2017), *Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure*: https://doi.org/10.1111/ecog.02881
- scikit-learn, cross-validation with groups: https://scikit-learn.org/stable/modules/cross_validation.html#group-k-fold
