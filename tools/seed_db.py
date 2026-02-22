"""
Tool: Seed Database
Role: Utility
Layer: 3 (Tools)

Creates an initial SuperAdmin user if none exists.
"""

import sys
import os

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app
from app.extensions import db
from app.models.user import User
from app.services.auth import AuthService

def seed():
    print("[*] Seeding Database...")
    app = create_app()
    
    with app.app_context():
        # Create tables if they don't exist (safety)
        db.create_all()
        
        # Check if admin exists
        admin = User.query.filter_by(username="admin").first()
        if admin:
            print("[!] Admin user already exists. Skipping.")
            return

        print("  - Creating default SuperAdmin...")
        hashed_pw = AuthService.hash_password("admin")
        
        admin = User(
            username="admin",
            password=hashed_pw,
            fullname="Super Admin",
            user_type="SuperAdmin",
            status="Active",
            email="admin@example.com",
            phone="0000000000"
        )
        
        db.session.add(admin)
        db.session.commit()
        
        print("[OK] SuperAdmin created.")
        print("     Username: admin")
        print("     Password: admin")
        print("\n[!] CHANGE PASSWORD IMMEDIATELY AFTER LOGIN.")

if __name__ == "__main__":
    seed()
