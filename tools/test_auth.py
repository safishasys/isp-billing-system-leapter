"""
Tool: Test Authentication Logic
Role: Handshake / Verification
Layer: 3 (Tools)

Tests the critical security components of AuthService:
1. Password hashing (bcrypt)
2. Password verification (bcrypt & SHA1)
3. Transparent migration logic
"""

import sys
import os
import hashlib

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.services.auth import AuthService

def test_auth():
    print("[*] Starting Auth Service Verification...")
    
    plaintext = "supersecret123"
    
    # 1. Test Bcrypt Hashing
    print("  - Testing bcrypt hashing...", end=" ")
    pw_hash = AuthService.hash_password(plaintext)
    if pw_hash.startswith("$2b$") or pw_hash.startswith("$2a$"):
        print("[OK]")
    else:
        print(f"[X] Failed. Hash format invalid: {pw_hash}")
        return False
        
    # 2. Test Bcrypt Verification
    print("  - Testing bcrypt verification...", end=" ")
    if AuthService.verify_password(plaintext, pw_hash):
        print("[OK]")
    else:
        print("[X] Failed. Could not verify valid password.")
        return False

    if AuthService.verify_password("wrongpassword", pw_hash):
        print("[X] Failed. Verified WRONG password as correct.")
        return False
        
    # 3. Test Legacy SHA1 Verification
    print("  - Testing legacy SHA1 verification...", end=" ")
    legacy_hash = hashlib.sha1(plaintext.encode()).hexdigest()
    if AuthService.verify_password(plaintext, legacy_hash):
        print("[OK]")
    else:
        print("[X] Failed. Could not verify legacy SHA1 hash.")
        return False
        
    # 4. Test Migration Logic
    print("  - Testing migration flags...", end=" ")
    needs_mig = AuthService.needs_migration(legacy_hash)
    no_mig = AuthService.needs_migration(pw_hash)
    
    if needs_mig and not no_mig:
        print("[OK]")
    else:
        print(f"[X] Failed. Legacy needs migration: {needs_mig}, Bcrypt needs migration: {no_mig}")
        return False
        
    print("\n[OK] Auth Service verification passed! Security logic is sound.")
    return True

if __name__ == "__main__":
    success = test_auth()
    sys.exit(0 if success else 1)
