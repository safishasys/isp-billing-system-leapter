"""
Admin Routes — Dashboard & Management
Sprint 2 Implementation.
"""

from flask import render_template, jsonify, request
from flask_login import login_required

from app.blueprints.admin import admin_bp
from app.utils.decorators import admin_required
from app.services.dashboard import DashboardService

@admin_bp.route("/")
@admin_bp.route("/dashboard")
@admin_required
def dashboard():
    """Admin dashboard — overview of system stats."""
    
    # Fetch stats
    stats = DashboardService.get_quick_stats()
    recent_logs = DashboardService.get_recent_logs()
    recent_recharges = DashboardService.get_recent_recharges()
    
    from datetime import datetime
    current_time_str = datetime.now().strftime("%A, %d %B %Y")
    
    # We pass data to template
    return render_template(
        "admin/dashboard.html",
        stats=stats,
        recent_logs=recent_logs,
        recent_recharges=recent_recharges,
        current_time_str=current_time_str
    )

@admin_bp.route("/dashboard/chart-data")
@admin_required
def dashboard_chart_data():
    """HTMX/AJAX endpoint for chart data."""
    chart_type = request.args.get('type')
    
    if chart_type == 'finance':
        data = DashboardService.get_financial_chart_data()
    elif chart_type == 'packages':
        data = DashboardService.get_package_distribution_data()
    elif chart_type == 'growth':
        data = DashboardService.get_customer_growth_data()
    else:
        # Default revenue chart
        data = DashboardService.get_revenue_chart_data(days=7)
        
    return jsonify(data)
