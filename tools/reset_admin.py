"""
Tool: Reset Admin Password
Role: Utility
Force resets the 'admin' user password to 'admin123'.
"""

import sys
import os

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app
from app.extensions import db
from app.models.user import User
from app.services.auth import AuthService

def reset():
    print("[*] Resetting Admin Password...")
    app = create_app()
    
    with app.app_context():
        # Find admin
        admin = User.query.filter_by(username="admin").first()
        
        if not admin:
            print("[!] Admin user not found! Creating 'admin'...")
            # Create if missing
            password = "admin123"
            hashed = AuthService.hash_password(password)
            admin = User(
                username="admin",
                password=hashed,
                fullname="Super Admin",
                user_type="SuperAdmin",
                status="Active",
                email="admin@example.com",
                phone="0000000000"
            )
            db.session.add(admin)
        else:
            print("  - Found user 'admin'. Updating password...")
            password = "admin123"
            admin.password = AuthService.hash_password(password)
            
        db.session.commit()
        
        print(f"[OK] Password set to: {password}")
        print("     Username: admin")

if __name__ == "__main__":
    reset()
