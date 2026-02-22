"""
Voucher Service — Generation & Management
"""

import csv
import io
import secrets
import string
from datetime import datetime

from app.extensions import db
from app.models.voucher import Voucher
from app.models.plan import Plan
from app.models.user import User  # for generator tracking

class VoucherService:
    
    @staticmethod
    def generate_batch(plan_id, router_name, count, prefix="", length=12, type="Hotspot", generated_by=0):
        """
        Generate a batch of unique voucher codes.
        Returns: (success_count: int, batch_list: list[Voucher])
        """
        plan = Plan.query.get(plan_id)
        if not plan:
            return 0, []
        
        batch = []
        alphabet = string.digits  # Default to numeric for ease of entry
        # If length < 10, maybe alphanumeric? phpnuxbill usually uses numeric or alphanumeric.
        # Let's support alphanumeric if requested, but default numeric.
        # For better UX, let's use numeric unless configured otherwise.
        
        for _ in range(count):
            # Try to generate unique code
            unique = False
            attempts = 0
            code = ""
            
            while not unique and attempts < 10:
                random_part = ''.join(secrets.choice(alphabet) for _ in range(length))
                code = f"{prefix}{random_part}"
                
                if not Voucher.query.filter_by(code=code).first():
                    unique = True
                attempts += 1
                
            if unique:
                v = Voucher(
                    type=type,
                    routers=router_name,
                    id_plan=plan.id,
                    code=code,
                    status="unused",
                    generated_by=generated_by,
                    created_at=datetime.utcnow()
                )
                db.session.add(v)
                batch.append(v)
        
        try:
            db.session.commit()
            return len(batch), batch
        except Exception as e:
            db.session.rollback()
            return 0, []

    @staticmethod
    def activate_voucher(code, mac_address):
        """
        Activate a voucher code for a specific MAC.
        Returns: (success: bool, message: str, plan: Plan)
        """
        voucher = Voucher.query.filter_by(code=code, status="unused").first()
        if not voucher:
            return False, "Invalid or used voucher code", None
            
        plan = Plan.query.get(voucher.id_plan)
        if not plan:
            return False, "Detailed plan not found", None
            
        # Update voucher status
        voucher.status = "used"
        voucher.user = mac_address  # Used by this user/mac
        voucher.used_date = datetime.utcnow()
        
        db.session.commit()
        
        return True, "Voucher activated successfully", plan

    @staticmethod
    def export_csv(batch_vouchers):
        """Generate CSV string for a list of vouchers."""
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['Code', 'Plan', 'Price', 'Type'])
        
        for v in batch_vouchers:
            plan = Plan.query.get(v.id_plan)
            price = plan.price if plan else "0"
            name = plan.name_plan if plan else "Unknown"
            writer.writerow([v.code, name, price, v.type])
            
        return output.getvalue()
