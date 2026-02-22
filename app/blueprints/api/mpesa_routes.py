"""
M-PESA Routes (Public API)
"""

from flask import request, jsonify

from app.blueprints.api import api_bp
from app.services.mpesa import MpesaService

@api_bp.route("/mpesa/callback", methods=["POST"])
def mpesa_callback():
    """
    Public endpoint for Safaricom callbacks.
    CSRF Exempt (handled by API Blueprint).
    """
    data = request.get_json()
    if not data:
        return jsonify({"result": "no data"}), 400
        
    # Process asynchronously? ideally yes (Celery), but for MVP sync is okay if fast.
    MpesaService.process_callback(data)
    
    # Must acknowledge receipt to Safaricom
    return jsonify({"ResultCode": 0, "ResultDesc": "Accepted"})
