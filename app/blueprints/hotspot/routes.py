from flask import render_template, request, redirect, url_for, session, jsonify, current_app
from app.blueprints.hotspot import hotspot_bp
from app.models.plan import Plan
from app.models.voucher import Voucher
from app.extensions import db
from datetime import datetime
from app.services.billing_async import AsyncBillingService

@hotspot_bp.route("/login", methods=["GET"])
def login():
    # Capture MikroTik params
    mac = request.args.get("mac", "")
    ip = request.args.get("ip", "")
    username = request.args.get("username", "")
    link_login = request.args.get("link-login", "")
    link_orig = request.args.get("link-orig", "")
    error = request.args.get("error", "")
    
    # store in session for post
    session["mikrotik_login_url"] = link_login
    session["mikrotik_orig_url"] = link_orig
    
    # Fetch Hotspot plans for "Buy Internet"
    plans = Plan.query.filter_by(type="Hotspot", enabled=True, is_radius=False).all()
    
    return render_template("login.html", 
                         mac=mac, 
                         ip=ip, 
                         username=username, 
                         error=error,
                         plans=plans,
                         link_login_only=link_login)

@hotspot_bp.route("/login", methods=["POST"])
def login_post():
    code = request.form.get("code", "").strip()
    mac = request.form.get("mac", "")
    
    # 1. Check Voucher
    # 1. Check Voucher
    voucher = Voucher.query.filter_by(code=code).first()
    
    if not voucher or not voucher.is_valid:
        plans = Plan.query.filter_by(type="Hotspot", enabled=True, is_radius=False).all()
        msg = "Invalid Voucher" if not voucher else "Voucher Expired"
        return render_template("login.html", error=msg, plans=plans, mac=mac)
    
    # 2. Mark Used (Target First Use Only)
    if voucher.is_unused:
        voucher.status = "used"
        voucher.used_by_mac = mac
        voucher.used_date = datetime.utcnow()
        
        # Set RADIUS Expiration (Starts the clock)
        # Format: Feb 19 2026 10:00:00
        from app.models.radius import RadCheck
        exp_date = voucher.expiry_date
        if exp_date:
            exp_str = exp_date.strftime("%d %b %Y %H:%M:%S")
            # Check if exists (unlikely for new)
            rc_exp = RadCheck(username=code, attribute="Expiration", op=":=", value=exp_str)
            db.session.add(rc_exp)

        db.session.commit()
    
    # 3. Redirect to MikroTik
    mikrotik_login = request.form.get("link-login-only")
    if mikrotik_login:
        # Standard MikroTik Hotspot Login
        return redirect(f"{mikrotik_login}?username={code}&password={code}")
    else:
        return "Login Successful! (No Router Detected)"

@hotspot_bp.route("/payment/init", methods=["POST"])
async def init_payment():
    data = request.get_json()
    phone = data.get("phone")
    recipient_phone = data.get("recipient_phone")
    plan_id = data.get("plan_id")
    
    # Target User logic
    target_username = recipient_phone if recipient_phone else phone
    
    # Get plan
    plan = Plan.query.get(plan_id)
    if not plan:
        return jsonify({"success": False, "message": "Plan not found"}), 404
        
    amount = plan.price

    try:
        resp = await AsyncBillingService.initiate_mpesa_stk(
            phone_number=phone,
            amount=amount,
            account_ref=target_username,
            callback_path="/api/v2/payments/callback/mpesa",
            plan_id=plan.id
        )
        return jsonify({"success": True, "message": "STK Push Sent"})
    except Exception as e:
        current_app.logger.error(f"Hotspot Payment Error: {e}")
        return jsonify({"success": False, "message": str(e)}), 500

@hotspot_bp.route("/status")
def status():
    return render_template("status.html")

@hotspot_bp.route("/logout")
def logout():
    # Redirect to MikroTik logout (generic IP)
    return redirect("http://10.5.50.1/logout")
