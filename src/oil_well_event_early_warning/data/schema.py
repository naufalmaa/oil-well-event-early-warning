"""Stage 3 · Data-quality contract.

Turn every EDA finding into a rule here. The same schema is reused later in
production (Project 3) to quarantine bad batches before inference.
Docs: https://pandera.readthedocs.io/
"""

from __future__ import annotations

import pandas as pd
import pandera.pandas as pa

# Defining variables on every group
PRESSURES = [
    "P-PDG",
    "P-TPT",
    "P-MON-CKP",
    "P-JUS-CKP",
    "P-JUS-CKGL",
    "P-MON-CKGL",
    "P-ANULAR",
    "P-JUS-BS",
    "P-MON-SDV-P",
    "PT-P",
]
TEMPERATURES = ["T-PDG", "T-TPT", "T-MON-CKP", "T-JUS-CKP"]
VALVES = [
    "ESTADO-DHSV",
    "ESTADO-M1",
    "ESTADO-M2",
    "ESTADO-PXO",
    "ESTADO-SDV-GL",
    "ESTADO-SDV-P",
    "ESTADO-W1",
    "ESTADO-W2",
    "ESTADO-XO",
]
OPENINGS = ["ABER-CKP", "ABER-CKGL"]
FLOWS = ["QGL", "QBS"]

# set findings
P_MAX_PA = 6e7  # finding #?: max p99.9 was … Pa, ×1.2 margin
VALID_CLASSES = [*range(10), *range(101, 110)]
VALVE_VALUES = [0, 0.5, 1]  # finding #?: values seen in cell F


def _cols(names: list[str], *checks: pa.Check) -> dict[str, pa.Column]:
    # required=False: not every well has every sensor (finding from cell C/D)
    return {n: pa.Column(float, list(checks), nullable=True, required=False) for n in names}


# set raw schema
RAW_SCHEMA = pa.DataFrameSchema(
    columns={
        **_cols(PRESSURES, pa.Check.in_range(0, P_MAX_PA)),
        **_cols(TEMPERATURES, pa.Check.in_range(-5, 200)),
        **_cols(VALVES, pa.Check.isin(VALVE_VALUES)),
        **_cols(OPENINGS, pa.Check.in_range(0, 100)),
        **_cols(FLOWS, pa.Check.ge(0)),
        "class": pa.Column(float, pa.Check.isin(VALID_CLASSES), nullable=True),
    },
    index=pa.Index(
        "datetime64[ns]",
        unique=True,
        checks=pa.Check(lambda s: s.is_monotonic_increasing, name="increasing"),
    ),
    strict=False,  # extra columns are fine
    coerce=True,
)


# validate
def validate(frame: pd.DataFrame, instance_id: str) -> pd.DataFrame:
    """Return one row per failure (empty = clean)."""
    """lazy=True collects ALL failures, not just the first."""
    try:
        RAW_SCHEMA.validate(frame, lazy=True)
        return pd.DataFrame()
    except pa.errors.SchemaErrors as err:
        fc = err.failure_cases[["column", "check", "failure_case"]].copy()
        fc["instance_id"] = instance_id
        return fc
