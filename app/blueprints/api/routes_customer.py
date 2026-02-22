"""
API Customer Routes
Self-Service Operations (Profile, Plans, Purchase).
Protected by JWT.
"""

from flask import request, jsonify, g
from app.blueprints.api import api_bp
from app.utils.auth_api import api_login_required
from app.models.plan import Plan
from app.services.mpesa import MpesaService
from app.models.customer import Customer
from app.extensions import db

@api_bp.route("/customer/profile", methods=["GET"])
@api_login_required
def get_profile():
    """Get Customer Profile & Balance."""
    # current_api_user is in g (from decorator)
    user = g.current_api_user
    
    if not isinstance(user, Customer):
         return jsonify({"status": "error", "message": "Endpoint for customers only"}), 403

    return jsonify({
        "status": "success",
        "data": {
            "id": user.id,
            "username": user.username,
            "fullname": user.fullname,
            "balance": str(user.balance),
            "status": user.status,
            "phone": user.phonenumber
        }
    })

@api_bp.route("/customer/plans", methods=["GET"])
@api_login_required
def get_plans():
    """List available plans."""
    plans = Plan.query.filter_by(enabled=True).all()
    data = []
    for p in plans:
        data.append({
            "id": p.id,
            "name": p.name_plan,
            "price": str(p.price),
            "validity": f"{p.validity} {p.validity_unit}",
            "type": p.type
        })
        
    return jsonify({"status": "success", "data": data})

@api_bp.route("/customer/buy", methods=["POST"])
@api_login_required
def buy_plan():
    """Initiate M-PESA STK Push for Plan."""
    user = g.current_api_user
    if not isinstance(user, Customer):
         return jsonify({"status": "error", "message": "Endpoint for customers only"}), 403
         
    data = request.get_json() or {}
    plan_id = data.get("plan_id")
    phone = data.get("phone", user.phonenumber) # Default to profile phone
    
    if not plan_id:
        return jsonify({"status": "error", "message": "Missing plan_id"}), 400
        
    plan = Plan.query.get(plan_id)
    if not plan:
        return jsonify({"status": "error", "message": "Invalid Plan"}), 400
        
    # Initiate STK Push
    try:
        success, msg, checkout_id = MpesaService.initiate_stk_push(
            customer_id=user.id,
            plan_id=plan.id,
            phone_number=phone
        )
        
        if success:
            return jsonify({
                "status": "success",
                "message": msg,
                "data": {"checkout_id": checkout_id}
            })
        else:
            return jsonify({
                "status": "error",
                "message": msg
            }), 400
            
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500
