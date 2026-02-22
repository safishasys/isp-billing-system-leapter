"""
Auth Routes — Login / Logout
Layer 2: Logic Layer (Routes -> Service -> Models)

Connects forms to AuthService.
"""

from flask import render_template, redirect, url_for, flash, request, make_response
from flask_login import login_user, logout_user, login_required, current_user

from app.blueprints.auth import auth_bp
from app.extensions import limiter, db
from app.services.auth import AuthService
from app.models.log import Log
from app.models.user import User
from app.auth_bridge import AuthBridge 

@auth_bp.route("/login", methods=["GET", "POST"])
@limiter.limit("5 per minute")
def login():
    """Admin/Staff login page."""
    if current_user.is_authenticated:
        return redirect(url_for("admin.dashboard"))

    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        user, error = AuthService.authenticate_admin(username, password)

        if user:
            login_user(user)
            # Log successful login
            Log.add("Admin", f"User {username} logged in", user.id, request.remote_addr)
            flash(f"Welcome back, {user.fullname}!", "success")
            
            # Create JWT
            token = AuthBridge.create_access_token(user.id, user.username, "admin")
            
            resp = make_response(redirect(url_for("admin.dashboard")))
            resp.set_cookie("nuxbill_jwt", token, httponly=True, samesite="Lax")
            return resp
        
        else:
            flash(error, "error")

    return render_template("auth/login.html")


@auth_bp.route("/logout")
@login_required
def logout():
    """Log out the current user."""
    # Log logout action
    user_id = current_user.id
    username = current_user.username
    Log.add("Admin", f"User {username} logged out", user_id, request.remote_addr)

    logout_user()
    flash("You have been logged out.", "success")
    
    resp = make_response(redirect(url_for("auth.login")))
    resp.delete_cookie("nuxbill_jwt")
    return resp


@auth_bp.route("/customer/login", methods=["GET", "POST"])
@limiter.limit("5 per minute")
def customer_login():
    """Customer login page."""
    if current_user.is_authenticated:
         # If already logged in as admin, logout? Or redirect to admin dashboard?
         # Or if customer, redirect to customer dashboard.
         # For simplicity, if is_authenticated and IS a customer:
         from app.models.customer import Customer
         if isinstance(current_user, Customer):
             return redirect(url_for("customer.dashboard"))
         else:
             # Admin trying to access customer login... maybe redirect to admin dashboard?
             return redirect(url_for("admin.dashboard"))

    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        customer, error = AuthService.authenticate_customer(username, password)

        if customer:
            login_user(customer)
            # Log login
            Log.add("Customer", f"Customer {username} logged in", customer.id, request.remote_addr)
            flash(f"Welcome back, {customer.fullname}!", "success")
            
            # Create JWT
            token = AuthBridge.create_access_token(customer.id, customer.username, "customer")
            
            resp = make_response(redirect(url_for("customer.dashboard")))
            resp.set_cookie("nuxbill_jwt", token, httponly=True, samesite="Lax")
            return resp
        else:
            flash(error, "error")

    return render_template("auth/customer_login.html")
