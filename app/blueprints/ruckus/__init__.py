from flask import Blueprint

ruckus_bp = Blueprint('ruckus', __name__, template_folder='../../templates/hotspot')

from app.blueprints.ruckus import routes
