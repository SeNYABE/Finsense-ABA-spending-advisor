"""Feedback loop (step 8 of the proposal): label fixes made in the dashboard are saved here
and applied the next time you retrain."""
from pathlib import Path

import pandas as pd

CORRECTIONS_PATH = Path(__file__).resolve().parent.parent / "data" / "corrections.csv"


def make_keys(df):
    """One stable id per transaction: date | counterparty | amount, plus #n if the same one repeats."""
    base = (df["Date"].dt.strftime("%Y-%m-%d") + "|" + df["Counterparty"].astype(str)
            + "|" + df["Money Out"].round(2).astype(str))
    return base + "#" + base.groupby(base).cumcount().astype(str)


def load_corrections(path=CORRECTIONS_PATH):
    if Path(path).exists():
        return pd.read_csv(path).set_index("key")["label"].to_dict()
    return {}


def save_corrections(mapping, path=CORRECTIONS_PATH):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"key": list(mapping), "label": list(mapping.values())}).to_csv(path, index=False)


def apply_corrections(df, column="Label", path=CORRECTIONS_PATH):
    """Return a copy of df where `column` is overridden by any saved correction."""
    out = df.copy()
    fixes = load_corrections(path)
    if fixes:
        override = make_keys(out).map(fixes)
        out[column] = override.where(override.notna(), out[column])
    return out