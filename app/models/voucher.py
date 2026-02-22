"""
Voucher model — maps to tbl_voucher.
Prepaid voucher codes for Hotspot/PPPoE activation.
"""

from datetime import datetime

from app.extensions import db


class Voucher(db.Model):
    __tablename__ = "tbl_voucher"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    type = db.Column(
        db.Enum("Hotspot", "PPPOE", name="voucher_type_enum"),
        nullable=False,
    )
    routers = db.Column(db.String(32), nullable=False)
    id_plan = db.Column(db.Integer, db.ForeignKey("tbl_plans.id"), nullable=False)
    code = db.Column(db.String(55), nullable=False, unique=True, index=True)
    user = db.Column(db.String(45), nullable=False, default="")
    status = db.Column(db.String(25), nullable=False, default="unused")
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    used_date = db.Column(db.DateTime, nullable=True)
    used_by_mac = db.Column(db.String(50), nullable=True)
    generated_by = db.Column(db.Integer, nullable=False, default=0)

    @property
    def is_unused(self):
        return self.status == "unused"

    @property
    def expiry_date(self):
        """Calculate expiration date based on used_date and plan validity."""
        if self.status != "used" or not self.used_date or not self.plan:
            return None
        
        plan = self.plan
        val = plan.validity
        unit = plan.validity_unit
        
        from datetime import timedelta
        delta = timedelta(0)
        
        if unit == "Mins":
            delta = timedelta(minutes=val)
        elif unit == "Hrs":
            delta = timedelta(hours=val)
        elif unit == "Days":
            delta = timedelta(days=val)
        elif unit == "Months":
            delta = timedelta(days=val*30) # Approx
            
        return self.used_date + delta

    @property
    def is_expired(self):
        exp = self.expiry_date
        if not exp:
            return False # Unused or invalid state
        return datetime.utcnow() > exp

    @property
    def is_valid(self):
        if self.status == "unused":
            return True
        if self.status == "used" and not self.is_expired:
            return True
        return False

    def __repr__(self):
        return f"<Voucher {self.code} [{self.status}]>"
