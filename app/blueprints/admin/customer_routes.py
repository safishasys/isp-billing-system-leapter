"""
Admin Customer Management Routes
List, Add, Edit, Delete customers.
"""

from flask import render_template, request, flash, redirect, url_for
from flask_login import login_required

from app.blueprints.admin import admin_bp
from app.utils.decorators import admin_required
from app.models.customer import Customer
from app.extensions import db
from app.services.auth import AuthService

@admin_bp.route("/customers")
@admin_required
def customers_list():
    """List all customers with pagination, search, and type filtering."""
    page = request.args.get("page", 1, type=int)
    search = request.args.get("search", "")
    filter_type = request.args.get("type", "all") # all, hotspot, pppoe, paused, offline
    
    from app.models.user_recharge import UserRecharge
    
    # Base Query
    query = Customer.query
    
    # 1. Search
    if search:
        query = query.filter(Customer.username.like(f"%{search}%") | Customer.fullname.like(f"%{search}%"))
        
    # 2. Filter Logic
    if filter_type == "hotspot":
        # Join UserRecharge where active and type is Hotspot
        query = query.join(UserRecharge, Customer.id == UserRecharge.customer_id)\
                     .filter(UserRecharge.status == 'on', UserRecharge.type == 'Hotspot')
    elif filter_type == "pppoe":
        query = query.join(UserRecharge, Customer.id == UserRecharge.customer_id)\
                     .filter(UserRecharge.status == 'on', UserRecharge.type == 'PPPoE')
    elif filter_type == "active":
        # Any active subscription
        query = query.join(UserRecharge, Customer.id == UserRecharge.customer_id)\
                     .filter(UserRecharge.status == 'on')
    elif filter_type == "paused":
        # Check 'status' field in Customer or UserRecharge?
        # Assuming Customer.status = 'Inactive' means paused/expired
        query = query.filter(Customer.status == 'Inactive')
    elif filter_type == "offline":
        # Customers NOT active in UserRecharge (expired or never recharged)
        # OR explicitly offline status
        # For simplicity: Customers without active recharge
        active_subq = db.session.query(UserRecharge.customer_id).filter(UserRecharge.status == 'on').subquery()
        query = query.filter(Customer.id.notin_(active_subq))

    pagination = query.order_by(Customer.id.desc()).paginate(page=page, per_page=20)
    
    # 3. Counts (for tabs)
    # This might be expensive on large datasets, but necessary for the UI
    counts = {
        'all': Customer.query.count(),
        'active': Customer.query.join(UserRecharge, Customer.id == UserRecharge.customer_id)\
                          .filter(UserRecharge.status == 'on').count(),
        'hotspot': Customer.query.join(UserRecharge, Customer.id == UserRecharge.customer_id)\
                          .filter(UserRecharge.status == 'on', UserRecharge.type == 'Hotspot').count(),
        'pppoe': Customer.query.join(UserRecharge, Customer.id == UserRecharge.customer_id)\
                        .filter(UserRecharge.status == 'on', UserRecharge.type == 'PPPoE').count(),
        'paused': Customer.query.filter(Customer.status == 'Inactive').count(),
        # Offline = All - (Hotspot + PPPoE) approximately? Or All - Active
        'offline': Customer.query.filter(Customer.id.notin_(
            db.session.query(UserRecharge.customer_id).filter(UserRecharge.status == 'on')
        )).count()
    }
    
    return render_template("admin/customers.html", pagination=pagination, search=search, counts=counts, current_filter=filter_type)

@admin_bp.route("/customers/add", methods=["POST"])
@admin_required
def customer_add():
    """Add a new customer."""
    try:
        username = request.form.get("username")
        password = request.form.get("password")
        fullname = request.form.get("fullname")
        email = request.form.get("email")
        phone = request.form.get("phone")
        address = request.form.get("address")
        
        # Check if username exists
        if Customer.query.filter_by(username=username).first():
            flash("Username already exists", "error")
            return redirect(url_for("admin.customers_list"))
            
        # Hash password (bcrypt)
        hashed_pw = AuthService.hash_password(password)
        
        customer = Customer(
            username=username,
            password=hashed_pw,
            fullname=fullname,
            email=email,
            phonenumber=phone,
            address=address,
            status="Active",
            balance=0.00
            # TODO: Add other fields
        )
        
        db.session.add(customer)
        db.session.commit()
        
        flash(f"Customer {username} created successfully.", "success")
        
    except Exception as e:
        db.session.rollback()
        flash(f"Error creating customer: {str(e)}", "error")
        
    return redirect(url_for("admin.customers_list"))

@admin_bp.route("/customers/delete/<int:id>", methods=["POST"])
@admin_required
def customer_delete(id):
    """Delete a customer."""
    customer = Customer.query.get_or_404(id)
    try:
        db.session.delete(customer)
        db.session.commit()
        flash(f"Customer {customer.username} deleted.", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Error deleting customer: {str(e)}", "error")
        
    return redirect(url_for("admin.customers_list"))
