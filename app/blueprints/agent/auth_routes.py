"""
Agent Login/Logout Routes
Usually shares the same 'AuthService' but redirects differently.
"""

from flask import render_template, request, flash, redirect, url_for
from flask_login import login_user, logout_user, current_user, login_required

from app.blueprints.agent import agent_bp
from app.services.auth import AuthService
from app.models.user import User

@agent_bp.route("/login", methods=["GET", "POST"])
def login():
    """Agent specific login page."""
    if current_user.is_authenticated:
        if current_user.user_type in ["Agent", "Sales", "Admin", "SuperAdmin"]:
            return redirect(url_for("agent.dashboard"))
        else:
            logout_user() # Wrong role, logout first
            
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        
        # Authenticate using existing AuthService
        user, error = AuthService.authenticate_admin(username, password)
        
        if user:
            if user.user_type not in ["Agent", "Sales", "Admin", "SuperAdmin"]:
                flash("Access Denied: Not an authorized Agent.", "error")
            else:
                login_user(user)
                flash(f"Welcome Agent {user.fullname}!", "success")
                return redirect(url_for("agent.dashboard"))
        else:
            flash(error, "error")
            
    return render_template("auth/agent_login.html")

@agent_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Logged out successfully.", "success")
    return redirect(url_for("agent.login"))
