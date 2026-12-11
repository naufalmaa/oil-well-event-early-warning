# 0003. Alert rule: persistence 3 min, cooldown 60 min, budget 0.1 false alarms per well-day

- **Status:** Accepted
- **Date:** 2026-12-11
- **Deciders:** Naufal (author), mentor review
- **Related:** [problem framing](../01-problem-framing.md), [0005 metric definitions](0005-event-metric-definitions.md)

## Context

Every approach (baseline and models) turns a per-minute score into alerts for a production
engineer on duty. A raw "score above threshold" fires on single noisy minutes and fires again
every minute while an event lasts. That floods the operator, and alarm floods are a known cause
of missed real alarms ([ANSI/ISA-18.2](https://www.isa.org/standards-and-publications/isa-standards/isa-18-standards);
[EEMUA 191](https://www.eemua.org/products/publications/digital/eemua-publication-191)).
EEMUA 191 treats about one alarm per 10 minutes per operator as manageable in steady operation.
One engineer watches many wells, so the budget per well has to be far lower.

## Decision

All approaches share one alert rule, implemented in `evaluation/events.py::apply_alert_rule`:

1. **Persistence = 3 minutes.** An alert fires only when the score has been above the threshold
   for 3 consecutive minutes. A single spike is ignored.
2. **Cooldown = 60 minutes.** After an alert, the same instance stays silent for 60 minutes.
   One developing event gives one alert, not one per minute.
3. **Alarm budget = 0.1 false alarms per well-day** (about one false alarm per well every 10 days),
   measured on labelled normal minutes of **train** wells. The threshold of each approach is the
   most sensitive one that stays within this budget.

The values live in `configs/default.yaml` under `alert:`.

## Consequences

- Approaches are compared at the same operating point, so recall differences are real differences.
- Persistence adds up to 3 minutes of delay, which is small next to the lead times we target (15–60 min).
- Cooldown can hide a second, separate event inside the same hour. That is rare in 3W instances.
- With 40 wells, 0.1 per well-day is about 4 false alarms a day for the whole field. That is the
  number to discuss with operators before any real use.

## Alternatives considered

| Option | Why not |
|---|---|
| No persistence (alert on any minute above threshold) | Single-minute noise dominates false alarms. |
| Longer persistence (10 min) | Costs lead time on fast events (event 6 transients are 9–41 min). |
| Budget per instance instead of per well-day | Instances have very different lengths (3 h to 79 h), so it is not comparable. |
| Pick the threshold for best F1 | Ignores what operators can handle; F1 has no notion of alarm load. |
