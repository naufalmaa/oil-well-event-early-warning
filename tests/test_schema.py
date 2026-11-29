import pandas as pd

from oil_well_event_early_warning.data.schema import validate


def _frame(**cols):
    idx = pd.date_range("2020-01-01", periods=3, freq="s")
    return pd.DataFrame(cols, index=idx)


def test_clean_frame_passes():
    assert validate(_frame(**{"P-TPT": [1e6, 1e6, 1e6], "class": [0, 0, 101]}), "x").empty


def test_negative_pressure_and_bad_class_fail():
    fails = validate(_frame(**{"P-TPT": [1e6, -5, 1e6], "class": [0, 42, 0]}), "x")
    assert set(fails["column"]) == {"P-TPT", "class"}
