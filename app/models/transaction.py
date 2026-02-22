"""
Transaction model — maps to tbl_transactions.
Historical record of every recharge/payment.
"""

from app.extensions import db


class Transaction(db.Model):
    __tablename__ = "tbl_transactions"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    invoice = db.Column(db.String(25), nullable=False, index=True)
    username = db.Column(db.String(32), nullable=False, index=True)
    user_id = db.Column(db.Integer, nullable=False, default=0)
    plan_name = db.Column(db.String(40), nullable=False)
    price = db.Column(db.String(40), nullable=False)
    recharged_on = db.Column(db.Date, nullable=False)
    recharged_time = db.Column(db.Time, nullable=False)
    expiration = db.Column(db.Date, nullable=False)
    time = db.Column(db.Time, nullable=False)
    method = db.Column(db.String(128), nullable=False)
    routers = db.Column(db.String(32), nullable=False)
    type = db.Column(
        db.Enum("Hotspot", "PPPOE", "Balance", name="txn_type_enum"),
        nullable=False,
    )
    note = db.Column(db.String(256), nullable=False, default="")
    admin_id = db.Column(db.Integer, nullable=False, default=1)
    
    @property
    def price_as_decimal(self):
        try:
            from decimal import Decimal
            return Decimal(self.price or "0.00")
        except:
            return 0.00

    def __repr__(self):
        return f"<Transaction {self.invoice} {self.username} {self.price}>"
