"""
Router model — maps to tbl_routers.
MikroTik router connections managed by the billing system.
"""

from app.extensions import db


class Router(db.Model):
    __tablename__ = "tbl_routers"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(32), nullable=False, unique=True)
    ip_address = db.Column(db.String(128), nullable=False)
    username = db.Column(db.String(50), nullable=False)
    password = db.Column(db.String(60), nullable=False)  # Fernet-encrypted at rest
    description = db.Column(db.String(256), nullable=True)
    coordinates = db.Column(db.String(50), nullable=False, default="")
    status = db.Column(
        db.Enum("Online", "Offline", name="router_status_enum"),
        default="Online",
    )
    last_seen = db.Column(db.DateTime, nullable=True)
    coverage = db.Column(db.String(8), nullable=False, default="0")
    enabled = db.Column(db.Boolean, nullable=False, default=True)

    @property
    def ip_and_port(self):
        """Parse ip_address which may contain ':port'."""
        if ":" in self.ip_address:
            parts = self.ip_address.split(":", 1)
            return parts[0], int(parts[1])
        return self.ip_address, 8728

    @property
    def is_online(self):
        return self.status == "Online"

    def __repr__(self):
        return f"<Router {self.name} [{self.status}] {self.ip_address}>"
