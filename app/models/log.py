"""
Log model — maps to tbl_logs.
Audit trail for all admin/system actions.
"""

from datetime import datetime

from app.extensions import db


class Log(db.Model):
    __tablename__ = "tbl_logs"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    date = db.Column(db.DateTime, nullable=True, default=datetime.utcnow)
    type = db.Column(db.String(50), nullable=False)  # e.g., 'Admin', 'Customer', 'System'
    description = db.Column(db.Text, nullable=False)
    userid = db.Column(db.Integer, nullable=False)
    ip = db.Column(db.Text, nullable=False)

    @staticmethod
    def add(log_type, description, user_id, ip_address):
        """Create an audit log entry."""
        entry = Log(
            type=log_type,
            description=description,
            userid=user_id,
            ip=ip_address,
        )
        db.session.add(entry)
        db.session.commit()
        return entry

    def __repr__(self):
        return f"<Log [{self.type}] {self.description[:50]}>"
