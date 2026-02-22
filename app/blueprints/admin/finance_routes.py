"""
Finance Routes
Manage Revenue and Expenses.
"""

from datetime import date
from flask import render_template, request, flash, redirect, url_for
from flask_login import login_required

from app.blueprints.admin import admin_bp
from app.utils.decorators import admin_required
from app.services.finance import FinanceService

@admin_bp.route("/finance")
@admin_required
def finance_dashboard():
    """Finance Overview Page."""
    
    revenue_stats = FinanceService.get_revenue_summary()
    expense_stats = FinanceService.get_expense_summary()
    
    # Calculate Net Profit
    net_profit = {
        "day": revenue_stats["day"] - expense_stats["day"],
        "week": revenue_stats["week"] - expense_stats["week"],
        "month": revenue_stats["month"] - expense_stats["month"]
    }
    
    # Get recent expenses
    expenses = FinanceService.get_expenses_list()
    
    return render_template(
        "admin/finance.html",
        revenue=revenue_stats,
        expenses=expense_stats,
        net=net_profit,
        expense_list=expenses
    )

@admin_bp.route("/finance/expense/add", methods=["POST"])
@admin_required
def expense_add():
    """Add a new expense."""
    desc = request.form.get("description")
    amount = request.form.get("amount")
    category = request.form.get("category", "General")
    date_str = request.form.get("date")
    
    if not desc or not amount:
        flash("Description and Amount required.", "error")
        return redirect(url_for("admin.finance_dashboard"))
        
    try:
        exp_date = date.fromisoformat(date_str) if date_str else date.today()
        FinanceService.add_expense(desc, amount, category, exp_date)
        flash("Expense recorded.", "success")
    except Exception as e:
        flash(f"Error: {str(e)}", "error")
        
    return redirect(url_for("admin.finance_dashboard"))

@admin_bp.route("/finance/transactions")
@admin_required
def finance_transactions():
    """List all transactions."""
    page = request.args.get("page", 1, type=int)
    from app.models.transaction import Transaction
    
    pagination = Transaction.query.order_by(Transaction.recharged_on.desc(), Transaction.recharged_time.desc()).paginate(page=page, per_page=20)
    
    return render_template("admin/finance_transactions.html", pagination=pagination)
