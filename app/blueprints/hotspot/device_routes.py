from flask import Blueprint, request, jsonify, render_template, session, redirect, url_for, flash
from app.extensions import db
from app.models.radius import RadCheck, RadReply
from app.models.voucher import Voucher
from app.blueprints.hotspot import hotspot_bp # Extending existing BP

# We can register this route directly on hotspot_bp in main routes, 
# or import it there. For clarity, I'll keep it here and import in __init__ or routes.

@hotspot_bp.route("/device/add", methods=["POST"])
def add_device():
    """
    Allow a logged-in user to authorize another device (e.g. Smart TV) by MAC.
    """
    # 1. Verify User is Logged In (Session or Voucher)
    # This depends on how we track session. 
    # Usually: session['username'] or session['voucher_code']
    current_user = session.get('username') or session.get('voucher_code')
    
    if not current_user:
        return jsonify({"success": False, "message": "Please login first to add a device."}), 401

    data = request.get_json()
    mac = data.get("mac", "").strip().upper()
    
    # 2. Validate MAC Format
    import re
    if not re.match(r"^([0-9A-F]{2}[:-]){5}([0-9A-F]{2})$", mac):
        return jsonify({"success": False, "message": "Invalid MAC Address format. Use AA:BB:CC:DD:EE:FF"}), 400

    # 3. Check if MAC is already authorized
    existing = RadCheck.query.filter_by(username=mac).first()
    if existing:
        return jsonify({"success": False, "message": "Device already authorized."}), 400

    # 4. Authorize Device
    # We add it to radcheck with the logic:
    # Username = MAC
    # Password = MAC (or shared secret)
    # Attribute = Cleartext-Password (or similar)
    
    # Also, we might want to link it to the main user's plan limits.
    # For now, simplistic approach: Give it access.
    
    try:
        # Add to RadCheck
        new_device = RadCheck(
            username=mac,
            attribute="Cleartext-Password",
            op=":=",
            value=mac # simple mac-auth
        )
        db.session.add(new_device)
        
        # Add a comment or tag to link to parent user?
        # Radius doesn't have a standard "Owner" field in radcheck.
        # We could use a separate table `user_devices` in the future.
        
        db.session.commit()
        
        return jsonify({"success": True, "message": f"Device {mac} authorized! Connect it to WiFi now."})
        
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": str(e)}), 500
