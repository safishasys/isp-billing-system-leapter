"""
API Auth Routes
Handles Login and Token Generation.
"""

from flask import request, jsonify
from app.blueprints.api import api_bp
from app.services.auth import AuthService
from app.utils.auth_api import generate_token

@api_bp.route("/auth/login", methods=["POST"])
def api_login():
    """Login and get JWT Token."""
    data = request.get_json(silent=True) or {}
    
    username = data.get("username")
    password = data.get("password")
    
    if not username or not password:
        return jsonify({"status": "error", "message": "Missing username or password"}), 400
        
    # Check Customer
    customer, error = AuthService.authenticate_customer(username, password)
    if customer:
        token = generate_token(customer.id, role="Customer")
        return jsonify({
            "status": "success",
            "message": "Login successful",
            "data": {
                "token": token,
                "user": {
                    "id": customer.id,
                    "username": customer.username,
                    "role": "Customer"
                }
            }
        })
        
    # Check Admin/Agent if not customer?
    # For now, restrict API mainly to Customers (Self-Service App)
    # But if Agent App is needed, include User auth too.
    
    user, error = AuthService.authenticate_admin(username, password)
    if user:
        token = generate_token(user.id, role=user.user_type)
        return jsonify({
            "status": "success",
            "message": "Login successful",
            "data": {
                "token": token,
                "user": {
                    "id": user.id,
                    "username": user.username,
                    "role": user.user_type
                }
            }
        })
        
    return jsonify({"status": "error", "message": "Invalid credentials"}), 401
