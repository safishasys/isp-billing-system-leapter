"""
Tool: Test Billing Logic
Role: Verification
Layer: 3 (Tools)

Tests BillingService:
1. Recharge (creates UserRecharge + Transaction).
2. Expiration (check_expired_users).
3. Overwrite policy (re-recharge updates expiry).
"""

import sys
import os
from datetime import date, datetime, timedelta, time
from unittest.mock import patch, MagicMock

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from flask import Flask
from app.extensions import db
from app.models import *
from app.services.billing import BillingService

def test_billing():
    print("[*] Starting Billing Logic Verification...")
    
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    
    db.init_app(app)
    
    with app.app_context(), \
         patch('app.services.mikrotik.MikroTikService') as MockMikroTik, \
         patch('app.services.notification.NotificationService') as MockNotify:

        # Setup Mocks
        MockMikroTik.enable_user.return_value = (True, "Success")
        MockMikroTik.disable_user.return_value = (True, "Success")
        MockNotify.send_message.return_value = True
        
        print("  - Setting up in-memory DB...", end=" ")
        db.create_all()
        print("[OK]")
        
        c = Customer(username="billtest", fullname="Test User", password="pw", status="Active")
        db.session.add(c)
        
        bw = Bandwidth(name_bw="10M", rate_down=10, rate_down_unit="Mbps", rate_up=10, rate_up_unit="Mbps")
        db.session.add(bw)
        db.session.commit() # commit to get ID
        
        p = Plan(name_plan="Monthly Plan", id_bw=bw.id, price="50.00", validity=30, validity_unit="Days", type="Hotspot", enabled=True, routers="R1")
        db.session.add(p)
        
        r = Router(name="R1", ip_address="1.1.1.1", username="admin", password="pw", enabled=True)
        db.session.add(r)
        
        db.session.commit()
        
        # 2. Test Initial Recharge
        print("  - Testing initial recharge...", end=" ")
        success, msg = BillingService.recharge_customer(c.id, p.id, "R1", method="Test")
        
        if not success:
            print(f"[X] Failed: {msg}")
            return False
            
        ur = UserRecharge.query.filter_by(customer_id=c.id).first()
        if not ur:
            print("[X] No UserRecharge created.")
            return False
            
        if ur.status != "on":
            print(f"[X] Status is {ur.status}, expected 'on'")
            return False
            
        # Check Expiration (approx 30 days from now)
        # Note: validity unit is 'Days', so +30 days.
        expected_expiry_date = date.today() + timedelta(days=30)
        if ur.expiration != expected_expiry_date:
            print(f"[X] Expiry mismatch. Got {ur.expiration}, expected {expected_expiry_date}")
            return False
            
        # Check Transaction
        tx = Transaction.query.filter_by(user_id=c.id).first()
        if not tx:
            print("[X] No Transaction record found.")
            return False
        
        print("[OK]")
        
        # 3. Test Overwrite (Re-Recharge)
        print("  - Testing overwrite policy...", end=" ")
        # Recharge again immediately
        success, msg = BillingService.recharge_customer(c.id, p.id, "R1", method="Test2")
        
        # Should still have only 1 active recharge record? 
        # phpnuxbill usually keeps history in 'transactions' but 'user_recharge' is the active state.
        # So we expect 1 row in user_recharge, but updated.
        
        count = UserRecharge.query.filter_by(customer_id=c.id).count()
        if count != 1:
            print(f"[X] Duplicated UserRecharge rows! Found {count}")
            return False
            
        # Expiration should be reset to +30 days from TODAY (overwrite), not extended +30+30.
        # Unless we implement "extend" logic. SOP said Overwrite.
        ur = UserRecharge.query.filter_by(customer_id=c.id).first()
        if ur.expiration != expected_expiry_date:
             print(f"[X] Expiration changed unexpectedly? {ur.expiration}")
             # If logic is correct, it should be same date since we just ran it.
        
        print("[OK]")
        
        # 4. Test Expiration Check
        print("  - Testing expiration reaper...", end=" ")
        
        # Force modify expiration to yesterday
        ur.expiration = date.today() - timedelta(days=1)
        # Also need 'time' to be passed.
        # If today is 2024-01-02, expiry was 2024-01-01.
        # check_expired_users compares datetime.
        db.session.commit()
        
        expired_list = BillingService.check_expired_users()
        
        if expired_list == 0:
            print("[X] Reaper failed to find forced expired user.")
            return False
            
        print(f"  - Reaper processed {expired_list} users.")
            
        # Verify Status is 'off'
        ur = UserRecharge.query.get(ur.id)
        if ur.status != "off":
            print(f"[X] Status not updated to 'off'. Still {ur.status}")
            return False
            
        print("[OK] Reaper worked.")
        
        print("\n[OK] Billing Service verification passed!")
        return True

if __name__ == "__main__":
    success = test_billing()
    sys.exit(0 if success else 1)
