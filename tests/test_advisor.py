from advisor import budget_status, allowances, emergency_fund

def test_budget_exactly_on_the_line_is_ok():
    # income 1000: needs limit 500, wants limit 300, savings floor 200
    result = budget_status(needs=500, wants=300, income=1000)
    assert all(b["ok"] for b in result)

def test_overspending_needs_breaks_needs_and_savings():
    result = {b["bucket"]: b for b in budget_status(needs=600, wants=250, income=1000)}
    assert not result["Needs"]["ok"]        # 600 > 500
    assert result["Wants"]["ok"]            # 250 <= 300
    assert result["Savings"]["actual"] == 150
    assert not result["Savings"]["ok"]      # 150 < 200

def test_allowances():
    a = allowances(900)
    assert a["daily"] == 24 and a["weekly"] == 168        # 900 x 0.8 = 720; 720/30 = 24; x7 = 168
    assert a["wants_daily"] == 9 and a["wants_weekly"] == 63   # 900 x 0.3 = 270; 270/30 = 9

def test_emergency_fund():
    assert emergency_fund(900, 300, 0)["months_covered"] == 3
    assert emergency_fund(900, 300, 0)["gap"] == 0
    f = emergency_fund(450, 300, 150)
    assert f["months_covered"] == 1.5 and f["gap"] == 450 and f["months_to_target"] == 3
    assert emergency_fund(450, 300, 0)["months_to_target"] == float("inf")

import pandas as pd
from advisor import monthly_totals

def test_monthly_totals_splits_by_month_and_label():
    data = pd.DataFrame({
        "Date": pd.to_datetime(["2026-05-01", "2026-05-20", "2026-06-02"]),
        "Money Out": [100.0, 40.0, 25.0],
        "Label": ["Needs", "Wants", "Needs"],
    })
    m = monthly_totals(data)
    assert m.loc["2026-05", "Needs"] == 100 and m.loc["2026-05", "Wants"] == 40
    assert m.loc["2026-06", "Needs"] == 25
    assert m.loc["2026-06", "Wants"] == 0        # a month with no wants should be 0, not missing