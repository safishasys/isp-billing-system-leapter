"""
Tool: Generate Security Keys
Role: Utility
Layer: 3 (Tools)

Generates secure keys for .env configuration:
1. FLASK_SECRET_KEY (64 chars)
2. JWT_SECRET_KEY (64 chars)
3. FERNET_KEY (for encrypting router passwords)
"""

import secrets
from cryptography.fernet import Fernet

def generate():
    print("[*] NuxBill Security Key Generator\n")
    
    flask_secret = secrets.token_urlsafe(48)
    jwt_secret = secrets.token_urlsafe(48)
    fernet_key = Fernet.generate_key().decode()
    
    print("Copy these values into your .env file:\n")
    
    print(f"SECRET_KEY={flask_secret}")
    print(f"JWT_SECRET_KEY={jwt_secret}")
    print(f"FERNET_KEY={fernet_key}")
    
    print("\n[!] KEEP THESE SAFE. If you lose the FERNET_KEY, you cannot decrypt router passwords.")

if __name__ == "__main__":
    generate()
