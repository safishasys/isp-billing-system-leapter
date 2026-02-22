"""
API Routes — REST API (JWT-protected)
Phase 2 skeleton. Full implementation in Sprint 10.
"""

from flask import jsonify

from app.blueprints.api import api_bp
from app.extensions import csrf


# Exempt API from CSRF (uses JWT instead)
csrf.exempt(api_bp)


@api_bp.route("/health")
def health():
    """API health check endpoint."""
    return jsonify({
        "status": "success",
        "message": "NuxBill API is running",
        "data": {
            "version": "1.0.0",
            "name": "NuxBill",
        },
    })
