import pandas as pd
import streamlit as st

import advisor
import nudges
import corrections

st.set_page_config(page_title="FinSense", layout="wide")
st.title("FinSense")

df = pd.read_csv("data/processed/predictions.csv", parse_dates=["Date"])

df["key"] = corrections.make_keys(df)                           # ids made BEFORE any filtering, so they stay stable
df["confidence"] = df["prob_want"].where(df["prob_want"] > 0.5, 1 - df["prob_want"])

first_date, last_date = df["Date"].min(), df["Date"].max()      # before any filtering: the data's true span
total_days = (last_date - first_date).days + 1

# --- sidebar inputs: the export has no income, so the user types it in
income = st.sidebar.number_input("Monthly income ($)", min_value=1.0, value=900.0, step=50.0)
savings = st.sidebar.number_input("Liquid savings ($)", min_value=0.0, value=500.0, step=50.0)
source = st.sidebar.radio("Labels to use", ["My labels", "Model predictions"])
exclude = st.sidebar.multiselect("Leave out of spending (e.g. transfers to yourself)",
                                 sorted(df["Counterparty"].astype(str).unique()))

df = df[~df["Counterparty"].isin(exclude)].copy()
df["shown"] = df["Label"] if source == "My labels" else df["pred_label"]

saved_fixes = corrections.load_corrections()
df["shown"] = df["key"].map(saved_fixes).fillna(df["shown"])      # your corrections win over both sources

st.sidebar.caption(f"Showing: {source}")

# --- monthly totals come from advisor.py, which reads the "Label" column
monthly = advisor.monthly_totals(df.assign(Label=df["shown"]))
months = [str(m) for m in monthly.index]
month = st.sidebar.selectbox("Month", months, index=len(months) - 1)
row = monthly.loc[monthly.index.astype(str) == month].iloc[0]
needs, wants = float(row["Needs"]), float(row["Wants"])

# --- income for the days the data covers (first and last months are partial)
inc_m, days_cov, days_in = advisor.prorated_income(income, month, first_date, last_date)
if days_cov < days_in:
    st.sidebar.caption(f"{month} is partial ({days_cov} of {days_in} days), so income is scaled to ${inc_m:,.2f}.")

in_month = df[df["Date"].dt.to_period("M") == pd.Period(month)]
top_wants = list(in_month[in_month["shown"] == "Wants"].groupby("Counterparty")["Money Out"].sum()
                 .sort_values(ascending=False).items())

tab_over, tab_adv, tab_nudge, tab_tx = st.tabs(["Overview", "Advisor", "Nudges", "Transactions"])

with tab_over:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Spent", f"${needs + wants:,.2f}")
    c2.metric("Needs", f"${needs:,.2f}", f"{100 * needs / inc_m:.0f}% of income", delta_color="off")
    c3.metric("Wants", f"${wants:,.2f}", f"{100 * wants / inc_m:.0f}% of income", delta_color="off")
    c4.metric("Left of income", f"${inc_m - needs - wants:,.2f}")
    left, right = st.columns(2)
    with left:
        st.subheader("Needs vs wants by month")
        chart = monthly[["Needs", "Wants"]].copy()
        chart.index = chart.index.astype(str)
        st.bar_chart(chart, color=["#0f7b8a", "#d6336c"])
    with right:
        st.subheader(f"Top counterparties, {month}")
        top = (in_month.groupby(["Counterparty", "shown"])["Money Out"].sum()
               .sort_values(ascending=False).head(10).reset_index())
        st.dataframe(top.rename(columns={"shown": "Label"}), hide_index=True)

