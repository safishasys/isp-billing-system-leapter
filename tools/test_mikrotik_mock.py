"""
Tool: Test MikroTik Logic (Mocked)
Role: Verification
Layer: 3 (Tools)

Tests MikroTikService:
1. Connection logic (Decryption fallback).
2. Command structure for enable/disable user.
"""

import sys
import os
from unittest.mock import patch, MagicMock

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from flask import Flask
from app.extensions import db
from app.models.router import Router
from app.services.mikrotik import MikroTikService
from app.utils.crypto import Crypto

def test_mikrotik_mock():
    print("[*] Starting MikroTik Logic Verification...")
    
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["FERNET_KEY"] = "D_wazqP5v5X3t4C5R6S7v8E9w0A1B2C3D4E5F6G7H8I=" # Fake key (valid length)
    
    db.init_app(app)
    
    with app.app_context(), \
         patch('app.services.mikrotik.connect') as mock_connect:
        
        # Setup DB
        db.create_all()
        
        # 1. Test Plaintext Password
        print("  - Testing plaintext password connection...", end=" ")
        r1 = Router(name="R1", ip_address="1.1.1.1", username="admin", password="plaintext-pw")
        db.session.add(r1)
        db.session.commit()
        
        mock_api = MagicMock()
        mock_connect.return_value = mock_api
        
        api, err = MikroTikService.get_connection("R1")
        
        if err:
            print(f"[X] Connection Error: {err}")
            return False
            
        # Verify connect called with plaintext
        mock_connect.assert_called_with(
            username="admin", 
            password="plaintext-pw", 
            host="1.1.1.1", 
            port=8728, 
            timeout=5
        )
        print("[OK]")
        
        # 2. Test Encrypted Password
        print("  - Testing encrypted password connection...", end=" ")
        encrypted_pw = Crypto.encrypt("secret-pw")
        r2 = Router(name="R2", ip_address="2.2.2.2", username="admin", password=encrypted_pw)
        db.session.add(r2)
        db.session.commit()
        
        api, err = MikroTikService.get_connection("R2")
        
        mock_connect.assert_called_with(
            username="admin", 
            password="secret-pw",  # Should be decrypted
            host="2.2.2.2", 
            port=8728, 
            timeout=5
        )
        print("[OK]")
        
        # 3. Test Enable User (Hotspot) Structure
        print("  - Testing enable_user structure...", end=" ")
        
        # Mock paths
        mock_users_path = MagicMock()
        mock_active_path = MagicMock()
        
        def side_effect_path(*args):
            if args == ('ip', 'hotspot', 'user'): return mock_users_path
            if args == ('ip', 'hotspot', 'active'): return mock_active_path
            return MagicMock()
            
        mock_api.path.side_effect = side_effect_path
        
        # Mock 'select' return
        # Case: User exists
        mock_users_path.select.return_value.where.return_value = [{'.id': '*1', 'name': 'user1'}]
        
        success, msg = MikroTikService.enable_user("R1", "user1", "pass", "PlanA")
        
        if not success:
            print(f"[X] enable_user failed: {msg}")
            return False
            
        # Verify 'update' called
        mock_users_path.update.assert_called()
        print("[OK]")
        
        print("\n[OK] MikroTik Service verification passed!")
        return True

if __name__ == "__main__":
    success = test_mikrotik_mock()
    sys.exit(0 if success else 1)
