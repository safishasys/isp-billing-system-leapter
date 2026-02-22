"""
Admin Blueprint — Dashboard & Management
"""

from flask import Blueprint

admin_bp = Blueprint("admin", __name__, template_folder="templates")

from app.blueprints.admin import routes  # noqa: E402, F401
from app.blueprints.admin import customer_routes  # noqa: E402, F401
from app.blueprints.admin import voucher_routes  # noqa: E402, F401
from app.blueprints.admin import billing_routes
from app.blueprints.admin import finance_routes
from app.blueprints.admin import settings_routes  # noqa: E402, F401
from app.blueprints.admin import plan_routes  # noqa: E402, F401
from app.blueprints.admin import router_routes  # noqa: E402, F401
