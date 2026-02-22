"""
Coupon model — maps to tbl_coupons.
Discount codes with fixed or percentage discounts.
"""

from datetime import datetime

from app.extensions import db


class Coupon(db.Model):
    __tablename__ = "tbl_coupons"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    code = db.Column(db.String(50), nullable=False, unique=True, index=True)
    type = db.Column(
        db.Enum("fixed", "percent", name="coupon_type_enum"),
        nullable=False,
    )
    value = db.Column(db.Numeric(10, 2), nullable=False)
    description = db.Column(db.Text, nullable=False)
    max_usage = db.Column(db.Integer, nullable=False, default=1)
    usage_count = db.Column(db.Integer, nullable=False, default=0)
    status = db.Column(
        db.Enum("active", "inactive", name="coupon_status_enum"),
        nullable=False,
    )
    min_order_amount = db.Column(db.Numeric(10, 2), nullable=False)
    max_discount_amount = db.Column(db.Numeric(10, 2), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    @property
    def is_valid(self):
        """Check if coupon is currently usable."""
        now = datetime.utcnow().date()
        return (
            self.status == "active"
            and self.usage_count < self.max_usage
            and self.start_date <= now <= self.end_date
        )

    def __repr__(self):
        return f"<Coupon {self.code} [{self.type}] {self.value}>"
