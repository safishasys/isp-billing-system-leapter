"""
MessageLog model — maps to tbl_message_logs.
Log of all sent messages (SMS, Email, WhatsApp, Telegram).
"""

from datetime import datetime

from app.extensions import db


class MessageLog(db.Model):
    __tablename__ = "tbl_message_logs"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    message_type = db.Column(db.String(50), nullable=True)  # email, sms, whatsapp, telegram
    recipient = db.Column(db.String(255), nullable=True)
    message_content = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(50), nullable=True)  # sent, failed, pending
    error_message = db.Column(db.Text, nullable=True)
    sent_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    def __repr__(self):
        return f"<MessageLog {self.message_type} → {self.recipient} [{self.status}]>"
