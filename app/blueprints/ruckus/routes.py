from flask import render_template, request, redirect, session, jsonify, current_app
from app.blueprints.ruckus import ruckus_bp
from app.models.plan import Plan
from app.models.voucher import Voucher
from datetime import datetime
from app.extensions import db
from app.services.billing_async import AsyncBillingService


@ruckus_bp.route("/login", methods=["GET"])
def login():
    # Ruckus unique params
    # sip=ClientIP, mac=ClientMAC, url=OriginalURL, nbiession=SessionID
    sip = request.args.get("sip", "")
    mac = request.args.get("mac", "")
    orig_url = request.args.get("url", "")
    session_id = request.args.get("nbiession", "")
    error = request.args.get("error", "")

    # Store in session for post-back
    session["ruckus_sip"] = sip
    session["ruckus_mac"] = mac
    session["ruckus_orig_url"] = orig_url
    session["ruckus_session_id"] = session_id
    
    # Ruckus expects post to: http://<ap_ip>:9997/login or similar default
    # But usually external portal posts back to controller/AP
    # We will construct the post-back URL in the template or handle it here

    # Fetch Hotspot plans for "Buy Internet"
    plans = Plan.query.filter_by(type="Hotspot", enabled=True).all()
    
    return render_template("ruckus_login.html", 
                         mac=mac, 
                         sip=sip,
                         nbiession=session_id,
                         error=error,
                         plans=plans)

@ruckus_bp.route("/login", methods=["POST"])
def login_post():
    code = request.form.get("code", "").strip()
    mac = request.form.get("mac", "")
    sip = request.form.get("sip", "")
    session_id = request.form.get("nbiession", "")
    
    # 1. Validate Voucher
    # 1. Validate Voucher
    voucher = Voucher.query.filter_by(code=code).first()
    
    if not voucher or not voucher.is_valid:
        plans = Plan.query.filter_by(type="Hotspot", enabled=True).all()
        msg = "Invalid Voucher" if not voucher else "Voucher Expired"
        return render_template("ruckus_login.html", error=msg, plans=plans, mac=mac, sip=sip, nbiession=session_id)
    
    # ... (Ruckus Auth Logic skipped for brevity, assumed browser post)
    
    # Mark voucher used (if new)
    if voucher.is_unused:
        voucher.status = "used"
        voucher.used_by_mac = mac
        voucher.used_date = datetime.utcnow()
        
        # Set RADIUS Expiration (Starts the clock)
        from app.models.radius import RadCheck
        exp_date = voucher.expiry_date
        if exp_date:
            exp_str = exp_date.strftime("%d %b %Y %H:%M:%S")
            rc_exp = RadCheck(username=code, attribute="Expiration", op=":=", value=exp_str)
            db.session.add(rc_exp)

        db.session.commit()

    # Redirect user to AP to finish auth
    # The user's browser must hit this URL to authenticate with the AP
    return redirect(f"http://{sip or request.remote_addr}:9997/login?username={code}&password={code}")

@ruckus_bp.route("/payment/init", methods=["POST"])
async def init_payment():
    data = request.get_json()
    phone = data.get("phone")
    recipient_phone = data.get("recipient_phone")
    plan_id = data.get("plan_id")

    # Determine Beneficiary
    # If recipient_phone is provided, the voucher/service goes to them.
    # Otherwise, it goes to the payer (phone).
    target_username = recipient_phone if recipient_phone else phone

    # Get Plan Price
    plan = Plan.query.get(plan_id)
    if not plan:
        return jsonify({"success": False, "message": "Plan not found"}), 404

    amount = plan.price # In real implementation, include VAT/etc.

    # Initiate STK Push
    # We send the STK push to the PAYER (phone), but attach the BENEFICIARY (target_username) to the transaction record
    # AsyncBillingService handles creating the PaymentGateway record
    
    try:
        # Note: We need to modify AsyncBillingService to accept target_username explicitly if different from phone
        # For now, we assume initiate_mpesa_stk takes (phone, amount, account_ref, callback)
        # We use target_username as the account_ref so the callback knows who to credit.
        
        resp = await AsyncBillingService.initiate_mpesa_stk(
            phone_number=phone,
            amount=amount,
            account_ref=target_username, # User to credit (Beneficiary)
            callback_path="/api/v2/payments/callback/mpesa",
            plan_id=plan.id
        )
        return jsonify({"success": True, "message": "STK Push Sent", "debug": resp})
    except Exception as e:
        current_app.logger.error(f"Payment Init Error: {e}")
        return jsonify({"success": False, "message": str(e)}), 500
