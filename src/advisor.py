# advisor.py
import math
import config


def monthly_totals(data):
    return (
        data.groupby([data["Date"].dt.to_period("M"), "Label"])["Money Out"]
        .sum()
        .unstack(fill_value=0)
    )


def budget_status(needs, wants, income):

    needs_share = getattr(config, "NEEDS_SHARE", 0.50)
    wants_share = getattr(config, "WANTS_SHARE", 0.30)
    savings_share = getattr(config, "SAVINGS_SHARE", 0.20)

    savings = income - (needs + wants)

    needs_budget = income * needs_share
    wants_budget = income * wants_share
    savings_budget = income * savings_share

    return [
        {
            "bucket": "Needs",
            "actual": needs,
            "budget": needs_budget,
            "ok": needs <= needs_budget,
        },
        {
            "bucket": "Wants",
            "actual": wants,
            "budget": wants_budget,
            "ok": wants <= wants_budget,
        },
        {
            "bucket": "Savings",
            "actual": savings,
            "budget": savings_budget,
            "ok": savings >= savings_budget,
        },
    ]


def allowances(income):
    wants_share = getattr(config, "WANTS_SHARE", 0.30)
    savings_share = getattr(config, "SAVINGS_SHARE", 0.20)

    total_monthly = income * (1 - savings_share)
    wants_monthly = income * wants_share

    daily = total_monthly / 30
    wants_daily = wants_monthly / 30

    return {
        "daily": daily,
        "weekly": daily * 7,
        "wants_daily": wants_daily,
        "wants_weekly": wants_daily * 7,
    }


def emergency_fund(savings_balance, monthly_needs, monthly_saving):
    target_months = getattr(config, "EMERGENCY_MONTHS", 3)

    months_covered = savings_balance / monthly_needs if monthly_needs > 0 else math.inf
    target_amount = monthly_needs * target_months
    gap = max(0, target_amount - savings_balance)

    if gap == 0:
        months_to_target = None
    elif monthly_saving <= 0:
        months_to_target = math.inf
    else:
        months_to_target = gap / monthly_saving

    return {
        "months_covered": months_covered,
        "gap": gap,
        "months_to_target": months_to_target,
    }


import pandas as pd      # if it isn't imported already


def prorated_income(income, month, first_date, last_date):
    p = pd.Period(month)
    start = max(p.start_time.normalize(), first_date.normalize())
    end = min(p.end_time.normalize(), last_date.normalize())
    days = (end - start).days + 1
    return income * days / p.days_in_month, days, p.days_in_month


def monthly_rates(total_needs, total_spent, income, total_days):
    income_in_period = income * total_days / 30
    return (total_needs / total_days * 30,
            (income_in_period - total_spent) / total_days * 30)