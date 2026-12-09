import numpy as np
import pandas as pd

from oil_well_event_early_warning.evaluation.events import apply_alert_rule, summarize


def test_alert_rule_persistence_and_cooldown():
    above = pd.Series([1, 1, 1, 1, 0, 1, 1, 1] + [0] * 60 + [1, 1, 1], dtype=bool)
    alerts = apply_alert_rule(above, persistence=3, cooldown=60)
    assert alerts.sum() == 2  # 2nd burst is inside the cooldown
    assert alerts.iloc[2]  # fires on the 3rd consecutive minute


def _instance(iid, event, labels, alerts, well="W1"):
    n = len(labels)
    return pd.DataFrame(
        {
            "instance_id": iid,
            "well_id": well,
            "event": event,
            "minute": pd.date_range("2020-01-01", periods=n, freq="1min"),
            "label": labels,
            "alert": alerts,
        }
    )


def test_lead_time_and_false_alarms():
    # event 8: normal 10 min, transient (108) 20 min, steady (8) 10 min; alert at minute 15
    lab = [0] * 10 + [108] * 20 + [8] * 10
    al = [False] * 40
    al[15] = True
    ev = _instance("8/WELL-1", 8, lab, al)
    # normal instance: 1 day, 1 alert
    nal = [False] * 1440
    nal[100] = True
    nor = _instance("0/WELL-2", 0, [0] * 1440, nal, well="W2")
    s = summarize(pd.concat([ev, nor], ignore_index=True))
    assert s["event_recall"] == 1.0
    assert s["median_lead_time_min"] == 15  # steady at 30, alert at 15
    assert s["recall_at_lead"][15] == 1.0 and s["recall_at_lead"][30] == 0.0
    assert np.isclose(s["false_alarms_per_well_day"], 1.0)


def test_no_steady_state_is_excluded_from_recall_at_lead():
    # event 7 never reaches steady state, but is detected during the transient
    al7 = [False] * 40
    al7[20] = True
    ev7 = _instance("7/WELL-3", 7, [0] * 10 + [107] * 30, al7, well="W3")
    # event 8 reaches steady state, alerted 15 min early
    al8 = [False] * 40
    al8[15] = True
    ev8 = _instance("8/WELL-1", 8, [0] * 10 + [108] * 20 + [8] * 10, al8)
    s = summarize(pd.concat([ev7, ev8], ignore_index=True), with_ci=False)
    assert s["event_recall"] == 1.0  # both detected
    assert s["recall_at_lead"][15] == 1.0  # only event 8 is in the denominator
    assert s["per_event"][7]["n_with_steady"] == 0


def test_unlabeled_event_instance_is_counted_not_scored():
    ev9 = _instance("9/WELL-4", 9, [0] * 20 + [np.nan] * 20, [False] * 40, well="W4")
    ev8 = _instance("8/WELL-1", 8, [0] * 10 + [108] * 20 + [8] * 10, [False] * 40)
    s = summarize(pd.concat([ev9, ev8], ignore_index=True), with_ci=False)
    assert s["n_unlabeled_event_instances"] == 1
    assert s["n_events"] == 1  # only event 8 is scored
    assert s["event_recall"] == 0.0


def test_macro_recall_is_mean_over_events():
    hit = [False] * 40
    hit[15] = True
    lab8 = [0] * 10 + [108] * 20 + [8] * 10
    parts = [_instance(f"8/WELL-{i}", 8, lab8, hit, well=f"W{i}") for i in (1, 5, 6)]
    parts.append(
        _instance("2/WELL-7", 2, [0] * 10 + [102] * 20 + [2] * 10, [False] * 40, well="W7")
    )
    s = summarize(pd.concat(parts, ignore_index=True), with_ci=False)
    assert s["event_recall"] == 0.75  # pooled: 3 of 4 events
    assert s["macro_event_recall"] == 0.5  # mean of event 8 (1.0) and event 2 (0.0)


def test_false_alarms_ignore_unlabelled_overlap_minutes():
    # 60 unlabelled minutes (overlap with the previous instance) + 1 labelled day
    labels = [np.nan] * 60 + [0] * 1440
    alerts = [False] * 1500
    alerts[10] = True  # alert inside the unlabelled hour: not counted
    alerts[500] = True  # alert on a labelled normal minute: counted
    nor = _instance("0/WELL-2", 0, labels, alerts, well="W2")
    s = summarize(nor, with_ci=False)
    assert np.isclose(s["false_alarms_per_well_day"], 1.0)
