"""
Admin Billing Routes
Recharge customer manually.
"""

from flask import request, flash, redirect, url_for, render_template

from app.blueprints.admin import admin_bp
from app.utils.decorators import admin_required
from app.services.billing import BillingService
from app.models.customer import Customer
from app.models.plan import Plan
from app.models.router import Router

@admin_bp.route("/billing/recharge", methods=["GET", "POST"])
@admin_required
def billing_recharge():
    """Manual recharge page."""
    if request.method == "POST":
        customer_id = int(request.form.get("customer_id"))
        plan_id = int(request.form.get("plan_id"))
        router_name = request.form.get("router")
        
        success, msg = BillingService.recharge_customer(
            customer_id=customer_id,
            plan_id=plan_id,
            router_name=router_name,
            method="Admin Panel"
        )
        
        if success:
            flash(msg, "success")
            return redirect(url_for("admin.customers_list"))
        else:
            flash(msg, "error")
    
    # For GET, we might want to pre-select a customer if `customer_id` is passed
    pre_customer_id = request.args.get("customer_id")
    
    customers = Customer.query.filter_by(status="Active").all()
    plans = Plan.query.filter_by(enabled=True).all()
    routers = Router.query.filter_by(enabled=True).all()
    
    return render_template(
        "admin/recharge.html",
        customers=customers,
        plans=plans,
        routers=routers,
        pre_customer_id=int(pre_customer_id) if pre_customer_id else None
    )
