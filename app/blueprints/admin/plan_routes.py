"""
Admin Plan Management Routes
"""

from flask import render_template, request, flash, redirect, url_for
from app.blueprints.admin import admin_bp
from app.utils.decorators import admin_required
from app.models.plan import Plan
from app.extensions import db

@admin_bp.route("/plans")
@admin_required
def plans_list():
    """List all plans with filtering."""
    from app.models.bandwidth import Bandwidth # Lazy import if needed or use relationship
    
    filter_type = request.args.get("type", "all")
    
    # Query builder
    query = Plan.query
    
    if filter_type == "hotspot":
        query = query.filter(Plan.type == "Hotspot")
    elif filter_type == "pppoe":
        query = query.filter(Plan.type == "PPPOE")
        
    plans = query.order_by(Plan.id.desc()).all()
    
    # Counts for tabs
    counts = {
        "all": Plan.query.count(),
        "hotspot": Plan.query.filter(Plan.type == "Hotspot").count(),
        "pppoe": Plan.query.filter(Plan.type == "PPPOE").count(),
        "data": 0, # Placeholder
        "trial": 0 # Placeholder
    }
    
    return render_template(
        "admin/plans.html", 
        plans=plans, 
        counts=counts, 
        current_filter=filter_type
    )

@admin_bp.route("/plans/add", methods=["POST"])
@admin_required
def plan_add():
    """Add a new plan."""
    try:
        name = request.form.get("name_plan")
        price = request.form.get("price")
        validity = request.form.get("validity")
        validity_unit = request.form.get("validity_unit")
        routers = request.form.get("routers")
        
        plan = Plan(
            name_plan=name,
            price=price,
            validity=int(validity),
            validity_unit=validity_unit,
            routers=routers,
            type="Hotspot", # Default for now
            enabled=True,
            id_bw=1 # Default bandwidth profile for MVP
        )
        
        db.session.add(plan)
        db.session.commit()
        flash(f"Plan {name} created.", "success")
        
    except Exception as e:
        db.session.rollback()
        flash(f"Error adding plan: {str(e)}", "error")
        
    return redirect(url_for("admin.plans_list"))

@admin_bp.route("/plans/delete/<int:id>", methods=["POST"])
@admin_required
def plan_delete(id):
    """Delete a plan."""
    plan = Plan.query.get_or_404(id)
    try:
        db.session.delete(plan)
        db.session.commit()
        flash(f"Plan {plan.name_plan} deleted.", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Error deleting plan: {str(e)}", "error")
        
    return redirect(url_for("admin.plans_list"))
