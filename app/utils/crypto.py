"""
Crypto Utilities
Wraps Fernet for symmetric encryption of router passwords.
Works in both Flask and FastAPI/Worker contexts.
"""

import os
from cryptography.fernet import Fernet

try:
    from flask import current_app
except ImportError:
    current_app = None


class Crypto:

    @staticmethod
    def _get_key():
        """Get FERNET_KEY from Flask context or environment."""
        try:
            if current_app:
                return current_app.config["FERNET_KEY"]
        except (RuntimeError, KeyError):
            pass
        key = os.environ.get("FERNET_KEY", "")
        if not key:
            raise ValueError(
                "FERNET_KEY not configured. Set it in .env or Flask config."
            )
        return key

    @staticmethod
    def encrypt(plaintext):
        """Encrypt string."""
        if not plaintext:
            return ""
        f = Fernet(Crypto._get_key().encode())
        return f.encrypt(plaintext.encode()).decode()

    @staticmethod
    def decrypt(ciphertext):
        """Decrypt string."""
        if not ciphertext:
            return ""
        f = Fernet(Crypto._get_key().encode())
        return f.decrypt(ciphertext.encode()).decode()
