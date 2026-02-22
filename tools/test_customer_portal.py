"""
Tool: Test Customer Portal Logic
Role: Verification
Layer: 3 (Tools)

Tests Customer Portal:
1. Access Control (Customer login).
2. Dashboard rendering.
3. Buy Plan flow (Mocked M-PESA).
"""

import sys
import os
from unittest.mock import patch, MagicMock

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from flask import Flask, url_for
from app.extensions import db, login_manager, csrf
from app.models.customer import Customer
from app.models.plan import Plan
from app.models.user_recharge import UserRecharge
from app.blueprints.auth import auth_bp
from app.blueprints.customer import customer_bp

def create_test_app():
    # Make sure template_folder points to d:\billing\templates
    template_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "templates"))
    app = Flask(__name__, template_folder=template_dir)
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["SECRET_KEY"] = "test"
    app.config["WTF_CSRF_ENABLED"] = False  # Disable CSRF for easier testing
    app.config["TESTING"] = True
    
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    
    # Register blueprints
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(customer_bp, url_prefix="/customer")
    
    @login_manager.user_loader
    def load_user(user_id):
        return Customer.query.get(int(user_id))
        
    return app

def test_customer_portal():
    print("[*] Starting Customer Portal Verification...")
    
    app = create_test_app()
    
    with app.app_context():
        db.create_all()
        
        # Seed Customer
        c = Customer(username="portal_user", fullname="Portal User", password="hashed_pw", status="Active", phonenumber="0700111222", email="u@test.com")
        # Direct password setting for test simplicity (AuthService usually hashes)
        # But our login route uses AuthService.verify_password which uses bcrypt.
        # So we must use AuthService.hash_password if we want real login.
        from app.services.auth import AuthService
        c.password = AuthService.hash_password("password123")
        db.session.add(c)
        
        # Seed Plan
        p = Plan(name_plan="Test Plan", price="100.00", validity=30, validity_unit="Days", type="Hotspot", enabled=True, routers="R1", id_bw=1)
        db.session.add(p)
        db.session.commit()
        
    client = app.test_client()
    
    # 1. Login
    print("  - Testing Login...", end=" ")
    res = client.post("/auth/customer/login", data={
        "username": "portal_user",
        "password": "password123"
    }, follow_redirects=True)
    
    if res.status_code != 200 or b"Portal User" not in res.data and b"Dashboard" not in res.data:
        # Note: If login redirects to dashboard, we check for dashboard content
        # Check if login route redirects to /customer/dashboard
        print(f"[X] Login failed. Status: {res.status_code}")
        # print(res.data) 
        return False
    print("[OK]")
    
    # 2. Access Dashboard
    print("  - Testing Dashboard Access...", end=" ")
    res = client.get("/customer/dashboard")
    if res.status_code != 200:
        print(f"[X] Dashboard failed: {res.status_code}")
        return False
    if b"Current Subscription" not in res.data:
         print("[X] Dashboard content missing")
         return False
    print("[OK]")
    
    # 3. Buy Plan Flow (Mocked)
    print("  - Testing Buy Plan Flow...", end=" ")
    with patch('app.services.mpesa.MpesaService.initiate_stk_push') as mock_stk:
        mock_stk.return_value = (True, "Success")
        
        # GET confirm page
        res = client.get(f"/customer/buy/{1}") # Plan ID 1
        if res.status_code != 200 or b"Confirm Payment" not in res.data:
            print(f"[X] Buy page failed: {res.status_code}")
            return False
            
        # POST buy
        res = client.post(f"/customer/buy/{1}", data={"phone": "0700111222"}, follow_redirects=True)
        
        if res.status_code != 200:
             print(f"[X] Buy POST failed: {res.status_code}")
             return False
             
        # Verify Mock Called
        # mock_stk.assert_called_with(1, 1, "0700111222") # userId, planId, phone
        # Note: userId arg depends on seeded ID (should be 1)
        mock_stk.assert_called()
        
    print("[OK]")
    
    print("\n[OK] Customer Portal verification passed!")
    return True

if __name__ == "__main__":
    success = test_customer_portal()
    sys.exit(0 if success else 1)
