
import jwt
from datetime import datetime, timedelta, timezone
import os

try:
    from flask import current_app
except ImportError:
    current_app = None


class AuthBridge:
    """
    Bridge between Flask-Login and FastAPI JWT.
    Generates tokens using the shared secret.
    """

    @staticmethod
    def _get_secret():
        # Handle context: inside Flask app or generic env
        try:
            if current_app:
                return current_app.config["JWT_SECRET_KEY"]
        except (RuntimeError, KeyError):
            pass
        return os.environ.get("JWT_SECRET_KEY", "jwt-dev-key-change-in-production")

    @staticmethod
    def create_access_token(user_id: int, username: str, role: str = "admin", expires_in=3600):
        """Generate JWT for a logged-in user."""
        payload = {
            "sub": str(user_id),
            "username": username,
            "role": role,
            "iat": datetime.now(timezone.utc),
            "exp": datetime.now(timezone.utc) + timedelta(seconds=expires_in),
        }
        return jwt.encode(payload, AuthBridge._get_secret(), algorithm="HS256")

    @staticmethod
    def decode_token(token: str):
        """Decode and verify JWT."""
        try:
            payload = jwt.decode(token, AuthBridge._get_secret(), algorithms=["HS256"])
            return payload
        except jwt.ExpiredSignatureError:
            return None
        except jwt.InvalidTokenError:
            return None