with tab_adv:
    st.subheader(f"50/30/20 check, {month}")
    for b in advisor.budget_status(needs, wants, inc_m):
        share = min(1.0, b["actual"] / b["budget"]) if b["budget"] > 0 and b["actual"] > 0 else 0.0
        st.write(f"**{b['bucket']}**: ${b['actual']:,.2f} of ${b['budget']:,.2f} {'✅' if b['ok'] else '⚠️'}")
        st.progress(share)

    a_col, f_col = st.columns(2)
    with a_col:
        st.subheader("Allowed spending, next 30 days")
        a = advisor.allowances(income)
        st.write(f"Total: **${a['daily']:,.2f}** a day, **${a['weekly']:,.2f}** a week")
        st.write(f"Wants only: **${a['wants_daily']:,.2f}** a day, **${a['wants_weekly']:,.2f}** a week")
    with f_col:
        st.subheader("Emergency fund")
        total_needs = monthly["Needs"].sum()
        total_spent = total_needs + monthly["Wants"].sum()
        avg_needs, avg_saving = advisor.monthly_rates(total_needs, total_spent, income, total_days)
        fund = advisor.emergency_fund(savings, avg_needs, max(0.0, avg_saving))
        st.progress(min(1.0, fund["months_covered"] / 3))
        st.write(f"Covers **{fund['months_covered']:.1f}** months of essentials (target 3).")
        if fund["gap"] > 0:
            mtg = fund["months_to_target"]
            st.write(f"Gap: ${fund['gap']:,.2f}. " + (f"At your average saving rate that takes {mtg:.0f} months."
                     if mtg not in (None, float("inf")) else "You are not saving at the moment."))

    st.subheader("Where to cut")
    if top_wants:
        for name, amount in top_wants[:3]:
            st.write(f"- {name}: ${amount:,.2f} on wants. Cutting a quarter frees ${amount / 4:,.2f}.")
    else:
        st.write("No wants this month.")

with tab_nudge:
    st.caption("The slider is a what-if. It changes the nudge, not your data.")
    extra = st.slider("What if wants were this much higher (or lower)? ($)", -200, 400, 0, 10)
    w = max(0.0, wants + extra)
    pct = 100 * w / inc_m
    n = nudges.make_nudge(pct, w, inc_m, top_wants)
    show = [st.success, st.info, st.warning, st.error][n["tier"]]
    show(f"**Tier {n['tier']}: {n['name']}**\n\n{n['message']}")
    with st.expander("Why am I seeing this?"):
        st.write(n["why"])
        st.write(f"Counted as wants: ${w:,.2f} of ${inc_m:,.2f} income ({pct:.1f}%).")
with tab_tx:
    st.subheader(f"Check and correct labels, {month}")
    st.caption("Change a label in the table, then press Save. Fixes are stored in data/corrections.csv "
               "and used the next time you retrain.")
    st.session_state.setdefault("editor_version", 0)
    only_review = st.checkbox("Only show low-confidence rows (under 70%)")
    view = in_month[["key", "Date", "Counterparty", "Money Out", "shown", "confidence"]].copy()
    view["Date"] = view["Date"].dt.date
    view = view.sort_values("Date", ascending=False)
    if only_review:
        view = view[view["confidence"] < 0.7]
    edited = st.data_editor(
        view, hide_index=True, width="stretch",
        key=f"editor_{month}_{only_review}_{st.session_state['editor_version']}",
        column_order=["Date", "Counterparty", "Money Out", "shown", "confidence"],
        disabled=["Date", "Counterparty", "Money Out", "confidence"],
        column_config={
            "shown": st.column_config.SelectboxColumn("Label", options=["Needs", "Wants"], required=True),
            "Money Out": st.column_config.NumberColumn("Money Out ($)", format="%.2f"),
            "confidence": st.column_config.ProgressColumn("Confidence", min_value=0.5, max_value=1.0, format="%.2f")})
    changed = edited[edited["shown"].values != view["shown"].values]
    if st.button(f"Save {len(changed)} correction(s)", disabled=changed.empty):
        saved_fixes.update(dict(zip(changed["key"], changed["shown"])))
        corrections.save_corrections(saved_fixes)
        st.session_state["editor_version"] += 1                  # resets the editor so old edits do not linger
        st.rerun()
    st.caption(f"{len(saved_fixes)} correction(s) saved in total.")