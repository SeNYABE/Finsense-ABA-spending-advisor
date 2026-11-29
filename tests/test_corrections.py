import pandas as pd
from corrections import apply_corrections, load_corrections, make_keys, save_corrections


def _df():
    return pd.DataFrame({
        "Date": pd.to_datetime(["2026-05-01", "2026-05-01", "2026-05-02"]),
        "Counterparty": ["Cafe", "Cafe", "Rent"],
        "Money Out": [3.0, 3.0, 150.0],
        "Label": ["Wants", "Wants", "Needs"]})


def test_identical_rows_get_different_keys():
    keys = make_keys(_df())
    assert keys.nunique() == 3
    assert keys.iloc[0].endswith("#0") and keys.iloc[1].endswith("#1")


def test_save_and_load_roundtrip(tmp_path):
    p = tmp_path / "c.csv"
    save_corrections({"a#0": "Needs", "b#0": "Wants"}, p)
    assert load_corrections(p) == {"a#0": "Needs", "b#0": "Wants"}


def test_no_file_means_no_change(tmp_path):
    out = apply_corrections(_df(), path=tmp_path / "missing.csv")
    assert out["Label"].tolist() == ["Wants", "Wants", "Needs"]


def test_correction_changes_only_the_matching_row(tmp_path):
    df = _df()
    p = tmp_path / "c.csv"
    save_corrections({make_keys(df).iloc[1]: "Needs"}, p)      # fix only the second Cafe row
    out = apply_corrections(df, path=p)
    assert out["Label"].tolist() == ["Wants", "Needs", "Needs"]
    assert df["Label"].tolist() == ["Wants", "Wants", "Needs"]  # the original is untouched