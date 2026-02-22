"""
Agent Blueprint Init
"""
from flask import Blueprint

agent_bp = Blueprint("agent", __name__, template_folder="templates")

# Import routes to register them with the blueprint
from app.blueprints.agent import routes
from app.blueprints.agent import auth_routes
from app.blueprints.agent import customer_routes
from app.blueprints.agent import recharge_routes
