from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

BLUE = "#257de0"
GREY = "#c9ced6"
MEASURES = {
    "PAR 30": ("par_30", "%"),
    "Collection rate": ("collection_rate", "%"),
    "Default rate": ("default_rate", "%"),
    "Overdue amount": ("overdue", "₹ lakh"),
    "Net contribution": ("net_contribution", "₹ thousand"),
}
LAKH = 100_000

st.set_page_config(page_title="Banking Loan Risk", page_icon="🏦", layout="wide")


@st.cache_data
def load_loans():
    loans = pd.read_csv(Path(__file__).parent / "final_loan_dataset.csv", parse_dates=["disbursement_date"])
    loans["outstanding"] = loans["principal"] - loans["principal_recovered"]
    return loans


def summarise(loans):
    due = loans["principal_due"].sum() + loans["interest_due"].sum()
    outstanding = loans["outstanding"].sum()
    costs = loans["operating_cost"].sum() + loans["funding_cost"].sum()
    return pd.Series({
        "loans": len(loans),
        "disbursed": loans["principal"].sum() / LAKH,
        "outstanding": outstanding / LAKH,
        "overdue": loans["overdue_amount"].sum() / LAKH,
        "collection_rate": 100 * (loans["principal_recovered"].sum() + loans["interest_collected"].sum()) / due,
        "default_rate": 100 * (loans["max_days_overdue"] > 60).mean(),
        "par_30": 100 * loans.loc[loans["max_days_overdue"] > 30, "outstanding"].sum() / outstanding,
        "net_contribution": (loans["interest_collected"].sum() - costs) / 1000,
    })


def group(loans, columns):
    return pd.DataFrame(
        [{**dict(zip(columns, key)), **summarise(rows)} for key, rows in loans.groupby(columns)]
    )


loans = load_loans()

st.title("Banking Loan Risk Analysis")
st.write("Which branches and loan types are safe to lend more to, and where should recovery come first?")

left, right = st.columns(2)
branches = left.multiselect("Branch", sorted(loans["branch"].unique()), placeholder="All branches")
types = right.multiselect("Loan type", sorted(loans["loan_type"].unique()), placeholder="All loan types")
selected = loans[
    (loans["branch"].isin(branches) if branches else True)
    & (loans["loan_type"].isin(types) if types else True)
] if branches or types else loans

total = summarise(selected)
cards = st.columns(3) + st.columns(3)
cards[0].metric("Loans", f"{total['loans']:.0f}")
cards[1].metric("Disbursed", f"₹{total['disbursed'] / 100:.2f} cr")
cards[2].metric("Overdue", f"₹{total['overdue']:.2f} lakh")
cards[3].metric("Collection rate", f"{total['collection_rate']:.1f}%", help="Amount collected as a share of the amount due")
cards[4].metric("Default rate", f"{total['default_rate'] + 1e-9:.1f}%", help="Share of loans more than 60 days overdue")
cards[5].metric("PAR 30", f"{total['par_30']:.1f}%", help="Share of outstanding principal on loans more than 30 days overdue")

st.divider()
label = st.segmented_control("Compare by", list(MEASURES), default="PAR 30") or "PAR 30"
column, unit = MEASURES[label]
title = f"{label} ({unit})"

left, right = st.columns(2)
by_branch = group(selected, ["branch"])
by_branch["label_at"] = by_branch[column].clip(lower=0)
largest = max(by_branch[column].max(), 0.1)
axis_range = [min(0, by_branch[column].min() * 1.1), largest * 1.15]
bars = alt.Chart(by_branch).encode(
    y=alt.Y("branch:N", sort="-x", title=None),
    x=alt.X(f"{column}:Q", title=title, scale=alt.Scale(domain=axis_range, nice=False)),
    tooltip=[alt.Tooltip("branch", title="Branch"), alt.Tooltip(column, title=title, format=",.1f"),
             alt.Tooltip("loans", title="Loans", format=".0f")],
)
left.subheader("By branch")
left.altair_chart(
    (bars.mark_bar(color=BLUE, cornerRadiusEnd=4, height=24)
     + bars.mark_text(align="left", dx=6).encode(x="label_at:Q", text=alt.Text(column, format=",.1f"))).properties(height=300),
    width="stretch",
)

grid = alt.Chart(group(selected, ["branch", "loan_type"])).encode(
    x=alt.X("loan_type:N", title=None, axis=alt.Axis(labelAngle=0)),
    y=alt.Y("branch:N", title=None),
    tooltip=[alt.Tooltip("branch", title="Branch"), alt.Tooltip("loan_type", title="Loan type"),
             alt.Tooltip(column, title=title, format=",.1f"), alt.Tooltip("loans", title="Loans", format=".0f")],
)
right.subheader("By branch and loan type")
right.altair_chart(
    (grid.mark_rect(stroke="white", strokeWidth=2).encode(
        color=alt.Color(f"{column}:Q", title=unit, scale=alt.Scale(range=["#eaf3fd", "#8fbdf0"])))
     + grid.mark_text().encode(text=alt.Text(column, format=",.1f"))).properties(height=300),
    width="stretch",
)

st.subheader("Loans to follow up first")
late = selected[selected["overdue_amount"] > 0].sort_values("overdue_amount", ascending=False)
if late.empty:
    st.success("No overdue loans in this selection.")
else:
    st.dataframe(
        late[["loan_id", "branch", "loan_type", "principal", "overdue_amount", "max_days_overdue"]],
        hide_index=True, width="stretch", height=280,
        column_config={
            "loan_id": "Loan", "branch": "Branch", "loan_type": "Type",
            "principal": st.column_config.NumberColumn("Principal (₹)", format="localized"),
            "overdue_amount": st.column_config.NumberColumn("Overdue (₹)", format="localized"),
            "max_days_overdue": "Days overdue",
        },
    )

st.subheader("Recommendation for the extra ₹2 crore")
plan = pd.DataFrame({
    "use": ["Jaipur Business", "Jaipur Education", "Jaipur Vehicle", "Jaipur Personal (pilot)", "Held back"],
    "amount": [50, 50, 10, 10, 80],
})
chart = alt.Chart(plan).encode(
    y=alt.Y("use:N", sort=None, title=None, axis=alt.Axis(labelLimit=200)),
    x=alt.X("amount:Q", title="₹ lakh"),
    tooltip=[alt.Tooltip("use", title="Use"), alt.Tooltip("amount", title="₹ lakh")],
)
st.altair_chart(
    (chart.mark_bar(cornerRadiusEnd=4, height=22).encode(
        color=alt.condition(alt.datum.use == "Held back", alt.value(GREY), alt.value(BLUE)))
     + chart.mark_text(align="left", dx=6).encode(text="amount")).properties(height=230),
    width="stretch",
)
st.caption(
    "The held-back amount is released only if Jaipur stays at 95% collection or higher and PAR 30 of 5% or lower. "
    "Each branch and loan type combination has only 6 to 17 loans, so a single loan can move a rate noticeably. "
    "Data as on 30 November 2026. [Code and full analysis](https://github.com/Sneshapandit/banking-loan-risk-analysis)"
)
