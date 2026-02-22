from flask import render_template, request, flash, redirect, url_for
from flask_login import current_user
from app.blueprints.agent import agent_bp
from app.utils.decorators import sales_required
from app.models.customer import Customer
from app.models.plan import Plan
from app.services.billing import BillingService
from app.extensions import db

@agent_bp.route("/recharge", methods=["GET", "POST"])
@sales_required
def recharge():
    """Agent Cash Recharge."""
    
    if request.method == "POST":
        customer_id = request.form.get("customer_id")
        plan_id = request.form.get("plan_id")
        
        if not customer_id or not plan_id:
            flash("Please select a customer and a plan.", "warning")
            return redirect(url_for("agent.recharge"))
            
        # Get Plan to determine Router
        plan = Plan.query.get(int(plan_id))
        if not plan:
            flash("Invalid plan selected.", "error")
            return redirect(url_for("agent.recharge"))
            
        # Use plan's router. If plan says 'all', we might default to a main router or fail.
        # For this MVP, assume plan.routers holds the target router name.
        router_name = plan.routers

        # Process Recharge
        success, msg = BillingService.recharge_customer(
            customer_id=int(customer_id),
            plan_id=int(plan_id),
            router_name=router_name,
            method="Agent Cash", 
            admin_id=current_user.id # Tag transaction with Agent ID
        )
        
        if success:
            flash(msg, "success")
            return redirect(url_for("agent.dashboard"))
        else:
            flash(msg, "error")

    # GET: Prepare Recharge Form
    # We need a search mechanism or list of recent/all customers
    # For MVP: List active customers (limit 50) + Search
    
    search_query = request.args.get("search", "")
    customers = []
    
    if search_query:
        customers = Customer.query.filter(
            Customer.username.like(f"%{search_query}%") | 
            Customer.phonenumber.like(f"%{search_query}%")
        ).limit(20).all()
    else:
        # Default: Show recent customers added by this agent? Or just empty list to force search
        # Let's show empty list to prevent loading massive DB on mobile
        pass

    plans = Plan.query.filter_by(enabled=True).all()
    
    return render_template("agent/recharge.html", 
        customers=customers, 
        plans=plans, 
        search_query=search_query
    )
