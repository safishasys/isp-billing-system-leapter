"""
CustomerInbox model — maps to tbl_customers_inbox.
In-app messaging system for customers.
"""

from app.extensions import db


class CustomerInbox(db.Model):
    __tablename__ = "tbl_customers_inbox"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("tbl_customers.id"), nullable=False, index=True)
    date_created = db.Column(db.DateTime, nullable=False)
    date_read = db.Column(db.DateTime, nullable=True)
    subject = db.Column(db.String(64), nullable=False)
    body = db.Column(db.Text, nullable=True)
    from_ = db.Column("from", db.String(8), nullable=False, default="System")
    admin_id = db.Column(db.Integer, nullable=False, default=0)

    @property
    def is_read(self):
        return self.date_read is not None

    def __repr__(self):
        return f"<CustomerInbox {self.subject} [{'read' if self.is_read else 'unread'}]>"
