"""
Main Blueprint
Handles root route and landing pages.
"""

from flask import Blueprint, redirect, url_for

main_bp = Blueprint("main", __name__)

@main_bp.route("/")
def index():
    """Redirect root to Login."""
    # Build a landing page later? for now -> Login
    return redirect(url_for("auth.login"))

@main_bp.route("/favicon.ico")
def favicon():
    """Handle favicon request to stop 404 logs."""
    return "", 204
