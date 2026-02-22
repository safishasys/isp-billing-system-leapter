"""
AppConfig model — maps to tbl_appconfig.
Key-value store for system settings (company name, currency, timezone, etc.).
"""

from app.extensions import db


class AppConfig(db.Model):
    __tablename__ = "tbl_appconfig"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    setting = db.Column(db.Text, nullable=False)
    value = db.Column(db.Text, nullable=True)

    @staticmethod
    def get_value(key, default=None):
        """Retrieve a config value by key name."""
        row = AppConfig.query.filter_by(setting=key).first()
        return row.value if row else default

    @staticmethod
    def set_value(key, value):
        """Set a config value. Creates if not exists."""
        row = AppConfig.query.filter_by(setting=key).first()
        if row:
            row.value = value
        else:
            row = AppConfig(setting=key, value=value)
            db.session.add(row)
        db.session.commit()

    @staticmethod
    def get_all_as_dict():
        """Return all config as a dictionary."""
        rows = AppConfig.query.all()
        return {row.setting: row.value for row in rows}

    def __repr__(self):
        return f"<AppConfig {self.setting}={self.value}>"
