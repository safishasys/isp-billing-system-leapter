"""
Widget model — maps to tbl_widgets.
Dashboard widget configuration per user role.
"""

from app.extensions import db


class Widget(db.Model):
    __tablename__ = "tbl_widgets"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    orders = db.Column(db.Integer, nullable=False, default=99)
    position = db.Column(db.SmallInteger, nullable=False, default=1)
    # Position: 1=top, 2=left, 3=right, 4=bottom
    user = db.Column(
        db.Enum("Admin", "Agent", "Sales", "Customer", name="widget_user_enum"),
        nullable=False,
        default="Admin",
    )
    enabled = db.Column(db.Boolean, nullable=False, default=True)
    title = db.Column(db.String(64), nullable=False)
    widget = db.Column(db.String(64), nullable=False, default="")
    content = db.Column(db.Text, nullable=False, default="")

    def __repr__(self):
        return f"<Widget {self.widget} [{self.user}]>"
