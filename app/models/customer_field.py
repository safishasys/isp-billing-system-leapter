"""
Remaining smaller models — each maps to their respective phpnuxbill table.
"""

from app.extensions import db


class CustomerField(db.Model):
    """Custom fields for customers — maps to tbl_customers_fields."""
    __tablename__ = "tbl_customers_fields"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("tbl_customers.id"), nullable=False, index=True)
    field_name = db.Column(db.String(255), nullable=False)
    field_value = db.Column(db.String(255), nullable=False)

    def __repr__(self):
        return f"<CustomerField {self.field_name}={self.field_value}>"
