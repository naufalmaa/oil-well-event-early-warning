# 0005. Event-level metric definitions

- **Status:** Accepted
- **Date:** 2026-12-10
- **Deciders:** Naufal (author), mentor review
- **Related:** [0002 split by well](0002-split-by-well-real-only-test.md), [problem framing](../01-problem-framing.md), [data card](../data-card.md)

## Context

The headline metrics were agreed in the problem framing: event recall, median lead time
(first alert → start of steady state), recall@lead ≥ H for H = 1, 5, 15, 30, 60 minutes, and
false alarms per well-day. The EDA showed that the first version of `evaluation/events.py`
handled four situations badly:

1. **Many event instances never reach steady state** (event 9: 95%, event 7: 86%, event 2: 50%).
   Their lead time is undefined, but the old code counted them as failures in recall@lead.
   That penalised the model for how the data was cut, not for what it did.
2. **Some event instances carry no event label at all** (43 of 57 event-9 instances). The old
   code skipped them silently, so nobody would notice they were missing from the score.
3. **Events are very imbalanced** (event 4 is 65% of event instances) and **the test set is thin**
   (events 1, 3 and 7 have one test instance each). A single pooled recall hides both facts.
4. **Consecutive instances of a well overlap by about one hour**, and that hour is unlabelled.
   Counting alerts and minutes there would count the same real minute twice.

## Decision

1. **Event recall** is computed on event instances that have at least one event label
   (transient or steady). An event counts as detected if an alert fires at or after the
   first abnormal minute.
2. **Lead time and recall@lead** are computed only on transient-type events (not 3 or 4)
   **that reach steady state**. A missed event still counts as a failure. An event without a
   steady state is left out of recall@lead and reported as "detected during transient: yes/no".
3. **Detection delay** (first alert − event start) is used for events 3 and 4, which have no
   transient.
4. **Instances without any event label** are counted in `n_unlabeled_event_instances` and not scored.
5. We report **pooled** recall and **macro** recall (the mean of per-event recalls).
6. Each per-event row reports `n`, `n_wells` and `n_with_steady`, and is flagged
   `low_confidence` when `n < 5`.
7. **False alarms per well-day** use labelled normal minutes only (`event == 0` and `label == 0`),
   both for the alert count and for the number of days.
8. Confidence intervals stay as decided in ADR 0002: 95% bootstrap, resampling wells.

Implemented in `src/oil_well_event_early_warning/evaluation/events.py`, with tests in
`tests/test_events.py` (`test_no_steady_state_is_excluded_from_recall_at_lead`,
`test_unlabeled_event_instance_is_counted_not_scored`, `test_macro_recall_is_mean_over_events`,
`test_false_alarms_ignore_unlabelled_overlap_minutes`).

## Consequences

**Good**
- recall@lead measures what it claims to: how early we warn before a fully developed event.
- Nothing disappears silently; every exclusion has a counter in `metrics.json`.
- Readers can see at a glance which per-event numbers are too thin to trust.

**Costs**
- recall@lead has a smaller denominator (mostly events 1, 2, 5, 6 and 8), so its CI is wider.
- Event 9 is mostly reported as "detected during transient", not as lead time.
- Two recall numbers (pooled and macro) need one sentence of explanation in the README.

## Alternatives considered

| Option | Why not |
|---|---|
| Keep counting no-steady-state events as failures | Mixes a data artefact into a model metric. |
| Use the end of the instance as a stand-in for steady state | Invents a time the experts never labelled. |
| Score per minute (precision/recall over rows) | Long events dominate; operators act on events, not minutes ([Tatbul et al., 2018](https://arxiv.org/abs/1803.03639)). |
