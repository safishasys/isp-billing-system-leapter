from flask import Blueprint

hotspot_bp = Blueprint("hotspot", __name__, template_folder="../../../templates/hotspot")

from app.blueprints.hotspot import routes
from app.blueprints.hotspot import device_routes
