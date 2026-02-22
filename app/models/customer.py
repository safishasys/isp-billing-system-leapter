"""
Customer model — maps to tbl_customers.
Subscribers/end-users who consume internet service.
"""

from datetime import datetime
from decimal import Decimal

from flask_login import UserMixin

from app.extensions import db


class Customer(UserMixin, db.Model):
    __tablename__ = "tbl_customers"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(45), nullable=False, index=True)
    password = db.Column(db.String(255), nullable=False)
    photo = db.Column(db.String(128), nullable=False, default="/user.default.jpg")

    # PPPoE credentials
    pppoe_username = db.Column(db.String(32), nullable=False, default="")
    pppoe_password = db.Column(db.String(45), nullable=False, default="")
    pppoe_ip = db.Column(db.String(32), nullable=False, default="")

    # Personal info
    fullname = db.Column(db.String(45), nullable=False)
    address = db.Column(db.Text, nullable=True)
    city = db.Column(db.String(255), nullable=True)
    district = db.Column(db.String(255), nullable=True)
    state = db.Column(db.String(255), nullable=True)
    zip = db.Column(db.String(10), nullable=True)
    phonenumber = db.Column(db.String(20), nullable=True, default="0")
    email = db.Column(db.String(128), nullable=False, default="")
    coordinates = db.Column(db.String(50), nullable=False, default="")

    # Account classification
    account_type = db.Column(
        db.Enum("Business", "Personal", name="account_type_enum"),
        default="Personal",
    )
    service_type = db.Column(
        db.Enum("Hotspot", "PPPoE", "Others", name="service_type_enum"),
        default="Others",
    )

    # Balance & renewal
    balance = db.Column(db.Numeric(15, 2), nullable=False, default=Decimal("0.00"))
    auto_renewal = db.Column(db.Boolean, nullable=False, default=True)

    # Status
    status = db.Column(
        db.Enum(
            "Active", "Banned", "Disabled", "Inactive", "Limited", "Suspended",
            name="customer_status_enum",
        ),
        nullable=False,
        default="Active",
    )

    # Tracking
    created_by = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    last_login = db.Column(db.DateTime, nullable=True)

    # Relationships
    recharges = db.relationship("UserRecharge", backref="customer", lazy="dynamic")
    custom_fields = db.relationship("CustomerField", backref="customer", lazy="dynamic")
    inbox_messages = db.relationship("CustomerInbox", backref="customer", lazy="dynamic")

    @property
    def is_active_account(self):
        return self.status == "Active"

    @property
    def balance_as_decimal(self):
        """Always return balance as Decimal for safe arithmetic."""
        return Decimal(str(self.balance)) if self.balance else Decimal("0.00")

    @property
    def active_subscription(self):
        """Get the currently active recharge/subscription."""
        return self.recharges.filter_by(status='on').first()

    def __repr__(self):
        return f"<Customer {self.username} [{self.status}]>"
