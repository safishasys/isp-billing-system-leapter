"""
RBAC Decorators
Access control logic for preventing unauthorized access to routes.
"""

from functools import wraps

from flask import abort
from flask_login import current_user

from app.models.user import User


def superadmin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            return abort(401)
        # Assuming current_user is User model instance 
        if not hasattr(current_user, 'user_type') or current_user.user_type != "SuperAdmin":
            return abort(403)
        return f(*args, **kwargs)
    return decorated_function


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            return abort(401)
        if not hasattr(current_user, 'user_type') or current_user.user_type not in ["SuperAdmin", "Admin"]:
            return abort(403)
        return f(*args, **kwargs)
    return decorated_function


def agent_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            return abort(401)
        if not hasattr(current_user, 'user_type') or current_user.user_type not in ["SuperAdmin", "Admin", "Agent"]:
            return abort(403)
        return f(*args, **kwargs)
    return decorated_function


def sales_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            return abort(401)
        if not hasattr(current_user, 'user_type') or current_user.user_type not in ["SuperAdmin", "Admin", "Agent", "Sales"]:
            return abort(403)
        return f(*args, **kwargs)
    return decorated_function


def customer_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            return abort(401)
        # Check if user is Customer model (does not have user_type usually, or is distinctly Customer)
        from app.models.customer import Customer
        if not isinstance(current_user, Customer):
             return abort(403)
        return f(*args, **kwargs)
    return decorated_function
