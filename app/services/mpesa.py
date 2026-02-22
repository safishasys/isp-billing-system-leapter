"""
M-PESA Service (Daraja API)
Handles OAuth, STK Push, and Callback processing.
"""

import base64
import requests
from datetime import datetime
from flask import current_app

from app.extensions import db
from app.models.payment_gateway import PaymentGateway
from app.models.customer import Customer
from app.models.plan import Plan
from app.models.log import Log

class MpesaService:
    
    BASE_URL_SANDBOX = "https://sandbox.safaricom.co.ke"
    BASE_URL_PROD = "https://api.safaricom.co.ke"
    
    @staticmethod
    def _get_config():
        """Retrieve and validate M-PESA config."""
        from app.models.app_config import AppConfig
        
        env = current_app.config.get("FLASK_ENV", "development")
        # Check DB for Environment override
        db_env = AppConfig.get_value("MPESA_ENV")
        if db_env:
            env = db_env.lower()
            
        base_url = MpesaService.BASE_URL_SANDBOX if env == "development" else MpesaService.BASE_URL_PROD
        
        return {
            "key": AppConfig.get_value("MPESA_CONSUMER_KEY") or current_app.config.get("MPESA_CONSUMER_KEY"),
            "secret": AppConfig.get_value("MPESA_CONSUMER_SECRET") or current_app.config.get("MPESA_CONSUMER_SECRET"),
            "passkey": AppConfig.get_value("MPESA_PASSKEY") or current_app.config.get("MPESA_PASSKEY"),
            "shortcode": AppConfig.get_value("MPESA_SHORTCODE") or current_app.config.get("MPESA_SHORTCODE"),
            "callback_url": AppConfig.get_value("MPESA_CALLBACK_BASE_URL") or current_app.config.get("MPESA_CALLBACK_BASE_URL"),
            "base_url": base_url
        }

    @staticmethod
    def get_access_token():
        """Get OAuth Access Token."""
        conf = MpesaService._get_config()
        if not conf["key"] or not conf["secret"]:
            raise ValueError("M-PESA Consumer Key/Secret missing")
            
        url = f"{conf['base_url']}/oauth/v1/generate?grant_type=client_credentials"
        
        try:
            res = requests.get(url, auth=(conf["key"], conf["secret"]))
            res.raise_for_status()
            return res.json().get("access_token")
        except Exception as e:
            Log.add("M-PESA", f"Auth Failed: {str(e)}", 0, "System")
            return None

    @staticmethod
    def initiate_stk_push(customer_id, plan_id, phone_number):
        """
        Trigger STK Push prompt on user's phone.
        Records 'PENDING' (Unpaid) transaction in DB.
        """
        conf = MpesaService._get_config()
        token = MpesaService.get_access_token()
        if not token:
            return False, "Failed to authenticate with M-PESA"
            
        customer = Customer.query.get(customer_id)
        if not customer:
            return False, "Customer not found"
            
        plan = Plan.query.get(plan_id)
        if not plan:
            return False, "Invalid Plan"
            
        # Format phone: 254...
        phone = phone_number.replace("+", "").replace(" ", "")
        if phone.startswith("07") or phone.startswith("01"):
            phone = "254" + phone[1:]
            
        # Timestamp & Password
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        password_str = f"{conf['shortcode']}{conf['passkey']}{timestamp}"
        password = base64.b64encode(password_str.encode()).decode()
        
        payload = {
            "BusinessShortCode": conf["shortcode"],
            "Password": password,
            "Timestamp": timestamp,
            "TransactionType": "CustomerPayBillOnline",
            "Amount": int(float(plan.price)),
            "PartyA": phone,
            "PartyB": conf["shortcode"],
            "PhoneNumber": phone,
            "CallBackURL": f"{conf['callback_url']}/api/v1/mpesa/callback",
            "AccountReference": f"Plan {plan.id}",
            "TransactionDesc": f"Payment for {plan.name_plan}"
        }
        
        url = f"{conf['base_url']}/mpesa/stkpush/v1/processrequest"
        
        try:
            headers = {"Authorization": f"Bearer {token}"}
            res = requests.post(url, json=payload, headers=headers)
            res.raise_for_status()
            data = res.json()
            
            checkout_id = data.get("CheckoutRequestID")
            
            # Save Pending Transaction
            pg = PaymentGateway(
                username=customer.username,
                user_id=customer.id,
                gateway="MPESA",
                payment_method="STK Push",
                gateway_trx_id=checkout_id, # Link for callback
                price=str(plan.price),
                plan_id=plan.id,
                plan_name=plan.name_plan,
                routers=customer.service_type if customer.service_type else "Hotspot", # Fallback
                routers_id=0, # Unknown
                status=PaymentGateway.STATUS_UNPAID,
                created_date=datetime.now()
            )
            
            db.session.add(pg)
            db.session.commit()
            
            return True, "STK Push sent. Please enter PIN.", checkout_id
            
        except Exception as e:
            Log.add("M-PESA", f"STK Push Failed: {str(e)}", customer_id, "System")
            return False, str(e), None

    @staticmethod
    def process_callback(data):
        """
        Handle Callback JSON from Safaricom.
        """
        try:
            body = data.get("Body", {}).get("stkCallback", {})
            checkout_id = body.get("CheckoutRequestID")
            result_code = body.get("ResultCode")
            result_desc = body.get("ResultDesc")
            
            # Find transaction by gateway_trx_id
            txn = PaymentGateway.query.filter_by(gateway_trx_id=checkout_id).first()
            
            if not txn:
                Log.add("M-PESA", f"Callback for unknown ID: {checkout_id}", 0, "System")
                return {"status": "ignored"}
                
            if txn.status == PaymentGateway.STATUS_PAID:
                return {"status": "already_paid"}
                
            if result_code == 0:
                # Success
                txn.status = PaymentGateway.STATUS_PAID
                txn.paid_date = datetime.now()
                
                # Extract Receipt No
                meta = body.get("CallbackMetadata", {}).get("Item", [])
                receipt = next((item.get("Value") for item in meta if item.get("Name") == "MpesaReceiptNumber"), "UNKNOWN")
                txn.payment_channel = "MPESA"
                txn.pg_paid_response = f"Receipt: {receipt}"
                
                # *** TRIGGER RECHARGE ***
                from app.services.billing import BillingService
                
                customer = Customer.query.get(txn.user_id)
                plan = Plan.query.get(txn.plan_id)
                router_name = plan.routers if plan else "Unknown"
                
                if customer and plan:
                    BillingService.recharge_customer(
                        customer_id=customer.id, 
                        plan_id=plan.id, 
                        router_name=router_name, 
                        method="MPESA"
                    )
                    Log.add("M-PESA", f"Payment Success: {receipt}", customer.id, "System")
                
                db.session.commit()
                return {"status": "success"}
                
            else:
                # Failed/Cancelled
                txn.status = PaymentGateway.STATUS_FAILED
                txn.pg_paid_response = result_desc
                Log.add("M-PESA", f"Payment Failed: {result_desc}", txn.user_id, "System")
                db.session.commit()
                return {"status": "failed"}

        except Exception as e:
            Log.add("M-PESA", f"Callback Error: {str(e)}", 0, "System")
            return {"status": "error"}
