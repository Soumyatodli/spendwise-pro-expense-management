from datetime import date
import pandas as pd
import plotly.express as px
import streamlit as st

from database import (
    init_db, add_expense, update_expense, delete_expense, get_expenses,
    add_income, get_income, save_budget, get_budgets, delete_budget
)
from logic import budget_summary, make_insights, currency

st.set_page_config(page_title="SpendWise | Smart Money Manager", page_icon="💠", layout="wide")

# ---------- App theme ----------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@600;700;800&display=swap');
html, body, [class*="css"] {font-family:'DM Sans',sans-serif;}
.stApp {background:#F4F6FB;}
.block-container {max-width:1480px;padding-top:1.35rem;padding-bottom:2.5rem;}
[data-testid="stSidebar"] {background:linear-gradient(180deg,#14213D 0%,#202F55 100%);}
[data-testid="stSidebar"] * {color:#F4F6FF !important;}
[data-testid="stMetric"] {background:#FFFFFF;border:1px solid #E7EBF3;border-radius:16px;padding:17px 19px;box-shadow:0 5px 18px rgba(20,33,61,.045);}
[data-testid="stMetricLabel"] {color:#69758D;}
[data-testid="stMetricValue"] {color:#172642;font-weight:800;}
h1,h2,h3 {font-family:'Manrope',sans-serif;color:#172642;}
.hero {background:linear-gradient(115deg,#172746,#5269E8);padding:25px 28px;border-radius:18px;color:#fff;margin-bottom:20px;box-shadow:0 10px 26px rgba(50,75,160,.13);}
.hero h2 {color:white;margin:0;font-size:1.65rem;}
.hero p {color:#E2E8FF;margin:6px 0 0;}
.section-sub {color:#748098;font-size:.92rem;margin-top:-7px;}
div.stButton>button,div.stFormSubmitButton>button {border-radius:10px;font-weight:650;}
div.stFormSubmitButton>button[kind="primary"] {background:#5269E8;border:0;}
div[data-testid="stAlert"] {border-radius:12px;}
</style>
""", unsafe_allow_html=True)

init_db()
TODAY = date.today()
CURRENT_MONTH = TODAY.strftime("%Y-%m")
CATEGORIES = ["Food", "Transport", "Shopping", "Bills", "Education", "Entertainment",
              "Healthcare", "Travel", "Personal Care", "Other"]

def get_frames():
    e = pd.DataFrame(get_expenses())
    i = pd.DataFrame(get_income())
    if not e.empty:
        e["expense_date"] = pd.to_datetime(e["expense_date"], errors="coerce")
        e["month_key"] = e["expense_date"].dt.strftime("%Y-%m")
    if not i.empty:
        i["income_date"] = pd.to_datetime(i["income_date"], errors="coerce")
        i["month_key"] = i["income_date"].dt.strftime("%Y-%m")
    return e, i

def month_expenses(frame, key):
    if frame.empty:
        return frame.copy()
    return frame[frame["month_key"] == key].copy()

def month_title(key):
    return pd.to_datetime(key + "-01").strftime("%B %Y")

expenses, incomes = get_frames()
budgets = get_budgets()

with st.sidebar:
    st.markdown("## 💠 SpendWise")
    st.caption("SMART MONEY. CLEAR DECISIONS.")
    st.divider()
    page = st.radio("NAVIGATION", ["Dashboard", "Expenses", "Income", "Budget planner", "Reports & insights"])
    st.divider()
    st.caption("Personal finance workspace")
    st.caption(f"Today · {TODAY.strftime('%d %b %Y')}")

# ---------- Dashboard ----------
if page == "Dashboard":
    st.markdown(
        f'<div class="hero"><h2>Your money, at a glance.</h2><p>Here is your financial snapshot for {TODAY.strftime("%B %Y")}.</p></div>',
        unsafe_allow_html=True
    )
    me = month_expenses(expenses, CURRENT_MONTH)
    mi = incomes[incomes["month_key"] == CURRENT_MONTH].copy() if not incomes.empty else incomes.copy()
    spent = float(me["amount"].sum()) if not me.empty else 0.0
    earned = float(mi["amount"].sum()) if not mi.empty else 0.0

    summary = budget_summary(budgets, expenses, CURRENT_MONTH)
    remaining = summary["remaining"]
    budget_total = summary["budget"]
    budgeted_spend = summary["spent"]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Expenses this month", currency(spent))
    c2.metric("Income this month", currency(earned))
    c3.metric("Remaining budget", currency(remaining) if remaining is not None else "Not set",
              delta=("Over budget" if remaining is not None and remaining < 0 else None),
              delta_color="inverse")
    c4.metric("Transactions", str(len(me)))

    if remaining is not None:
        st.markdown("#### Monthly budget progress")
        ratio = (budgeted_spend / budget_total) if budget_total else 0
        st.progress(min(max(ratio, 0), 1), text=f"{currency(budgeted_spend)} used out of {currency(budget_total)}")
        if remaining < 0:
            st.error(f"You have exceeded your budget by {currency(abs(remaining))}.")
        elif remaining == 0:
            st.warning("Your monthly budget has been fully used.")
        else:
            st.success(f"You still have {currency(remaining)} available in this month's budget.")
        if summary["mode"] == "category":
            st.caption("Remaining budget is calculated across categories that have a budget set. Unbudgeted categories are not included.")
    else:
        st.warning(f"No budget is saved for {month_title(CURRENT_MONTH)}. Open Budget planner and save an Overall budget or category budgets.")

    left, right = st.columns([1, 1.35], gap="large")
    with left:
        st.markdown("### Spending by category")
        if not me.empty:
            cat = me.groupby("category", as_index=False)["amount"].sum().sort_values("amount", ascending=False)
            fig = px.pie(cat, names="category", values="amount", hole=0.56,
                         color_discrete_sequence=px.colors.qualitative.Set2)
            fig.update_traces(textposition="inside", textinfo="percent+label",
                              hovertemplate="<b>%{label}</b><br>Spent: ₹%{value:,.2f}<br>Share: %{percent}<extra></extra>")
            fig.update_layout(height=390, margin=dict(t=15, b=15, l=8, r=8),
                              showlegend=False, paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        else:
            st.info("Add an expense to display the category chart.")

    with right:
        st.markdown("### Monthly spending trend")
        if not expenses.empty:
            trend = expenses.dropna(subset=["expense_date"]).copy()
            trend["month_start"] = trend["expense_date"].dt.to_period("M").dt.to_timestamp()
            trend = trend.groupby("month_start", as_index=False)["amount"].sum().sort_values("month_start")
            trend["month_label"] = trend["month_start"].dt.strftime("%b %Y")
            fig = px.bar(trend, x="month_label", y="amount", text="amount",
                         labels={"month_label": "Month", "amount": "Expenses (₹)"},
                         color_discrete_sequence=["#5269E8"])
            fig.update_traces(texttemplate="₹%{y:,.0f}", textposition="outside", cliponaxis=False,
                              hovertemplate="<b>%{x}</b><br>Expenses: ₹%{y:,.2f}<extra></extra>")
            fig.update_layout(height=390, margin=dict(t=28, b=42, l=12, r=24),
                              xaxis=dict(type="category", title="", tickangle=0),
                              yaxis=dict(title="Amount (₹)", rangemode="tozero", tickformat=",.0f",
                                         gridcolor="#E8ECF4", zeroline=False),
                              plot_bgcolor="#FFFFFF", paper_bgcolor="rgba(0,0,0,0)",
                              showlegend=False)
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        else:
            st.info("Add expenses across months to build your spending trend.")

    st.markdown("### Latest transactions")
    if not me.empty:
        recent = me.sort_values("expense_date", ascending=False).head(5).copy()
        recent["expense_date"] = recent["expense_date"].dt.strftime("%d %b %Y")
        recent["amount"] = recent["amount"].map(currency)
        st.dataframe(recent[["expense_date", "category", "description", "amount"]],
                     use_container_width=True, hide_index=True)
    else:
        st.caption("No transactions recorded for this month.")

# ---------- Expense management ----------
elif page == "Expenses":
    st.title("Expense management")
    st.markdown('<p class="section-sub">Add, review, edit and remove your spending records.</p>', unsafe_allow_html=True)
    with st.form("add_expense", clear_on_submit=True):
        a, b = st.columns(2)
        amount = a.number_input("Amount (₹)", min_value=0.01, value=100.0, step=50.0)
        category = b.selectbox("Category", CATEGORIES)
        description = st.text_input("Description", placeholder="e.g. Groceries, bus pass, lunch")
        expense_date = st.date_input("Date", value=TODAY)
        if st.form_submit_button("＋ Save expense", type="primary"):
            add_expense(amount, category, description.strip(), expense_date.isoformat())
            st.success("Expense saved successfully.")
            st.rerun()

    expenses, incomes = get_frames()
    if not expenses.empty:
        st.markdown("### Expense history")
        f1, f2 = st.columns(2)
        category_filter = f1.selectbox("Filter category", ["All"] + CATEGORIES)
        search_text = f2.text_input("Search description")
        view = expenses.copy()
        if category_filter != "All":
            view = view[view["category"] == category_filter]
        if search_text.strip():
            view = view[view["description"].str.contains(search_text.strip(), case=False, na=False)]
        shown = view.sort_values("expense_date", ascending=False).copy()
        shown["expense_date"] = shown["expense_date"].dt.strftime("%d %b %Y")
        shown["amount"] = shown["amount"].map(currency)
        st.dataframe(shown[["id", "expense_date", "category", "description", "amount"]],
                     use_container_width=True, hide_index=True)
        st.download_button("Download filtered expenses (CSV)", view.to_csv(index=False).encode("utf-8"),
                           "spendwise_expenses.csv", "text/csv")
        if not view.empty:
            st.markdown("#### Edit or delete a record")
            chosen = st.selectbox("Expense ID", view["id"].astype(int).tolist())
            row = expenses[expenses["id"] == chosen].iloc[0]
            with st.form("edit_expense"):
                x, y = st.columns(2)
                new_amount = x.number_input("Updated amount (₹)", min_value=0.01, value=float(row["amount"]), step=50.0)
                new_category = y.selectbox("Updated category", CATEGORIES,
                                           index=CATEGORIES.index(row["category"]) if row["category"] in CATEGORIES else 0)
                new_description = st.text_input("Updated description", value=str(row["description"] or ""))
                new_date = st.date_input("Updated date", value=row["expense_date"].date())
                if st.form_submit_button("Update expense"):
                    update_expense(chosen, new_amount, new_category, new_description.strip(), new_date.isoformat())
                    st.success("Expense updated.")
                    st.rerun()
            if st.button("Delete selected expense"):
                delete_expense(chosen)
                st.success("Expense deleted.")
                st.rerun()
    else:
        st.info("No expenses yet. Add your first expense above.")

# ---------- Income ----------
elif page == "Income":
    st.title("Income management")
    st.markdown('<p class="section-sub">Record salary, freelance payments and other income.</p>', unsafe_allow_html=True)
    with st.form("add_income", clear_on_submit=True):
        a, b = st.columns(2)
        amount = a.number_input("Amount (₹)", min_value=0.01, value=1000.0, step=100.0)
        source = b.text_input("Income source", placeholder="Salary, freelance, scholarship...")
        income_date = st.date_input("Received date", value=TODAY)
        if st.form_submit_button("＋ Save income", type="primary"):
            add_income(amount, source.strip(), income_date.isoformat())
            st.success("Income saved successfully.")
            st.rerun()
    incomes = get_income()
    if incomes:
        frame = pd.DataFrame(incomes)
        frame["income_date"] = pd.to_datetime(frame["income_date"]).dt.strftime("%d %b %Y")
        frame["amount"] = frame["amount"].map(currency)
        st.dataframe(frame[["id", "income_date", "source", "amount"]],
                     use_container_width=True, hide_index=True)
        st.download_button("Download income (CSV)", pd.DataFrame(get_income()).to_csv(index=False).encode("utf-8"),
                           "spendwise_income.csv", "text/csv")
    else:
        st.info("No income records yet.")

# ---------- Budget planner ----------
elif page == "Budget planner":
    st.title("Budget planner")
    st.markdown('<p class="section-sub">Set a monthly spending limit and track what remains.</p>', unsafe_allow_html=True)
    st.info("Choose **Overall** for one total monthly limit. Alternatively, create category budgets. The dashboard gives priority to an Overall budget when one exists.")
    with st.form("save_budget"):
        a, b, c = st.columns(3)
        budget_category = a.selectbox("Budget type", ["Overall"] + CATEGORIES)
        budget_date = b.date_input("Choose a date in the budget month", value=TODAY)
        budget_amount = c.number_input("Budget amount (₹)", min_value=1.0, value=15000.0, step=500.0)
        if st.form_submit_button("Save / update budget", type="primary"):
            save_budget(budget_category, budget_date.strftime("%Y-%m"), budget_amount)
            st.success(f"{budget_category} budget saved for {budget_date.strftime('%B %Y')}.")
            st.rerun()

    budgets = get_budgets()
    if budgets:
        st.markdown("### Saved budgets")
        bdf = pd.DataFrame(budgets)
        bdf["month_name"] = pd.to_datetime(bdf["month"] + "-01").dt.strftime("%B %Y")
        bdf["budget_display"] = bdf["amount"].map(currency)
        st.dataframe(bdf[["id", "category", "month_name", "budget_display"]].rename(
            columns={"id": "ID", "category": "Category", "month_name": "Month", "budget_display": "Budget"}
        ), use_container_width=True, hide_index=True)

        all_expenses = pd.DataFrame(get_expenses())
        if not all_expenses.empty:
            all_expenses["month_key"] = pd.to_datetime(all_expenses["expense_date"]).dt.strftime("%Y-%m")
        st.markdown("### Budget usage")
        for item in budgets:
            result = budget_summary([item], all_expenses, item["month"])
            used = result["spent"]
            limit = float(item["amount"])
            ratio = used / limit if limit else 0
            st.markdown(f"**{item['category']} · {month_title(item['month'])}**")
            st.progress(min(max(ratio, 0), 1),
                        text=f"{currency(used)} spent of {currency(limit)} · {currency(limit-used)} remaining")
            if used > limit:
                st.error(f"Over budget by {currency(used-limit)}.")
        selected_id = st.selectbox("Budget ID to delete", [item["id"] for item in budgets])
        if st.button("Delete selected budget"):
            delete_budget(selected_id)
            st.success("Budget deleted.")
            st.rerun()
    else:
        st.caption("No saved budgets yet.")

# ---------- Reports ----------
else:
    st.title("Reports & insights")
    st.markdown('<p class="section-sub">Review your patterns and export your records.</p>', unsafe_allow_html=True)
    expenses, incomes = get_frames()
    budgets = get_budgets()
    if expenses.empty:
        st.info("Add expenses to generate reports.")
    else:
        for insight in make_insights(expenses, budgets):
            st.info(insight)
        st.markdown("### Total spending by category")
        summary = expenses.groupby("category", as_index=False)["amount"].sum().sort_values("amount", ascending=False)
        fig = px.bar(summary, x="category", y="amount", text="amount",
                     labels={"category": "Category", "amount": "Expenses (₹)"},
                     color_discrete_sequence=["#5269E8"])
        fig.update_traces(texttemplate="₹%{y:,.0f}", textposition="outside", cliponaxis=False)
        fig.update_layout(height=390, margin=dict(t=25, b=25, l=10, r=20),
                          yaxis=dict(rangemode="tozero", gridcolor="#E8ECF4"),
                          plot_bgcolor="white", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        st.download_button("Download full expense report (CSV)", expenses.to_csv(index=False).encode("utf-8"),
                           "spendwise_full_report.csv", "text/csv")
