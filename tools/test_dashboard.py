"""
Tool: Test Dashboard Logic
Role: Verification
Layer: 3 (Tools)

Tests DashboardService aggregation logic using an in-memory SQLite database.
1. Creates fake transactions/users.
2. Runs DashboardService.get_quick_stats().
3. Verifies numbers match.
"""

import sys
import os
from datetime import date, datetime, timedelta, time

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from flask import Flask
from app.extensions import db
from app.models import *
from app.services.dashboard import DashboardService

def test_dashboard():
    print("[*] Starting Dashboard Logic Verification...")
    
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    
    db.init_app(app)
    
    with app.app_context():
        print("  - Setting up in-memory DB...", end=" ")
        db.create_all()
        print("[OK]")
        
        # 1. Seed Data
        print("  - Seeding fake data...", end=" ")
        today = date.today()
        
        # Add Active User
        u1 = UserRecharge(
            customer_id=1, username="active", plan_id=1, namebp="Gold",
            recharged_on=today, recharged_time=time(12,0),
            expiration=today + timedelta(days=30), time=time(12,0),
            status="on", method="cash", routers="main", type="Hotspot"
        )
        # Add Expiring User (2 days left)
        u2 = UserRecharge(
            customer_id=2, username="expiring", plan_id=1, namebp="Gold",
            recharged_on=today - timedelta(days=28), recharged_time=time(12,0),
            expiration=today + timedelta(days=2), time=time(12,0),
            status="on", method="cash", routers="main", type="Hotspot"
        )
        
        db.session.add(u1)
        db.session.add(u2)
        
        # Add Transactions (Revenue)
        t1 = Transaction(
            invoice="INV1", username="user1", user_id=1, plan_name="Gold",
            price="100.00", recharged_on=today, recharged_time=time(10,0),
            expiration=today, time=time(10,0), method="cash", routers="main", type="Hotspot"
        )
        t2 = Transaction(
            invoice="INV2", username="user2", user_id=2, plan_name="Gold",
            price="50.50", recharged_on=today, recharged_time=time(11,0),
            expiration=today, time=time(11,0), method="cash", routers="main", type="Hotspot"
        )
        # Old transaction (last month)
        t3 = Transaction(
            invoice="INV3", username="user3", user_id=3, plan_name="Gold",
            price="200.00", recharged_on=today - timedelta(days=40), recharged_time=time(10,0),
            expiration=today, time=time(10,0), method="cash", routers="main", type="Hotspot"
        )
        
        db.session.add(t1)
        db.session.add(t2)
        db.session.add(t3)
        
        # Add Online Router
        r1 = Router(name="R1", ip_address="1.1.1.1", username="admin", password="pw", status="Online")
        r2 = Router(name="R2", ip_address="2.2.2.2", username="admin", password="pw", status="Offline")
        
        db.session.add(r1)
        db.session.add(r2)
        
        db.session.commit()
        print("[OK]")
        
        # 2. Run Dashboard Service
        print("  - Running aggregation...", end=" ")
        stats = DashboardService.get_quick_stats()
        print(f"[OK] Got: {stats}")
        
        # 3. Verify
        # Revenue should be 100.00 + 50.50 = 150.50 (current month only)
        # Active users = 2 (u1, u2)
        # Expiring soon = 1 (u2)
        # Online routers = 1 (r1)
        
        passed = True
        
        if stats["revenue_month"] != 150.50:
            print(f"    [X] Revenue Mismatch! Expected 150.50, got {stats['revenue_month']}")
            passed = False
            
        if stats["active_users"] != 2:
            print(f"    [X] Active Users Mismatch! Expected 2, got {stats['active_users']}")
            passed = False
            
        if stats["expiring_soon"] != 1:
            print(f"    [X] Expiring Mismatch! Expected 1, got {stats['expiring_soon']}")
            passed = False
            
        if stats["online_routers"] != 1:
            print(f"    [X] Routers Mismatch! Expected 1, got {stats['online_routers']}")
            passed = False
            
        if passed:
            print("[OK] All stats match expectations.")
            return True
        else:
            return False

if __name__ == "__main__":
    success = test_dashboard()
    sys.exit(0 if success else 1)
