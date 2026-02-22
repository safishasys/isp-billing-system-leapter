"""
Meta model — maps to tbl_meta.
Generic metadata store — adds arbitrary key-value pairs to any table row.
"""

from app.extensions import db


class Meta(db.Model):
    __tablename__ = "tbl_meta"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    tbl = db.Column(db.String(32), nullable=False)  # Table name reference
    tbl_id = db.Column(db.Integer, nullable=False)  # Row ID in referenced table
    name = db.Column(db.String(32), nullable=False)
    value = db.Column(db.Text, nullable=True)

    @staticmethod
    def get_meta(table_name, row_id, key, default=None):
        """Get a metadata value for a specific table row."""
        row = Meta.query.filter_by(tbl=table_name, tbl_id=row_id, name=key).first()
        return row.value if row else default

    @staticmethod
    def set_meta(table_name, row_id, key, value):
        """Set a metadata value for a specific table row."""
        row = Meta.query.filter_by(tbl=table_name, tbl_id=row_id, name=key).first()
        if row:
            row.value = value
        else:
            row = Meta(tbl=table_name, tbl_id=row_id, name=key, value=value)
            db.session.add(row)
        db.session.commit()

    def __repr__(self):
        return f"<Meta {self.tbl}[{self.tbl_id}].{self.name}={self.value}>"
