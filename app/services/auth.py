"""
Auth Service — Password hashing, verification, SHA1 migration.

SECURITY RULES (from gemini.md):
- S2: bcrypt passwords with cost=12
- S2: SHA1 migration on first login (transparent to user)
"""

import hashlib
import logging

import bcrypt

from app.extensions import db

logger = logging.getLogger(__name__)


class AuthService:
    """Handles password hashing and verification with SHA1 migration."""

    BCRYPT_ROUNDS = 12

    @staticmethod
    def hash_password(plaintext):
        """Hash a password with bcrypt."""
        return bcrypt.hashpw(
            plaintext.encode("utf-8"),
            bcrypt.gensalt(rounds=AuthService.BCRYPT_ROUNDS),
        ).decode("utf-8")

    @staticmethod
    def verify_password(plaintext, stored_hash):
        """
        Verify a password against a stored hash.
        Supports both bcrypt and legacy SHA1 hashes.
        """
        if stored_hash.startswith("$2b$") or stored_hash.startswith("$2a$"):
            # bcrypt hash
            return bcrypt.checkpw(plaintext.encode("utf-8"), stored_hash.encode("utf-8"))
        else:
            # Legacy SHA1 hash (phpnuxbill default)
            sha1_hash = hashlib.sha1(plaintext.encode("utf-8")).hexdigest()
            return sha1_hash == stored_hash

    @staticmethod
    def needs_migration(stored_hash):
        """Check if a password hash needs migration from SHA1 to bcrypt."""
        return not (stored_hash.startswith("$2b$") or stored_hash.startswith("$2a$"))

    @staticmethod
    def migrate_password(user_model_instance, plaintext):
        """
        Migrate a user's password from SHA1 to bcrypt.
        Call this after successful SHA1 verification during login.
        """
        new_hash = AuthService.hash_password(plaintext)
        user_model_instance.password = new_hash
        db.session.commit()
        logger.info(f"Password migrated to bcrypt for user: {user_model_instance.username}")

    @staticmethod
    def authenticate_admin(username, password):
        """
        Authenticate an admin/staff user.
        Returns (user, error_message).
        """
        from app.models.user import User

        user = User.query.filter_by(username=username).first()
        if not user:
            return None, "Invalid username or password"

        if not user.is_active_account:
            return None, "Account is inactive"

        if not AuthService.verify_password(password, user.password):
            return None, "Invalid username or password"

        # Migrate SHA1 → bcrypt transparently
        if AuthService.needs_migration(user.password):
            AuthService.migrate_password(user, password)

        return user, None

    @staticmethod
    def authenticate_customer(username, password):
        """
        Authenticate a customer.
        Returns (customer, error_message).
        """
        from app.models.customer import Customer

        customer = Customer.query.filter_by(username=username).first()
        if not customer:
            return None, "Invalid username or password"

        if not customer.is_active_account:
            return None, "Account is suspended or inactive"

        if not AuthService.verify_password(password, customer.password):
            return None, "Invalid username or password"

        # Migrate SHA1 → bcrypt transparently
        if AuthService.needs_migration(customer.password):
            AuthService.migrate_password(customer, password)

        return customer, None
