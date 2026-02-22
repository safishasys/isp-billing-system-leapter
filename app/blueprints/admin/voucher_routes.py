"""
Admin Voucher Routes
List, Generate, Print, Delete vouchers.
"""

from flask import render_template, request, flash, redirect, url_for, Response
from flask_login import login_required, current_user

from app.blueprints.admin import admin_bp
from app.utils.decorators import admin_required, sales_required
from app.models.voucher import Voucher
from app.models.plan import Plan
from app.models.router import Router
from app.models.app_config import AppConfig
from app.services.voucher import VoucherService
from app.extensions import db

@admin_bp.route("/vouchers")
@sales_required
def vouchers_list():
    """List unused vouchers."""
    page = request.args.get("page", 1, type=int)
    search = request.args.get("search", "")
    
    query = Voucher.query.filter_by(status="unused")
    
    if search:
        query = query.filter(Voucher.code.like(f"%{search}%"))
        
    pagination = query.order_by(Voucher.id.desc()).paginate(page=page, per_page=20)
    
    # Get plans/routers for generation modal
    plans = Plan.query.filter_by(enabled=True).all()
    routers = Router.query.filter_by(enabled=True).all()
    
    return render_template(
        "admin/vouchers.html",
        pagination=pagination,
        search=search,
        plans=plans,
        routers=routers
    )

@admin_bp.route("/vouchers/generate", methods=["POST"])
@admin_required
def vouchers_generate():
    """Generate a batch of vouchers."""
    try:
        plan_id = int(request.form.get("plan_id"))
        router_name = request.form.get("router")
        count = int(request.form.get("count", 10))
        prefix = request.form.get("prefix", "")
        # Handle length properly
        try:
            length = int(request.form.get("length", 12))
        except ValueError:
            length = 12

        if count > 500:
            flash("Max 500 vouchers per batch.", "warning")
            return redirect(url_for("admin.vouchers_list"))
            
        count, batch = VoucherService.generate_batch(
            plan_id=plan_id,
            router_name=router_name,
            count=count,
            prefix=prefix,
            length=length,
            generated_by=current_user.id
        )
        
        if count > 0:
            flash(f"Successfully generated {count} vouchers.", "success")
        else:
            flash("Failed to generate vouchers.", "error")
            
    except Exception as e:
        flash(f"Error: {str(e)}", "error")
        
    return redirect(url_for("admin.vouchers_list"))

@admin_bp.route("/vouchers/delete/<int:id>", methods=["POST"])
@admin_required
def voucher_delete(id):
    """Delete a single voucher."""
    v = Voucher.query.get_or_404(id)
    if v.status == "used":
        flash("Cannot delete used voucher.", "error")
    else:
        db.session.delete(v)
        db.session.commit()
        flash("Voucher deleted.", "success")
    return redirect(url_for("admin.vouchers_list"))

@admin_bp.route("/vouchers/print/<int:id>")
@sales_required
def voucher_print(id):
    """Print a single voucher (Thermal layout)."""
    v = Voucher.query.get_or_404(id)
    company_name = AppConfig.get_value("CompanyName", "NuxBill Wi-Fi")
    
    return render_template("admin/print_voucher.html", vouchers=[v], config_company_name=company_name)
