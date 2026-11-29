from nudges import make_nudge, tier_for


def test_tier_boundaries():
    assert [tier_for(x) for x in (20, 30, 30.1, 38, 45, 60)] == [0, 0, 1, 1, 2, 3]


def test_messages_differ_per_tier():
    msgs = {make_nudge(p, p * 10, 1000, [("Cafe", 50.0)])["message"] for p in (20, 35, 45, 60)}
    assert len(msgs) == 4


def test_handles_no_top_want():
    for pct in (20, 35, 45, 60):
        assert make_nudge(pct, pct * 10, 1000, [])["message"]


def test_why_names_the_rule():
    assert "41.3%" in make_nudge(41.3, 413, 1000, [("Cafe", 50.0)])["why"]


def test_over_budget_amount_is_never_negative():
    assert "$-" not in make_nudge(20, 200, 1000, [("Cafe", 50.0)])["message"]
    assert "$113.00" in make_nudge(41.3, 413, 1000, [("Cafe", 50.0)])["message"]   # 413 - 300