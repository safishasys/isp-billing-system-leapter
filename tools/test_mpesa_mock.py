"""
Tool: Test M-PESA Logic (Mocked)
Role: Verification
Layer: 3 (Tools)

Tests MpesaService:
1. Auth token retrieval (mocked).
2. STK Push initiation (mocked).
3. Callback processing (success flow).
"""

import sys
import os
from unittest.mock import patch, MagicMock
from datetime import datetime

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from flask import Flask
from app.extensions import db
from app.models.customer import Customer
from app.models.plan import Plan
from app.models.payment_gateway import PaymentGateway
from app.services.mpesa import MpesaService

def test_mpesa_mock():
    print("[*] Starting M-PESA Logic Verification...")
    
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["MPESA_CONSUMER_KEY"] = "key"
    app.config["MPESA_CONSUMER_SECRET"] = "secret"
    app.config["MPESA_PASSKEY"] = "pass"
    app.config["MPESA_SHORTCODE"] = "174379"
    app.config["MPESA_CALLBACK_BASE_URL"] = "http://localhost"
    
    db.init_app(app)
    
    with app.app_context(), \
         patch('app.services.mpesa.requests') as mock_req, \
         patch('app.services.billing.BillingService') as MockBilling:
         
        # Setup DB
        db.create_all()
        
        # Seed Data
        c = Customer(username="mpesa_user", fullname="Mpesa User", password="pw", status="Active", phonenumber="0700000000")
        db.session.add(c)
        
        p = Plan(name_plan="Mpesa Plan", price="10.00", validity=30, validity_unit="Days", type="Hotspot", enabled=True, routers="R1", id_bw=1)
        db.session.add(p)
        db.session.commit()
        
        # 1. Test Auth
        print("  - Testing Auth...", end=" ")
        mock_req.get.return_value.json.return_value = {"access_token": "ACCESS_TOKEN"}
        mock_req.get.return_value.status_code = 200
        
        token = MpesaService.get_access_token()
        if token != "ACCESS_TOKEN":
            print(f"[X] Auth failed, got {token}")
            return False
        print("[OK]")
        
        # 2. Test STK Push
        print("  - Testing STK Push...", end=" ")
        mock_req.post.return_value.json.return_value = {
            "MerchantRequestID": "29115-34620561-1",
            "CheckoutRequestID": "ws_CO_191220191020363925",
            "ResponseCode": "0",
            "ResponseDescription": "Success. Request accepted for processing",
            "CustomerMessage": "Success. Request accepted for processing"
        }
        mock_req.post.return_value.status_code = 200
        
        success, msg = MpesaService.initiate_stk_push(c.id, p.id, "0700000000")
        
        if not success:
            print(f"[X] STK Push failed: {msg}")
            return False
            
        # Verify Pending Transaction created
        pg = PaymentGateway.query.filter_by(gateway_trx_id="ws_CO_191220191020363925").first()
        if not pg:
            print("[X] Pending transaction not found in DB")
            return False
            
        if pg.status != PaymentGateway.STATUS_UNPAID:
            print(f"[X] Status mismatch: {pg.status}")
            return False
            
        print("[OK]")
        
        # 3. Test Callback (Success)
        print("  - Testing Callback processing...", end=" ")
        
        callback_data = {
            "Body": {
                "stkCallback": {
                    "MerchantRequestID": "29115-34620561-1",
                    "CheckoutRequestID": "ws_CO_191220191020363925",
                    "ResultCode": 0,
                    "ResultDesc": "The service request is processed successfully.",
                    "CallbackMetadata": {
                        "Item": [
                            {"Name": "Amount", "Value": 10.00},
                            {"Name": "MpesaReceiptNumber", "Value": "NLJ7RT61SV"},
                            {"Name": "TransactionDate", "Value": 20191219102115},
                            {"Name": "PhoneNumber", "Value": 254708374149}
                        ]
                    }
                }
            }
        }
        
        # Mock BillingService to avoid recursion/db constraint issues in unit test
        MockBilling.recharge_customer.return_value = (True, "Recharged")
        
        res = MpesaService.process_callback(callback_data)
        
        if res["status"] != "success":
            print(f"[X] Callback processing failed: {res}")
            return False
            
        # Verify status update
        pg = PaymentGateway.query.filter_by(gateway_trx_id="ws_CO_191220191020363925").first()
        if pg.status != PaymentGateway.STATUS_PAID:
            print(f"[X] Status not updated to PAID. Status: {pg.status}")
            return False
            
        if "NLJ7RT61SV" not in pg.pg_paid_response:
             print(f"[X] Receipt not saved in response: {pg.pg_paid_response}")
             return False
             
        # Verify Billing Service Called
        MockBilling.recharge_customer.assert_called()
        
        print("[OK]")
        
        print("\n[OK] M-PESA Service verification passed!")
        return True

if __name__ == "__main__":
    success = test_mpesa_mock()
    sys.exit(0 if success else 1)
