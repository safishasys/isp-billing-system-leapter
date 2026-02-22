"""
UserRecharge model — maps to tbl_user_recharges.
Represents the CURRENT active subscription for a customer.
This is the table the cron/scheduler checks for expiration.
"""

from app.extensions import db


class UserRecharge(db.Model):
    __tablename__ = "tbl_user_recharges"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("tbl_customers.id"), nullable=False, index=True)
    username = db.Column(db.String(32), nullable=False, index=True)
    plan_id = db.Column(db.Integer, db.ForeignKey("tbl_plans.id"), nullable=False)
    namebp = db.Column(db.String(40), nullable=False)  # Plan name snapshot
    recharged_on = db.Column(db.Date, nullable=False)
    recharged_time = db.Column(db.Time, nullable=False)
    expiration = db.Column(db.Date, nullable=False, index=True)
    time = db.Column(db.Time, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="on")  # 'on' or 'off'
    method = db.Column(db.String(128), nullable=False, default="")
    routers = db.Column(db.String(32), nullable=False)
    type = db.Column(db.String(15), nullable=False)  # Hotspot / PPPOE
    admin_id = db.Column(db.Integer, nullable=False, default=1)

    @property
    def is_active(self):
        return self.status == "on"

    def __repr__(self):
        return f"<UserRecharge {self.username} plan={self.namebp} status={self.status}>"
