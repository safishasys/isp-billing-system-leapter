"""
Agent Customer Routes
Simplified "New Customer" flow for field agents.
"""

from flask import render_template, request, flash, redirect, url_for
from flask_login import current_user
from app.blueprints.agent import agent_bp
from app.utils.decorators import sales_required
from app.models.customer import Customer
from app.models.plan import Plan
from app.extensions import db
from app.services.auth import AuthService

@agent_bp.route("/customers/add", methods=["GET", "POST"])
@sales_required
def customer_add():
    """Field Registration Form."""
    
    if request.method == "POST":
        try:
            username = request.form.get("username")
            password = request.form.get("password")
            fullname = request.form.get("fullname")
            phone = request.form.get("phone")
            address = request.form.get("address")
            
            # Validation
            if Customer.query.filter_by(username=username).first():
                flash("Username already exists.", "error")
                return redirect(url_for("agent.customer_add"))

            # Hash Password
            hashed_pw = AuthService.hash_password(password)
            
            customer = Customer(
                username=username,
                password=hashed_pw,
                fullname=fullname,
                phonenumber=phone,
                address=address,
                status="Active",
                balance=0.00,
                created_by=current_user.id # Track who sold this customer
            )
            
            db.session.add(customer)
            db.session.commit()
            
            flash(f"Customer {username} registered successfully!", "success")
            return redirect(url_for("agent.dashboard"))
            
        except Exception as e:
            db.session.rollback()
            flash(f"Error: {str(e)}", "error")
            
    # GET: Show form
    return render_template("agent/customer_add.html")
