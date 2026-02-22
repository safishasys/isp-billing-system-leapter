"""
System Initialization Script
Run this ONCE to prepare the database for production/testing.
Creates tables, default admin, and sample data.
"""
import sys
from app import create_app
from app.extensions import db
from app.models.user import User
from app.models.plan import Plan
from app.models.router import Router
from app.models.app_config import AppConfig
from app.services.auth import AuthService

def init_system():
    print("[*] Initializing NuxBill System...")
    app = create_app()
    
    with app.app_context():
        # 1. Create Tables
        print("Creating Database Tables...")
        db.create_all()
        
        # 2. Create Default Admin
        admin = User.query.filter_by(username="admin").first()
        if not admin:
            print("Creating Default Admin (admin/admin)...")
            admin = User(username="admin", fullname="System Administrator", user_type="Admin")
            admin.password = AuthService.hash_password("admin")
            db.session.add(admin)
        else:
            print("Admin user already exists.")
            
        # 3. Create Default Sales Agent
        agent = User.query.filter_by(username="agent").first()
        if not agent:
            print("Creating Default Agent (agent/agent)...")
            agent = User(username="agent", fullname="Field Sales", user_type="Sales")
            agent.password = AuthService.hash_password("agent")
            db.session.add(agent)
            
        # 4. Create Sample Plans
        if Plan.query.count() == 0:
            print("Creating Sample Plans...")
            p1 = Plan(name_plan="1 Hour", type="Hotspot", price="20", time_limit=1, time_unit="Hours", validity=1, validity_unit="Hours")
            p2 = Plan(name_plan="1 Day", type="Hotspot", price="50", time_limit=24, time_unit="Hours", validity=1, validity_unit="Days")
            p3 = Plan(name_plan="Monthly Unlimited", type="PPPoE", price="2500", time_limit=0, time_unit="Mins", validity=30, validity_unit="Days")
            db.session.add_all([p1, p2, p3])
            
        # 5. Create Default Router
        if Router.query.count() == 0:
            print("Creating Default Router (Main Gateway)...")
            r1 = Router(name="Main Gateway", ip_address="192.168.88.1", username="admin", password="password", description="Primary MikroTik")
            db.session.add(r1)
            
        # 6. App Config Defaults
        if not AppConfig.get_value("CompanyName"):
            print("Setting Default Config...")
            db.session.add(AppConfig(setting="CompanyName", value="NuxBill Wi-Fi"))
            db.session.add(AppConfig(setting="Currency", value="KES"))
        
        db.session.commit()
        print("\n[+] System Initialized Successfully!")
        print("   - Admin Login: admin / admin")
        print("   - Agent Login: agent / agent")
        print("   - 3 Sample Plans Created")
        print("   - 1 Router Created")
        print("\n[!] IMPORTANT: Change default passwords immediately!")

if __name__ == "__main__":
    init_system()
