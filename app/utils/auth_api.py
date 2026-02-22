"""
API Authentication Utility (JWT)
Handles Token Generation and Verification for REST API.
"""

import jwt
import datetime
from functools import wraps
from flask import request, jsonify, current_app
from app.models.customer import Customer
from app.models.user import User

def generate_token(user_id, role="Customer", expiry_hours=24):
    """Generate a JWT token for a user."""
    payload = {
        "sub": user_id,
        "role": role,
        "iat": datetime.datetime.utcnow(),
        "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=expiry_hours)
    }
    
    # Use app secret key
    secret = current_app.config.get("SECRET_KEY", "dev-secret")
    token = jwt.encode(payload, secret, algorithm="HS256")
    return token

def decode_token(token):
    """Decode a JWT token. Returns payload or None."""
    try:
        secret = current_app.config.get("SECRET_KEY", "dev-secret")
        payload = jwt.decode(token, secret, algorithms=["HS256"])
        return payload
    except jwt.ExpiredSignatureError:
        return None # Expired
    except jwt.InvalidTokenError:
        return None # Invalid

def api_login_required(f):
    """Decorator to protect API routes with JWT."""
    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get("Authorization")
        
        if not auth_header:
            return jsonify({"status": "error", "message": "Missing Authorization Header"}), 401
            
        try:
            # Format: "Bearer <token>"
            parts = auth_header.split()
            if len(parts) != 2 or parts[0].lower() != "bearer":
                return jsonify({"status": "error", "message": "Invalid Authorization Header format. Use 'Bearer <token>'"}), 401
                
            token = parts[1]
            payload = decode_token(token)
            
            if not payload:
                return jsonify({"status": "error", "message": "Invalid or Expired Token"}), 401
                
            # Attach user to request context (g object or similar)
            # For simplicity, we can pass user_id via kwargs or just fetch user here
            
            # Fetch user based on role
            role = payload.get("role")
            user_id = payload.get("sub")
            
            current_api_user = None
            if role == "Customer":
                current_api_user = Customer.query.get(user_id)
            else:
                current_api_user = User.query.get(user_id)
                
            if not current_api_user:
                return jsonify({"status": "error", "message": "User not found"}), 401
                
            # Stash in flask global 'g'
            from flask import g
            g.current_api_user = current_api_user
            g.current_api_role = role
            
        except Exception as e:
            return jsonify({"status": "error", "message": f"Auth Error: {str(e)}"}), 401
            
        return f(*args, **kwargs)
        
    return decorated
