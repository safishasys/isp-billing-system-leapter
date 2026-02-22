from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy import select
from typing import List, Optional
from datetime import datetime
import logging

from app.database import get_db, AsyncSession
from app.models.payment_gateway import PaymentGateway
from app.models.customer import Customer
from app.models.plan import Plan
from app.schemas.core import PlanResponse
from app.services.billing_async import AsyncBillingService
from app.api.v2.auth import require_auth

logger = logging.getLogger("nuxbill.transactions")

router = APIRouter()


# Schema for Payment
from pydantic import BaseModel


class PaymentRequest(BaseModel):
    customer_id: int
    plan_id: int
    phone_number: str
    method: str = "mpesa"  # mpesa, paypal, xendit


class MpesaCallback(BaseModel):
    Body: dict


@router.post("/pay", status_code=200)
async def initiate_payment(
    payment: PaymentRequest,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_auth),
):
    """Start an async payment process. Requires authentication."""
    # 1. Validate Customer
    result = await db.execute(
        select(Customer).where(Customer.id == payment.customer_id)
    )
    customer = result.scalars().first()
    if not customer:
        raise HTTPException(404, "Customer not found")

    # 2. Validate Plan and get real price
    result = await db.execute(select(Plan).where(Plan.id == payment.plan_id))
    plan = result.scalars().first()
    if not plan:
        raise HTTPException(404, "Plan not found")

    amount = plan.price + (plan.vat or 0)

    if amount <= 0:
        raise HTTPException(400, "Invalid plan price")

    # 3. Call Billing Service
    if payment.method == "mpesa":
        resp = await AsyncBillingService.initiate_mpesa_stk(
            payment.phone_number,
            amount,
            customer.username,
            f"/api/v2/payments/callback/mpesa",
        )
        return {"status": "initiated", "amount": amount, "gateway_response": resp}
    else:
        raise HTTPException(400, "Unsupported payment method")


@router.post("/callback/mpesa", status_code=200)
async def mpesa_webhook(callback_data: MpesaCallback):
    """
    M-PESA callback webhook.
    NOT authenticated — Safaricom sends this directly.
    Secured by validating the callback structure.
    """
    logger.info("Received M-PESA callback")
    await AsyncBillingService.process_mpesa_callback(callback_data.dict())
    return {"ResultCode": 0, "ResultDesc": "Accepted"}
