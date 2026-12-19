def currency(value):
    return f"₹{float(value):,.2f}"

def budget_summary(budgets, expenses, month_key):
    """Return budget and spend for one month.
    Overall budget takes precedence. Otherwise only matching category budgets
    and expenses are included, preventing unbudgeted categories distorting the result.
    """
    month_budgets = [b for b in budgets if b["month"] == month_key]
    if not month_budgets:
        return {"budget": None, "spent": 0.0, "remaining": None, "mode": "none"}

    overall = next((b for b in month_budgets if b["category"] == "Overall"), None)
    if expenses is None or len(expenses) == 0:
        month_rows = []
    elif "month_key" in expenses.columns:
        month_rows = expenses[expenses["month_key"] == month_key]
    else:
        month_rows = expenses.copy()
        month_rows["month_key"] = month_rows["expense_date"].astype(str).str[:7]
        month_rows = month_rows[month_rows["month_key"] == month_key]

    if overall is not None:
        budget = float(overall["amount"])
        spent = float(month_rows["amount"].sum()) if len(month_rows) else 0.0
        return {"budget": budget, "spent": spent, "remaining": budget - spent, "mode": "overall"}

    category_budgets = [b for b in month_budgets if b["category"] != "Overall"]
    budget = sum(float(b["amount"]) for b in category_budgets)
    spent = 0.0
    for item in category_budgets:
        if len(month_rows):
            spent += float(month_rows.loc[month_rows["category"] == item["category"], "amount"].sum())
    return {"budget": budget, "spent": spent, "remaining": budget - spent, "mode": "category"}

def make_insights(expenses, budgets):
    notes = []
    if expenses.empty:
        return ["Add expenses to generate insights."]
    total = float(expenses["amount"].sum())
    grouped = expenses.groupby("category")["amount"].sum().sort_values(ascending=False)
    if total > 0 and not grouped.empty:
        notes.append(
            f"Your largest recorded spending category is {grouped.index[0]} "
            f"at {currency(grouped.iloc[0])} ({grouped.iloc[0] / total:.1%} of all recorded expenses)."
        )
    dated = expenses.dropna(subset=["expense_date"]).copy()
    if not dated.empty:
        dated["month_key"] = dated["expense_date"].dt.strftime("%Y-%m")
        monthly = dated.groupby("month_key")["amount"].sum().sort_index()
        if len(monthly) >= 2 and float(monthly.iloc[-2]) > 0:
            change = (float(monthly.iloc[-1]) - float(monthly.iloc[-2])) / float(monthly.iloc[-2])
            notes.append(f"Spending in the latest recorded month changed by {change:+.1%} compared with the previous month.")
    for item in budgets:
        result = budget_summary([item], expenses, item["month"])
        if result["remaining"] is not None:
            if result["remaining"] < 0:
                notes.append(f"Budget alert: {item['category']} is over its {item['month']} budget by {currency(abs(result['remaining']))}.")
            elif result["budget"] and result["spent"] / result["budget"] >= 0.8:
                notes.append(f"Budget reminder: {item['category']} has used at least 80% of its {item['month']} limit.")
    notes.append("Saving suggestion: review recurring small purchases and set a weekly target for your highest-spending category.")
    notes.append("These are transparent, rule-based insights from your records, not trained AI predictions.")
    return notes
