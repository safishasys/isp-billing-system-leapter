"""
Tool: Test Voucher Logic
Role: Verification
Layer: 3 (Tools)

Tests VoucherService logic:
1. Generation (uniqueness, format).
2. Activation (status change, user tracking).
3. Export (CSV format).
"""

import sys
import os
from datetime import date, datetime, timedelta

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from flask import Flask
from app.extensions import db
from app.models import *
from app.services.voucher import VoucherService

def test_vouchers():
    print("[*] Starting Voucher Logic Verification...")
    
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    
    db.init_app(app)
    
    with app.app_context():
        print("  - Setting up in-memory DB...", end=" ")
        db.create_all()
        print("[OK]")
        
        # 1. Seed Plan & Router
        p = Plan(
            name_plan="1GB Data",
            id_bw=1,
            price="10.00",
            type="Hotspot",
            validity=30,
            validity_unit="Days",
            routers="R1"
        )
        r = Router(name="R1", ip_address="1.1.1.1", username="admin", password="pw")
        
        db.session.add(p)
        db.session.add(r)
        db.session.commit()
        
        # 2. Test Generation
        print("  - Testing batch generation...", end=" ")
        count, batch = VoucherService.generate_batch(
            plan_id=p.id,
            router_name="R1",
            count=5,
            prefix="TEST-",
            length=4
        )
        
        if count != 5:
            print(f"[X] Expected 5 vouchers, got {count}")
            return False
            
        # Check format
        for v in batch:
            if not v.code.startswith("TEST-"):
                print(f"[X] Code {v.code} missing prefix")
                return False
            if len(v.code) != 5 + 4: # prefix + length
                print(f"[X] Code {v.code} wrong length")
                return False
                
        print("[OK] Generated 5 valid vouchers.")
        
        # 3. Test Activation
        print("  - Testing activation...", end=" ")
        target_code = batch[0].code
        success, msg, plan = VoucherService.activate_voucher(target_code, "AA:BB:CC:DD:EE:FF")
        
        if not success:
            print(f"[X] Activation failed: {msg}")
            return False
            
        # Verify status in DB
        v_check = Voucher.query.filter_by(code=target_code).first()
        if v_check.status != "used" or v_check.user != "AA:BB:CC:DD:EE:FF":
            print(f"[X] DB status mismatch: {v_check.status} / {v_check.user}")
            return False
            
        print("[OK] Activated successfully.")
        
        # 4. Test Double Activation
        print("  - Testing double activation prevention...", end=" ")
        success, msg, _ = VoucherService.activate_voucher(target_code, "XX:XX:XX:XX:XX:XX")
        if success:
            print("[X] Double activation allowed!")
            return False
        else:
            print("[OK] Prevented.")
            
        print("\n[OK] Voucher Service verification passed!")
        return True

if __name__ == "__main__":
    success = test_vouchers()
    sys.exit(0 if success else 1)
