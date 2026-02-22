"""
Expense Model
Tracks operational costs (Internet bill, Electricity, Rent, etc.)
"""

from datetime import datetime
from app.extensions import db

class Expense(db.Model):
    __tablename__ = "tbl_expenses"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    description = db.Column(db.String(255), nullable=False)
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    date = db.Column(db.Date, nullable=False, default=datetime.utcnow)
    category = db.Column(db.String(50), nullable=True) # e.g. "Utilities", "Salary"
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Expense {self.description} - {self.amount}>"
