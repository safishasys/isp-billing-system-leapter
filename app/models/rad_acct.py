"""
RadAcct model — maps to rad_acct.
RADIUS accounting records for session tracking.
"""

from datetime import datetime

from app.extensions import db


class RadAcct(db.Model):
    __tablename__ = "rad_acct"

    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    acctsessionid = db.Column(db.String(64), nullable=False, default="", index=True)
    username = db.Column(db.String(64), nullable=False, default="", index=True)
    realm = db.Column(db.String(128), nullable=False, default="")
    nasid = db.Column(db.String(32), nullable=False, default="")
    nasipaddress = db.Column(db.String(15), nullable=False, default="", index=True)
    nasportid = db.Column(db.String(32), nullable=True)
    nasporttype = db.Column(db.String(32), nullable=True)
    framedipaddress = db.Column(db.String(15), nullable=False, default="", index=True)
    acctsessiontime = db.Column(db.BigInteger, nullable=False, default=0)
    acctinputoctets = db.Column(db.BigInteger, nullable=False, default=0)
    acctoutputoctets = db.Column(db.BigInteger, nullable=False, default=0)
    acctstatustype = db.Column(db.String(32), nullable=True)
    macaddr = db.Column(db.String(50), nullable=False, default="")
    dateAdded = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    @property
    def total_bytes(self):
        return self.acctinputoctets + self.acctoutputoctets

    @property
    def session_duration_minutes(self):
        return self.acctsessiontime / 60 if self.acctsessiontime else 0

    def __repr__(self):
        return f"<RadAcct {self.username} session={self.acctsessionid}>"
