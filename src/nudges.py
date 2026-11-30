

TIER_CUTS = (30, 38, 48)    # wants % of income: up to 30 = tier 0, up to 38 = tier 1, up to 48 = tier 2, above = tier 3
TIER_NAMES = ["On track", "Gentle reminder", "Direct message", "Call-out"]

def tier_for(wants_pct):
    
    if wants_pct <= TIER_CUTS[0]:
        return 0
    if wants_pct <= TIER_CUTS[1]:
        return 1
    if wants_pct <= TIER_CUTS[2]:
        return 2
    return 3


def make_nudge(wants_pct, wants_amount, income, top_wants):
    tier = tier_for(wants_pct)
    budget_pct = TIER_CUTS[0]
    over = max(0.0, wants_amount - income * budget_pct / 100)

    if top_wants:
        top_name, top_amount = top_wants[0]
        biggest = f"Your biggest was {top_name} at ${top_amount:,.2f}."
        pause = f"Pause {top_name} until next month"
    else:
        biggest = ""
        pause = "Pause your biggest want until next month"

    messages = [
        f"Nice work. Wants are {wants_pct:.0f}% of income, inside the {budget_pct}% budget. Keep it up.",
        f"Quick heads-up: wants are at {wants_pct:.0f}% of income (budget {budget_pct}%). {biggest} "
        "A small trim next week would put you back on track.",
        f"Be honest with yourself: you are ${over:,.2f} over your wants budget. {biggest} "
        "Is it worth shrinking your emergency cushion for this?",
        f"Time for a call-out. You are ${over:,.2f} over on wants this month. {pause} "
        "and move the difference to savings today.",
    ]
    why = (f"Wants are {wants_pct:.1f}% of income. "
           f"Tiers begin above {TIER_CUTS[0]}%, {TIER_CUTS[1]}% and {TIER_CUTS[2]}%.")

    return {"tier": tier, "name": TIER_NAMES[tier], "message": " ".join(messages[tier].split()), "why": why}