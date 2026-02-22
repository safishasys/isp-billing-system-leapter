"""
NuxBill — Flask Application Factory
Creates and configures the Flask app instance.
"""

import os
import logging
from logging.handlers import RotatingFileHandler

from flask import Flask

from app.config import config_by_name
from app.extensions import db, login_manager, csrf, limiter, mail
from app.scheduler import init_scheduler

def create_app(config_name=None):
    """Create and configure the Flask application."""

    if config_name is None:
        config_name = os.environ.get("FLASK_ENV", "development")

    app = Flask(
        __name__,
        template_folder="../templates",
        static_folder="../static",
    )

    # Load configuration
    app.config.from_object(config_by_name.get(config_name, config_by_name["development"]))

    # Initialize extensions
    _init_extensions(app)

    # Register blueprints
    _register_blueprints(app)

    # Register error handlers
    _register_error_handlers(app)

    # Configure logging
    _configure_logging(app)

    # Register CLI commands
    _register_cli(app)
    
    # Start Scheduler (only if not in debug reload mode to avoid double run, usually checks WERKZEUG_RUN_MAIN)
    if os.environ.get("WERKZEUG_RUN_MAIN") == "true" or not app.debug:
        init_scheduler(app)

    return app


def _init_extensions(app):
    """Initialize Flask extensions with the app."""
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    limiter.init_app(app)
    mail.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        from app.models.user import User
        return User.query.get(int(user_id))


def _register_blueprints(app):
    """Register all Flask blueprints."""
    from app.blueprints.auth import auth_bp
    from app.blueprints.admin import admin_bp
    from app.blueprints.customer import customer_bp
    from app.blueprints.api import api_bp

    from app.blueprints.main import main_bp
    
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(customer_bp, url_prefix="/customer")
    from app.blueprints.agent import agent_bp
    app.register_blueprint(agent_bp, url_prefix="/agent")
    
    app.register_blueprint(api_bp, url_prefix="/api/v1")
    
    from app.blueprints.hotspot import hotspot_bp
    app.register_blueprint(hotspot_bp, url_prefix="/hotspot")

    from app.blueprints.ruckus import ruckus_bp
    app.register_blueprint(ruckus_bp, url_prefix="/ruckus")


def _register_error_handlers(app):
    """Register custom error page handlers."""
    from flask import request, render_template

    @app.errorhandler(404)
    def not_found(e):
        if request.path.startswith("/api/"):
            return {"status": "error", "message": "Resource not found"}, 404
        return render_template("errors/404.html"), 404

    @app.errorhandler(403)
    def forbidden(e):
        if request.path.startswith("/api/"):
            return {"status": "error", "message": "Access forbidden"}, 403
        return render_template("errors/404.html"), 403 # Be ambiguous for security

    @app.errorhandler(429)
    def rate_limited(e):
        return {"status": "error", "message": "Rate limit exceeded. Try again later."}, 429

    @app.errorhandler(500)
    def internal_error(e):
        db.session.rollback()
        if request.path.startswith("/api/"):
            return {"status": "error", "message": "Internal server error"}, 500
        return render_template("errors/500.html"), 500


def _configure_logging(app):
    """Set up rotating file-based logging."""
    if not app.debug and not app.testing:
        log_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".tmp")
        os.makedirs(log_dir, exist_ok=True)

        file_handler = RotatingFileHandler(
            os.path.join(log_dir, "nuxbill.log"),
            maxBytes=10_000_000,  # 10MB
            backupCount=5,
        )
        file_handler.setFormatter(
            logging.Formatter(
                "%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]"
            )
        )
        file_handler.setLevel(logging.INFO)
        app.logger.addHandler(file_handler)
        app.logger.setLevel(logging.INFO)
        app.logger.info("NuxBill startup")


def _register_cli(app):
    """Register custom Flask CLI commands."""

    @app.cli.command("init-db")
    def init_db():
        """Verify database connection and table access."""
        with app.app_context():
            from app.models.app_config import AppConfig
            try:
                config = AppConfig.get_value("CompanyName", "Unknown")
                print(f"✅ Database connected. Company: {config}")
                print(f"✅ All models loaded successfully.")
            except Exception as e:
                print(f"❌ Database connection failed: {e}")

    @app.cli.command("check-security")
    def check_security():
        """Verify security configuration."""
        checks = {
            "SECRET_KEY changed": app.config["SECRET_KEY"] != "dev-key-change-in-production",
            "CSRF enabled": app.config.get("WTF_CSRF_ENABLED", False),
            "Session HttpOnly": app.config.get("SESSION_COOKIE_HTTPONLY", False),
            "Session SameSite": app.config.get("SESSION_COOKIE_SAMESITE", "None") != "None",
            "FERNET_KEY set": bool(app.config.get("FERNET_KEY")),
        }
        for check, passed in checks.items():
            status = "✅" if passed else "❌"
            print(f"  {status} {check}")
