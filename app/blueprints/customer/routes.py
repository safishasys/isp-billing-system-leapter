from flask import render_template, request, redirect, url_for, session, flash, current_app, send_file
from app.blueprints.customer import customer_bp
from app.models.customer import Customer
from app.models.plan import Plan
from app.models.payment_gateway import PaymentGateway
from app.models.user_recharge import UserRecharge
from app.extensions import db
from werkzeug.security import check_password_hash
from functools import wraps
from datetime import datetime
import io

def customer_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'customer_id' not in session:
            return redirect(url_for('customer.login', next=request.url))
        return f(*args, **kwargs)
    return decorated_function

@customer_bp.route("/login", methods=["GET", "POST"])
def login():
    if 'customer_id' in session:
        return redirect(url_for('customer.dashboard'))

    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        
        customer = Customer.query.filter_by(username=username).first()
        
        # Check password (assuming hash, fallback to cleartext if needed for migration)
        authenticated = False
        if customer:
            if len(customer.password) > 50: # Likely Hash
                 try:
                     if check_password_hash(customer.password, password):
                         authenticated = True
                 except:
                     pass
            else: # Legacy Cleartext
                 if customer.password == password:
                     authenticated = True
        
        if authenticated:
            session['customer_id'] = customer.id
            session['customer_name'] = customer.fullname
            return redirect(url_for('customer.dashboard'))
        else:
            flash("Invalid credentials", "error")
            
    return render_template("login.html") # We'll create a customer-specific login template

@customer_bp.route("/logout")
def logout():
    session.pop('customer_id', None)
    session.pop('customer_name', None)
    return redirect(url_for('customer.login'))

@customer_bp.route("/dashboard")
@customer_required
def dashboard():
    customer = Customer.query.get(session['customer_id'])
    
    # Get active subscription
    active_sub = customer.active_subscription
    
    # Get recent transactions (PaymentGateway) that are PAID (status=2)
    transactions = PaymentGateway.query.filter_by(
        username=customer.username, # PaymentGateway stores username/phone
        status=2
    ).order_by(PaymentGateway.id.desc()).limit(10).all()
    
    # Get Customer Plans (for renewal) generally same as current plan, 
    # but maybe we want to allow upgrading? For now, just show current plan.
    current_plan = active_sub.plan if active_sub else None
    
    return render_template("dashboard.html", 
                         customer=customer, 
                         subscription=active_sub, 
                         transactions=transactions,
                         plan=current_plan)

@customer_bp.route("/invoice/<int:trx_id>")
@customer_required
def invoice(trx_id):
    customer = Customer.query.get(session['customer_id'])
    trx = PaymentGateway.query.get_or_404(trx_id)
    
    # Security check: ensure trx belongs to customer
    # Handle cases where username might be phone or username
    if trx.username != customer.username and trx.username != customer.phonenumber:
        return "Unauthorized", 403
        
    # Render Invoice Template
    return render_template("customer/invoice.html", 
                         customer=customer, 
                         trx=trx,
                         now=datetime.utcnow())

@customer_bp.route("/renew", methods=["POST"])
@customer_required
async def renew():
    data = request.form
    customer = Customer.query.get(session['customer_id'])
    active_sub = customer.active_subscription
    
    # Determine Plan
    plan_id = data.get("plan_id")
    if not plan_id and active_sub:
        plan_id = active_sub.plan_id
        
    if not plan_id:
        flash("No valid plan selected for renewal.", "error")
        return redirect(url_for('customer.dashboard'))
        
    plan = Plan.query.get(plan_id)
    if not plan:
        flash("Plan not found.", "error")
        return redirect(url_for('customer.dashboard'))
        
    # Determine Phone
    phone = data.get("phone")
    if not phone:
        phone = customer.phonenumber
        
    # Initiate M-PESA
    from app.services.billing_async import AsyncBillingService
    try:
        resp = await AsyncBillingService.initiate_mpesa_stk(
            phone_number=phone,
            amount=plan.price,
            account_ref=customer.username, # Beneficiary is the customer username
            callback_path="/api/v2/payments/callback/mpesa",
            plan_id=plan.id
        )
        flash(f"Payment initiated to {phone}. Check your phone to complete renewal.", "success")
    except Exception as e:
        current_app.logger.error(f"Renewal Error: {e}")
        flash(f"Payment failed: {str(e)}", "error")
        
    return redirect(url_for('customer.dashboard'))
