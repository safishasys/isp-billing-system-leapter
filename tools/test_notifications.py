"""
Tool: Test Notification Logic (Mocked)
Role: Verification
Layer: 3 (Tools)

Tests NotificationService:
1. Unified Dispatcher.
2. Africa's Talking Driver (Mocked).
3. Meta WhatsApp Driver (Mocked).
"""

import sys
import os
from unittest.mock import patch, MagicMock

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from flask import Flask
from app.extensions import db
from app.models.customer import Customer
from app.models.message_log import MessageLog
from app.services.notification import NotificationService

def test_notifications():
    print("[*] Starting Notification Logic Verification...")
    
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    
    # Configure Providers
    app.config["SMS_PROVIDER"] = "africastalking"
    app.config["AT_USERNAME"] = "sandbox"
    app.config["AT_API_KEY"] = "fake-api-key"
    
    app.config["WHATSAPP_PROVIDER"] = "meta"
    app.config["META_PHONE_ID"] = "12345"
    app.config["META_ACCESS_TOKEN"] = "token"
    
    # Disable Email for test simplicity (mocking flask-mail is annoying)
    app.config["MAIL_SERVER"] = None 
    
    db.init_app(app)
    
    with app.app_context(), \
         patch('app.services.notification.requests') as mock_req:
         
        db.create_all()
        
        # Seed Customer
        c = Customer(username="notify_user", fullname="Notify User", password="pw", status="Active", phonenumber="+254700000000", email="test@example.com")
        db.session.add(c)
        db.session.commit()
        
        # Mock Responses
        # Africa's Talking Success
        mock_at_resp = MagicMock()
        mock_at_resp.status_code = 200
        mock_at_resp.json.return_value = {
            "SMSMessageData": {
                "Recipients": [{"status": "Success"}]
            }
        }
        
        # Meta Success
        mock_meta_resp = MagicMock()
        mock_meta_resp.status_code = 200
        mock_meta_resp.json.return_value = {"messages": [{"id": "wamid.HBg"}]}
        
        # Side effect to return different mocks based on URL
        def side_effect(*args, **kwargs):
            url = args[0]
            if "africastalking" in url:
                return mock_at_resp
            elif "facebook" in url:
                return mock_meta_resp
            return MagicMock(status_code=404)
            
        mock_req.post.side_effect = side_effect
        
        # Test Dispatch
        print("  - Testing send_message (SMS, WhatsApp)...", end=" ")
        
        # Pass channels explicitly to test
        result = NotificationService.send_message(c.id, "Hello World", channels=['sms', 'whatsapp'])
        
        if not result:
            print("[X] send_message returned False")
            return False
            
        # Verify Logs
        logs = MessageLog.query.filter_by(recipient=c.phonenumber).all()
        if len(logs) < 2:
            print(f"[X] Expected 2 logs (SMS+WA), got {len(logs)}")
            return False
            
        sms_log = next((l for l in logs if "sms" in l.message_type), None)
        wa_log = next((l for l in logs if "whatsapp" in l.message_type), None)
        
        if not sms_log or sms_log.status != "sent":
            print(f"[X] SMS Log failed: {sms_log}")
            return False
            
        if not wa_log or wa_log.status != "sent":
            print(f"[X] WhatsApp Log failed: {wa_log}")
            return False
            
        print("[OK]")
        
        print("\n[OK] Notification Service verification passed!")
        return True

if __name__ == "__main__":
    success = test_notifications()
    sys.exit(0 if success else 1)
