"""
Bandwidth model — maps to tbl_bandwidth.
Speed profiles assigned to plans.
"""

from app.extensions import db


class Bandwidth(db.Model):
    __tablename__ = "tbl_bandwidth"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name_bw = db.Column(db.String(255), nullable=False)
    rate_down = db.Column(db.Integer, nullable=False)
    rate_down_unit = db.Column(
        db.Enum("Kbps", "Mbps", name="rate_down_unit_enum"),
        nullable=False,
    )
    rate_up = db.Column(db.Integer, nullable=False)
    rate_up_unit = db.Column(
        db.Enum("Kbps", "Mbps", name="rate_up_unit_enum"),
        nullable=False,
    )
    burst = db.Column(db.String(128), nullable=False, default="")

    @property
    def display_name(self):
        return f"{self.rate_down}{self.rate_down_unit}/{self.rate_up}{self.rate_up_unit}"

    def __repr__(self):
        return f"<Bandwidth {self.name_bw}>"
