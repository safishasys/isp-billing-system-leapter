"""
Finance Service
Aggregates Revenue and Expenses (Day, Week, Month).
"""

from datetime import datetime, date, timedelta
from sqlalchemy import func
from app.extensions import db
from app.models.transaction import Transaction
from app.models.expense import Expense

class FinanceService:

    @staticmethod
    def get_aggregated_stats(model, date_field, amount_field):
        """
        Generic aggregator for Day, Week, Month.
        Returns: { 'day': float, 'week': float, 'month': float }
        """
        today = date.today()
        first_of_month = today.replace(day=1)
        start_of_week = today - timedelta(days=today.weekday()) # Monday

        # Daily
        daily = db.session.query(
            func.sum(amount_field)
        ).filter(
            date_field == today
        ).scalar() or 0.00
        
        # Weekly
        weekly = db.session.query(
            func.sum(amount_field)
        ).filter(
            date_field >= start_of_week
        ).scalar() or 0.00
        
        # Monthly
        monthly = db.session.query(
            func.sum(amount_field)
        ).filter(
            date_field >= first_of_month
        ).scalar() or 0.00
        
        return {
            "day": float(daily),
            "week": float(weekly),
            "month": float(monthly)
        }

    @staticmethod
    def get_revenue_summary():
        """Get Revenue: Day, Week, Month."""
        # Transaction.recharged_on is Date. Transaction.price is String (needs cast).
        return FinanceService.get_aggregated_stats(
            Transaction, 
            Transaction.recharged_on, 
            func.cast(Transaction.price, db.Numeric(10, 2))
        )

    @staticmethod
    def get_expense_summary():
        """Get Expenses: Day, Week, Month."""
        # Expense.date is Date. Expense.amount is Numeric.
        return FinanceService.get_aggregated_stats(
            Expense,
            Expense.date,
            Expense.amount
        )

    @staticmethod
    def get_expenses_list(limit=50):
        """List recent expenses."""
        return Expense.query.order_by(Expense.date.desc(), Expense.id.desc()).limit(limit).all()

    @staticmethod
    def add_expense(description, amount, category="General", exp_date=None):
        """Create a new expense."""
        if not exp_date:
            exp_date = date.today()
            
        exp = Expense(
            description=description,
            amount=amount,
            category=category,
            date=exp_date
        )
        db.session.add(exp)
        db.session.commit()
        return exp
