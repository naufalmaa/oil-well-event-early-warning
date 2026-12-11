# 0004. Baseline: trailing z-score on P-TPT, T-TPT, P-ANULAR

- **Status:** Accepted
- **Date:** 2026-12-11
- **Deciders:** Naufal (author), mentor review
- **Related:** [0003 alert rule](0003-alert-rule-persistence-cooldown.md), [0005 metric definitions](0005-event-metric-definitions.md), [data card](../data-card.md)

## Context

A model only means something if it beats a simple rule at the same alarm budget. The simplest
rule a production engineer would accept is "this sensor moved much more than usual compared
with its own recent past". It needs no training labels and works on unseen wells, because each
well is compared with itself.

From the EDA (data card issues #2 and #11): P-PDG has values in 73% of instances but moves in only
16% (8% of normal ones), so it cannot serve as a baseline input. The sensors that are alive most
often are T-TPT (90%), P-TPT (82%) and P-ANULAR (82%).

## Decision

1. **Score.** For each instance and each variable in `[P-TPT, T-TPT, P-ANULAR]`:
   `z_t = (x_t − mean(x_{t−60..t−1})) / std(x_{t−60..t−1})`, using minute means.
   `shift(1)` before `rolling(60)` keeps minute t out of its own reference window.
   The score is the largest |z| over the variables that are alive in that instance.
2. **Std floor.** The std is floored at 1% of the absolute trailing mean, so a sensor that is
   almost flat cannot produce huge z-values from tiny changes.
3. **Threshold k** is chosen on **train wells only**: the smallest k on the grid that keeps false
   alarms ≤ 0.1 per well-day after the alert rule. It is then frozen and applied once to test.
   If no k on the grid meets the budget, the run prints a warning and the result is reported as
   "budget not met".
4. Results are written to `reports/metrics.json["baseline"]`.

## Results (test wells, frozen k)

> Fill in after re-running `make baseline` with the std floor and wider grid.

| Metric | Value |
|---|---|
| k | 3 |
| Train false alarms / well-day | 0.08 (budget 0.1) |
| Event recall, pooled (95% CI) | 5.9 % (1.5–23) |
| Macro recall | 25 % |
| Median lead time, min (95% CI) | 32 (13–9974) |
| recall@lead 15 / 30 | 31 % |
| Test false alarms / well-day | 0.0 |

## Consequences

- The baseline is label-free and transparent, a fair bar for the ML models.
- It reacts to sudden changes. Slow drifts (event 7 scaling, event 8 hydrate) grow inside the
  60-minute window and are expected to be missed. That is a known weakness, not a bug.
- Oscillating events (3 severe slugging, 4 flow instability) raise the trailing std, so the z-score
  shrinks while the event is going on. Detection delay is expected to be long.

## Alternatives considered

| Option | Why not (for now) |
|---|---|
| Fixed limits per sensor | Levels differ a lot between wells; would need per-well tuning. |
| Robust z (median / MAD) | Good candidate for an ablation in Week 2; keep the classic version as the reference. |
| CUSUM / EWMA control charts | Better for slow drifts; a possible second baseline later ([Page, 1954](https://doi.org/10.1093/biomet/41.1-2.100)). |
