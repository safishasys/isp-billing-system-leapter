"""
FreeRADIUS Models
Standard schema for FreeRADIUS (3.x) integration.
"""

from app.extensions import db

class RadCheck(db.Model):
    """User authentication attributes (password)."""
    __tablename__ = "radcheck"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(64), nullable=False, default="", index=True)
    attribute = db.Column(db.String(64), nullable=False, default="")
    op = db.Column(db.String(2), nullable=False, default="==")
    value = db.Column(db.String(253), nullable=False, default="")

    def __repr__(self):
        return f"<RadCheck {self.username} {self.attribute}={self.value}>"


class RadReply(db.Model):
    """User authorization attributes (reply items like IP, time limit)."""
    __tablename__ = "radreply"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(64), nullable=False, default="", index=True)
    attribute = db.Column(db.String(64), nullable=False, default="")
    op = db.Column(db.String(2), nullable=False, default="=")
    value = db.Column(db.String(253), nullable=False, default="")

    def __repr__(self):
        return f"<RadReply {self.username} {self.attribute}={self.value}>"


class RadUserGroup(db.Model):
    """Mapping users to groups (Plans)."""
    __tablename__ = "radusergroup"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(64), nullable=False, default="", index=True)
    groupname = db.Column(db.String(64), nullable=False, default="")
    priority = db.Column(db.Integer, nullable=False, default=1)

    def __repr__(self):
        return f"<RadUserGroup {self.username} -> {self.groupname}>"


class RadGroupReply(db.Model):
    """Group authorization attributes (Plan details like Rate-Limit)."""
    __tablename__ = "radgroupreply"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    groupname = db.Column(db.String(64), nullable=False, default="", index=True)
    attribute = db.Column(db.String(64), nullable=False, default="")
    op = db.Column(db.String(2), nullable=False, default="=")
    value = db.Column(db.String(253), nullable=False, default="")

    def __repr__(self):
        return f"<RadGroupReply {self.groupname} {self.attribute}={self.value}>"


class RadGroupCheck(db.Model):
    """Group authentication attributes."""
    __tablename__ = "radgroupcheck"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    groupname = db.Column(db.String(64), nullable=False, default="", index=True)
    attribute = db.Column(db.String(64), nullable=False, default="")
    op = db.Column(db.String(2), nullable=False, default="==")
    value = db.Column(db.String(253), nullable=False, default="")

    def __repr__(self):
        return f"<RadGroupCheck {self.groupname}>"
