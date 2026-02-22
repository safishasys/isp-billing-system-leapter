"""
User model — maps to tbl_users.
Admin/staff accounts (SuperAdmin, Admin, Report, Agent, Sales).
NOT customer accounts — those are in tbl_customers.
"""

from datetime import datetime

from flask_login import UserMixin

from app.extensions import db


class User(UserMixin, db.Model):
    __tablename__ = "tbl_users"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    root = db.Column(db.Integer, nullable=False, default=0)  # Sub-account parent
    photo = db.Column(db.String(128), nullable=False, default="/admin.default.png")
    username = db.Column(db.String(45), nullable=False, default="", unique=True)
    fullname = db.Column(db.String(45), nullable=False, default="")
    password = db.Column(db.String(255), nullable=False)  # bcrypt (widened from 64)
    phone = db.Column(db.String(32), nullable=False, default="")
    email = db.Column(db.String(128), nullable=False, default="")
    city = db.Column(db.String(64), nullable=False, default="")
    subdistrict = db.Column(db.String(64), nullable=False, default="")
    ward = db.Column(db.String(64), nullable=False, default="")
    user_type = db.Column(
        db.Enum("SuperAdmin", "Admin", "Report", "Agent", "Sales", name="user_type_enum"),
        nullable=False,
    )
    status = db.Column(
        db.Enum("Active", "Inactive", name="user_status_enum"),
        nullable=False,
        default="Active",
    )
    data = db.Column(db.Text, nullable=True)
    last_login = db.Column(db.DateTime, nullable=True)
    login_token = db.Column(db.String(40), nullable=True)
    creationdate = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    @property
    def is_superadmin(self):
        return self.user_type == "SuperAdmin"

    @property
    def is_admin(self):
        return self.user_type in ("SuperAdmin", "Admin")

    @property
    def is_agent(self):
        return self.user_type == "Agent"

    @property
    def is_sales(self):
        return self.user_type == "Sales"

    @property
    def is_report(self):
        return self.user_type == "Report"

    @property
    def is_active_account(self):
        return self.status == "Active"

    def __repr__(self):
        return f"<User {self.username} [{self.user_type}]>"
