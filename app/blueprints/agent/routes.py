"""
Agent Blueprint
Provides interface for Resellers/Agents.
"""

from flask import render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
# Use the centrally defined 'agent_bp'
from app.blueprints.agent import agent_bp
from app.utils.decorators import sales_required
from app.models.transaction import Transaction
from app.models.customer import Customer

@agent_bp.route("/dashboard")
@sales_required
def dashboard():
    """Agent Dashboard."""
    
    # Calculate stats for THIS agent
    my_sales_today = Transaction.query.filter_by(admin_id=current_user.id).count() # Placeholder logic
    # Real logic: sum(price) today
    
    recent_tx = Transaction.query.filter_by(admin_id=current_user.id).order_by(Transaction.id.desc()).limit(5).all()
    
    return render_template("agent/dashboard.html", 
        sales_today=my_sales_today,
        recent_tx=recent_tx
    )

# Note: More routes (sales, customers) are imported in __init__.py
