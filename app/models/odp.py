"""
Odp model — maps to tbl_odps.
Optical Distribution Points for fiber network tracking.
"""

from app.extensions import db


class Odp(db.Model):
    __tablename__ = "tbl_odps"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(32), nullable=False)
    port_amount = db.Column(db.Integer, nullable=False)
    attenuation = db.Column(db.Numeric(15, 2), nullable=False, default=0)
    address = db.Column(db.Text, nullable=False)
    coordinates = db.Column(db.String(50), nullable=False)
    coverage = db.Column(db.Integer, nullable=False, default=0)

    def __repr__(self):
        return f"<Odp {self.name} ports={self.port_amount}>"
