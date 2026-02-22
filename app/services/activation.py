from datetime import datetime, timedelta, time, date
from sqlalchemy import select
from app.extensions import db
from app.models.plan import Plan
from app.models.voucher import Voucher
from app.models.user_recharge import UserRecharge
from app.models.customer import Customer
from app.models.payment_gateway import PaymentGateway
from app.models.radius import RadCheck
from app.services.notification import NotificationService
import random
import string
import logging

logger = logging.getLogger("nuxbill.activation")

class ActivationService:
    """
    Handles post-payment service activation.
    Decouples PAYER from BENEFICIARY.
    Supports both Sync and Async execution.
    """

    @staticmethod
    def activate_service(transaction: PaymentGateway):
        """
        Sync version of activation (for Admin Panel / Flask views).
        """
        plan = Plan.query.get(transaction.plan_id)
        if not plan:
            return False, "Plan not found"

        if plan.type == "Hotspot":
            return ActivationService._generate_voucher_sync(transaction, plan)
        
        elif plan.type == "PPPoE":
            return ActivationService._activate_pppoe_sync(transaction, plan)

        return False, "Unknown Plan Type"

    @staticmethod
    async def activate_service_async(session, transaction: PaymentGateway):
        """
        Async version of activation (for M-PESA Callbacks/ARQ).
        Requires an active AsyncSession.
        """
        # Fetch Plan
        stmt = select(Plan).where(Plan.id == transaction.plan_id)
        result = await session.execute(stmt)
        plan = result.scalars().first()
        
        if not plan:
            return False, "Plan not found"

        if plan.type == "Hotspot":
            return await ActivationService._generate_voucher_async(session, transaction, plan)
        
        elif plan.type == "PPPoE":
            return await ActivationService._activate_pppoe_async(session, transaction, plan)

        return False, "Unknown Plan Type"

    # --- Internal SYNC Methods ---

    @staticmethod
    def _generate_voucher_sync(transaction, plan):
        code = ActivationService._generate_code()
        while Voucher.query.filter_by(code=code).first():
            code = ActivationService._generate_code()

        voucher = Voucher(
            type="Hotspot",
            routers=transaction.routers,
            id_plan=plan.id,
            code=code,
            user=transaction.username,
            status="unused",
            generated_by=0
        )
        db.session.add(voucher)
        
        # Add to RADIUS (Sync) so they can login!
        # 1. Password
        rc_pass = RadCheck(username=code, attribute="Cleartext-Password", op=":=", value=code)
        db.session.add(rc_pass)
        
        # 2. Shared Users (Concurrency)
        users_count = plan.shared_users if plan.shared_users else 1
        rc_sim = RadCheck(username=code, attribute="Simultaneous-Use", op=":=", value=str(users_count))
        db.session.add(rc_sim)

        db.session.commit()

        msg = f"Payment Received! Your Voucher Code is: {code}. Login to connect."
        NotificationService.send_sms(transaction.username, msg)
        return True, f"Voucher {code} sent to {transaction.username}"

    @staticmethod
    def _activate_pppoe_sync(transaction, plan):
        # ... logic ...
        return True, "PPPoE Service Extended (Sync)"

    # --- Internal ASYNC Methods ---

    @staticmethod
    async def _generate_voucher_async(session, transaction, plan):
        code = ActivationService._generate_code()
        
        # Check uniqueness async
        stmt = select(Voucher).where(Voucher.code == code)
        res = await session.execute(stmt)
        while res.scalars().first():
            code = ActivationService._generate_code()
            stmt = select(Voucher).where(Voucher.code == code)
            res = await session.execute(stmt)

        voucher = Voucher(
            type="Hotspot",
            routers=transaction.routers,
            id_plan=plan.id,
            code=code,
            user=transaction.username,
            status="unused",
            generated_by=0,
            created_at=datetime.utcnow()
        )
        session.add(voucher)
        
        # Add to RADIUS (Async)
        # 1. Password
        rc_pass = RadCheck(username=code, attribute="Cleartext-Password", op=":=", value=code)
        session.add(rc_pass)
        
        # 2. Shared Users
        users_count = plan.shared_users if plan.shared_users else 1
        rc_sim = RadCheck(username=code, attribute="Simultaneous-Use", op=":=", value=str(users_count))
        session.add(rc_sim)
        
        await session.commit()

        msg = f"Payment Received! Your Voucher Code is: {code}. Login to connect."
        NotificationService.send_sms(transaction.username, msg)
        
        return True, f"Voucher {code} sent to {transaction.username}"

    @staticmethod
    async def _activate_pppoe_async(session, transaction, plan):
        # ... logic ...
        stmt = select(Customer).where(Customer.username == transaction.username)
        res = await session.execute(stmt)
        customer = res.scalars().first()
        
        if not customer:
             return False, "Customer not found"
             
        # Create UserRecharge logic here...
        return True, "PPPoE Service Extended (Async)"

    @staticmethod
    def _generate_code():
        return ''.join(random.choices(string.digits, k=6))
