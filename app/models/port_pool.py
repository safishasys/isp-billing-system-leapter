"""
PortPool model — maps to tbl_port_pool.
Public IP / port pool management.
"""

from app.extensions import db


class PortPool(db.Model):
    __tablename__ = "tbl_port_pool"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    public_ip = db.Column(db.String(40), nullable=False)
    port_name = db.Column(db.String(40), nullable=False)
    range_port = db.Column(db.String(40), nullable=False)
    routers = db.Column(db.String(40), nullable=False)

    def __repr__(self):
        return f"<PortPool {self.public_ip}:{self.port_name}>"
