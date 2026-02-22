"""
PaymentGateway model — maps to tbl_payment_gateway.
Tracks payment gateway transactions (pending, paid, failed, canceled).
"""

from app.extensions import db


class PaymentGateway(db.Model):
    __tablename__ = "tbl_payment_gateway"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(32), nullable=False, index=True)
    user_id = db.Column(db.Integer, nullable=False, default=0)
    gateway = db.Column(db.String(32), nullable=False)  # 'xendit', 'paypal', etc.
    gateway_trx_id = db.Column(db.String(512), nullable=False, default="")
    plan_id = db.Column(db.Integer, nullable=False)
    plan_name = db.Column(db.String(40), nullable=False)
    routers_id = db.Column(db.Integer, nullable=False)
    routers = db.Column(db.String(32), nullable=False)
    price = db.Column(db.String(40), nullable=False)
    pg_url_payment = db.Column(db.String(512), nullable=False, default="")
    payment_method = db.Column(db.String(32), nullable=False, default="")
    payment_channel = db.Column(db.String(32), nullable=False, default="")
    pg_request = db.Column(db.Text, nullable=True)
    pg_paid_response = db.Column(db.Text, nullable=True)
    expired_date = db.Column(db.DateTime, nullable=True)
    created_date = db.Column(db.DateTime, nullable=False)
    paid_date = db.Column(db.DateTime, nullable=True)
    trx_invoice = db.Column(db.String(25), nullable=False, default="")
    status = db.Column(db.SmallInteger, nullable=False, default=1)
    # Status: 1=unpaid, 2=paid, 3=failed, 4=canceled

    STATUS_UNPAID = 1
    STATUS_PAID = 2
    STATUS_FAILED = 3
    STATUS_CANCELED = 4

    @property
    def is_paid(self):
        return self.status == self.STATUS_PAID

    @property
    def is_unpaid(self):
        return self.status == self.STATUS_UNPAID

    @property
    def status_label(self):
        labels = {1: "Unpaid", 2: "Paid", 3: "Failed", 4: "Canceled"}
        return labels.get(self.status, "Unknown")

    def __repr__(self):
        return f"<PaymentGateway {self.gateway} {self.username} [{self.status_label}]>"
