"""
Tool: Verify Database Models
Role: Handshake / Validation
Layer: 3 (Tools)

Attempts to create all defined SQLAlchemy models in an in-memory SQLite database.
If this script runs without error, it means:
1. All model syntax is correct.
2. All foreign keys and relationships are valid.
3. The schema is self-consistent.
"""

import sys
import os

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from flask import Flask
from app.extensions import db
# Import all models to ensure they are registered with SQLAlchemy
from app.models import *

def test_models():
    print("[*] Starting Database Model Verification...")
    
    app = Flask(__name__)
    # Use in-memory SQLite for speed and isolation
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///:memory:"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    
    db.init_app(app)
    
    with app.app_context():
        try:
            print("  - Creating database tables...", end=" ")
            db.create_all()
            print("[OK] Success")
            
            # Inspect tables
            from sqlalchemy import inspect
            inspector = inspect(db.engine)
            tables = inspector.get_table_names()
            
            print(f"  - Verifying table count... Found {len(tables)} tables.")
            
            required_tables = [
                "tbl_customers", "tbl_plans", "tbl_transactions", "tbl_user_recharges",
                "tbl_routers", "tbl_users", "tbl_bandwidth", "tbl_voucher",
                "tbl_payment_gateway", "tbl_appconfig", "tbl_logs", "tbl_customers_fields",
                "tbl_customers_inbox", "tbl_pool", "tbl_port_pool", "tbl_meta",
                "tbl_coupons", "tbl_widgets", "tbl_message_logs", "rad_acct", "tbl_odps"
            ]
            
            missing = [t for t in required_tables if t not in tables]
            
            if missing:
                print(f"  [X] ERROR: Missing tables: {missing}")
                return False
                
            print("[OK] All required tables present.")
            print("\n[OK] Model verification passed! The schema is valid.")
            return True
            
        except Exception as e:
            print(f"\n[X] FATAL ERROR: {e}")
            return False

if __name__ == "__main__":
    success = test_models()
    sys.exit(0 if success else 1)
