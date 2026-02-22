"""
API Blueprint — REST API & Webhooks
"""

from flask import Blueprint
from app.extensions import csrf

# Create blueprint
api_bp = Blueprint("api", __name__)

# EXEMPT API from CSRF protection (JWT or stateless)
csrf.exempt(api_bp)

from app.blueprints.api import routes  # noqa: E402, F401
from app.blueprints.api import routes_auth  # noqa: E402, F401
from app.blueprints.api import routes_customer  # noqa: E402, F401
from app.blueprints.api import mpesa_routes  # noqa: E402, F401
