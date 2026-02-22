"""
Plan model — maps to tbl_plans.
Internet service packages (Hotspot, PPPoE, Balance top-up).
"""

from decimal import Decimal

from app.extensions import db


class Plan(db.Model):
    __tablename__ = "tbl_plans"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name_plan = db.Column(db.String(40), nullable=False)
    id_bw = db.Column(db.Integer, nullable=False)  # FK → tbl_bandwidth

    # Pricing (stored as varchar in phpnuxbill for currency formatting)
    price = db.Column(db.String(40), nullable=False)
    price_old = db.Column(db.String(40), nullable=False, default="")

    # Service type
    type = db.Column(
        db.Enum("Hotspot", "PPPOE", "Balance", name="plan_type_enum"),
        nullable=False,
    )
    typebp = db.Column(
        db.Enum("Unlimited", "Limited", name="plan_bw_type_enum"),
        nullable=True,
    )

    # Limits
    limit_type = db.Column(
        db.Enum("Time_Limit", "Data_Limit", "Both_Limit", name="limit_type_enum"),
        nullable=True,
    )
    time_limit = db.Column(db.Integer, nullable=True)
    time_unit = db.Column(
        db.Enum("Mins", "Hrs", name="time_unit_enum"),
        nullable=True,
    )
    data_limit = db.Column(db.Integer, nullable=True)
    data_unit = db.Column(
        db.Enum("MB", "GB", name="data_unit_enum"),
        nullable=True,
    )

    # Validity
    validity = db.Column(db.Integer, nullable=False)
    validity_unit = db.Column(
        db.Enum("Mins", "Hrs", "Days", "Months", "Period", name="validity_unit_enum"),
        nullable=False,
    )

    # Network
    shared_users = db.Column(db.Integer, nullable=True)
    routers = db.Column(db.String(32), nullable=False)
    is_radius = db.Column(db.Boolean, nullable=False, default=False)
    pool = db.Column(db.String(40), nullable=True)

    # Expiration behavior
    plan_expired = db.Column(db.Integer, nullable=False, default=0)
    expired_date = db.Column(db.SmallInteger, nullable=False, default=20)

    # State
    enabled = db.Column(db.Boolean, nullable=False, default=True)
    prepaid = db.Column(
        db.Enum("yes", "no", name="prepaid_enum"),
        default="yes",
    )
    plan_type = db.Column(
        db.Enum("Business", "Personal", name="plan_acct_type_enum"),
        default="Personal",
    )

    # MikroTik device handler
    device = db.Column(db.String(32), nullable=False, default="")
    on_login = db.Column(db.Text, nullable=True)
    on_logout = db.Column(db.Text, nullable=True)

    # Relationships
    recharges = db.relationship("UserRecharge", backref="plan", lazy="dynamic")
    vouchers = db.relationship("Voucher", backref="plan", lazy="dynamic")
    
    bandwidth = db.relationship(
        "Bandwidth",
        primaryjoin="foreign(Plan.id_bw) == remote(Bandwidth.id)",
        uselist=False,
        viewonly=True
    )

    @property
    def price_as_decimal(self):
        """Cast varchar price to Decimal for safe arithmetic."""
        try:
            cleaned = str(self.price).replace(",", "").replace(" ", "")
            return Decimal(cleaned)
        except Exception:
            return Decimal("0.00")

    @property
    def is_enabled(self):
        return bool(self.enabled)

    def __repr__(self):
        return f"<Plan {self.name_plan} [{self.type}] ${self.price}>"
