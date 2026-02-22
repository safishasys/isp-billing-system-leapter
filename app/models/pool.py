"""
Pool model — maps to tbl_pool.
IP address pools for MikroTik.
"""

from app.extensions import db


class Pool(db.Model):
    __tablename__ = "tbl_pool"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    pool_name = db.Column(db.String(40), nullable=False)
    local_ip = db.Column(db.String(40), nullable=False, default="")
    range_ip = db.Column(db.String(40), nullable=False)
    routers = db.Column(db.String(40), nullable=False)

    def __repr__(self):
        return f"<Pool {self.pool_name} {self.range_ip}>"
