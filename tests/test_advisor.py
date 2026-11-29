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


import pandas as pd
from advisor import monthly_rates, prorated_income

FIRST, LAST = pd.Timestamp("2026-05-16"), pd.Timestamp("2026-10-23")


def test_prorated_income_first_month_is_partial():
    inc, days, dim = prorated_income(310, "2026-05", FIRST, LAST)
    assert (days, dim, inc) == (16, 31, 160)


def test_prorated_income_full_month():
    inc, days, dim = prorated_income(300, "2026-06", FIRST, LAST)
    assert (days, dim, inc) == (30, 30, 300)


def test_prorated_income_last_month_is_partial():
    inc, days, dim = prorated_income(310, "2026-10", FIRST, LAST)
    assert (days, dim) == (23, 31) and abs(inc - 230) < 1e-9


def test_monthly_rates():
    assert monthly_rates(300, 1200, 900, 60) == (150, 300)     # (1800 - 1200) / 60 * 30 = 300
    assert monthly_rates(0, 2000, 900, 60)[1] < 0               # overspending gives negative saving