"""
Billing Service — Core business logic for recharges, expiration, renewal.
This is the heart of NuxBill.

BEHAVIORAL RULES (from gemini.md):
- B1: NO GRACE PERIODS — immediate disconnect on expiry
- B2: Auto-renewal from balance if customer.auto_renewal=1 and balance >= price
- B3: Immediate suspension — zero tolerance
- B5: All prices as Decimal
- B6: Invoice format: INV-YYYYMMDD-XXXXX
"""

import secrets
from datetime import date, datetime, time, timedelta

from app.extensions import db
from app.models.customer import Customer
from app.models.plan import Plan
from app.models.transaction import Transaction
from app.models.user_recharge import UserRecharge
from app.models.log import Log

class BillingService:
    """Deterministic billing operations. No guessing."""

    @staticmethod
    def generate_invoice_number():
        """Generate unique invoice: INV-YYYYMMDD-XXXXX"""
        date_part = date.today().strftime("%Y%m%d")
        random_part = secrets.token_hex(3).upper()[:5]
        return f"INV-{date_part}-{random_part}"

    @staticmethod
    def recharge_customer(customer_id, plan_id, router_name, method="Admin", admin_id=1):
        """
        Activate a plan for a customer.
        Creates both a transaction record and a user_recharge record.
        Provisioning: Enables user on MikroTik.
        Returns (success: bool, message: str)
        """
        # Import services here to avoid circular imports
        from app.services.mikrotik import MikroTikService
        from app.services.radius import RadiusService
        from app.services.notification import NotificationService
        from app.models.app_config import AppConfig

        customer = Customer.query.get(customer_id)
        if not customer:
            return False, "Customer not found"

        plan = Plan.query.get(plan_id)
        if not plan:
            return False, "Plan not found"

        if not plan.enabled:
            return False, "Plan is disabled"

        # Calculate expiration
        now = datetime.now()
        expiration = BillingService._calculate_expiration(now, plan)
        invoice_no = BillingService.generate_invoice_number()

        try:
            # 1. Create Transaction (Immutable)
            txn = Transaction(
                invoice=invoice_no,
                username=customer.username,
                user_id=customer.id,
                plan_name=plan.name_plan,
                price=plan.price,
                recharged_on=now.date(),
                recharged_time=now.time(),
                expiration=expiration.date(),
                time=expiration.time(),
                method=method,
                routers=router_name,
                type=plan.type,
                admin_id=admin_id
            )
            db.session.add(txn)

            # 2. Update/Create UserRecharge (Active State)
            existing = UserRecharge.query.filter_by(
                customer_id=customer_id,
                routers=router_name
            ).first()

            if existing:
                existing.plan_id = plan.id
                existing.namebp = plan.name_plan
                existing.recharged_on = now.date()
                existing.recharged_time = now.time()
                existing.expiration = expiration.date()
                existing.time = expiration.time()
                existing.method = method
                existing.type = plan.type
                existing.status = "on"
                existing.admin_id = admin_id
            else:
                recharge = UserRecharge(
                    customer_id=customer_id,
                    username=customer.username,
                    plan_id=plan.id,
                    namebp=plan.name_plan,
                    recharged_on=now.date(),
                    recharged_time=now.time(),
                    expiration=expiration.date(),
                    time=expiration.time(),
                    status="on",
                    method=method,
                    routers=router_name,
                    type=plan.type,
                    admin_id=admin_id
                )
                db.session.add(recharge)

            customer.status = "Active"
            
            db.session.commit()

            # 3. Provisioning (RADIUS + CoA/API)
            # RADIUS is now MANDATORY for authentication/accounting.
            # We still use MikroTik API for immediate disconnects (CoA backup) or other functions.
            
            # A. Sync Plan Attributes to RADIUS (Group)
            r_sync, r_msg = RadiusService.sync_plan(plan.id)
            if not r_sync:
                Log.add("Error", f"RADIUS Plan Sync Failed: {r_msg}", customer.id, "System")
            
            # B. Add/Update User in RADIUS
            prov_success, prov_msg = RadiusService.add_user(customer.username, customer.password, plan.name_plan, plan.type)
            
            # C. Set Expiry in RADIUS
            RadiusService.set_user_expiry(customer.username, expiration)
            
            # D. Optional: Immediate kick if user is online (CoA or API) so they reconnect with new plan
            # For now, we use API to bounce the user if they are on a specific router
            if existing and existing.routers:
                 MikroTikService.kick_user(existing.routers, customer.username, plan.type)
            
            if not prov_success:
                Log.add("Error", f"Billing success but Provisioning failed: {prov_msg}", customer.id, "System")
                return True, f"Recharged in DB, but Router/RADIUS Sync Failed: {prov_msg}"
            
            # 4. Notification
            NotificationService.send_message(
                customer.id, 
                f"Recharge Successful! Plan: {plan.name_plan}. Expires: {expiration.strftime('%Y-%m-%d')}"
            )

            return True, f"Recharged successfully. Invoice: {invoice_no}"

        except Exception as e:
            db.session.rollback()
            return False, f"System Error: {str(e)}"

    @staticmethod
    def check_expired_users():
        """
        The Reaper: Checks for expired users, attempts auto-renew, or disconnects.
        Run locally every minute via Scheduler.
        """
        from app.services.mikrotik import MikroTikService
        from app.services.radius import RadiusService
        from app.services.notification import NotificationService
        from app.models.app_config import AppConfig
        
        # We need precise comparison (Date + Time)
        # In phpnuxbill, expiration is DATE and time is TIME.
        now = datetime.now()
        today = now.date()
        current_time = now.time()
        
        # Get candidates who expire TODAY or BEFORE today and are still 'on'
        candidates = UserRecharge.query.filter(
            UserRecharge.status == "on",
            UserRecharge.expiration <= today
        ).all()
        
        expired_count = 0
        
        for user_recharge in candidates:
            # Combine to full datetime
            expire_dt = datetime.combine(user_recharge.expiration, user_recharge.time)
            
            if now >= expire_dt:
                # User is expired.
                customer = Customer.query.get(user_recharge.customer_id)
                plan = Plan.query.get(user_recharge.plan_id)
                
                # A. Try Auto-Renew
                # TODO: Implement auto-renewal check here
                # renewed = BillingService.auto_renew(customer, user_recharge, plan)
                # if renewed: continue

                # B. Disconnect (The Reaper)
                print(f"[*] Expiring user {user_recharge.username}...")
                
                # 1. Update DB
                user_recharge.status = "off"
                customer.status = "Inactive"
                
                # 2. Provisioning Disconnect
                # 2. Provisioning Disconnect (Mandatory RADIUS)
                
                # A. Remove from RADIUS DB
                RadiusService.remove_user(user_recharge.username)
                
                # B. Immediate Kick via API (Hybrid)
                # If we know the router, we kick them to force re-authentication (which will fail)
                if user_recharge.routers:
                    MikroTikService.kick_user(user_recharge.routers, user_recharge.username, user_recharge.type)
                
                # 3. Notify
                NotificationService.send_message(customer.id, "Your specific plan has expired. Please recharge to continue service.")
                
                expired_count += 1
        
        if expired_count > 0:
            db.session.commit()
            
        return expired_count

    @staticmethod
    def _calculate_expiration(start_dt, plan):
        """Calculate exact expiration datetime."""
        # Start from current time
        val = plan.validity
        unit = plan.validity_unit
        
        if unit == "Mins":
            return start_dt + timedelta(minutes=val)
        elif unit == "Hrs":
            return start_dt + timedelta(hours=val)
        elif unit == "Days":
            return start_dt + timedelta(days=val)
        elif unit == "Months":
            return start_dt + timedelta(days=val * 30) # approx
        else:
            return start_dt + timedelta(days=val)
