"""
Async M-PESA Billing Service.
Handles STK Push initiation and callback processing.
"""

import aiohttp
import base64
import logging
import os
from datetime import datetime, timezone
from sqlalchemy import select

from app.database import AsyncSessionLocal
from app.models.payment_gateway import PaymentGateway
from app.models.customer import Customer
from app.models.plan import Plan
from app.services.activation import ActivationService

logger = logging.getLogger("nuxbill.billing")


class AsyncBillingService:
    """
    Async Handler for M-PESA Payment Gateway.
    """

    @staticmethod
    def _get_mpesa_config():
        """Load M-PESA config from environment."""
        return {
            "consumer_key": os.environ.get("MPESA_CONSUMER_KEY", ""),
            "consumer_secret": os.environ.get("MPESA_CONSUMER_SECRET", ""),
            "shortcode": os.environ.get("MPESA_SHORTCODE", "174379"),
            "passkey": os.environ.get("MPESA_PASSKEY", ""),
            "callback_base": os.environ.get("MPESA_CALLBACK_BASE_URL", "http://localhost:5000"),
            "env": os.environ.get("MPESA_ENV", "sandbox"),  # sandbox or production
        }

    @staticmethod
    def _get_base_url(env: str) -> str:
        if env == "production":
            return "https://api.safaricom.co.ke"
        return "https://sandbox.safaricom.co.ke"

    @staticmethod
    async def _get_access_token(config: dict) -> str:
        """Fetch OAuth access token from M-PESA API."""
        base_url = AsyncBillingService._get_base_url(config["env"])
        auth_url = f"{base_url}/oauth/v1/generate?grant_type=client_credentials"

        credentials = base64.b64encode(
            f"{config['consumer_key']}:{config['consumer_secret']}".encode()
        ).decode()

        async with aiohttp.ClientSession() as session:
            async with session.get(
                auth_url,
                headers={"Authorization": f"Basic {credentials}"},
                timeout=aiohttp.ClientTimeout(total=15),
            ) as resp:
                if resp.status != 200:
                    body = await resp.text()
                    raise Exception(f"M-PESA auth failed ({resp.status}): {body}")
                data = await resp.json()
                return data["access_token"]

    @staticmethod
    async def initiate_mpesa_stk(
        phone_number: str, amount: float, account_ref: str, callback_path: str, plan_id: int
    ):
        """
        Start an M-PESA STK Push asynchronously AND save pending transaction.
        account_ref: The BENEFICIARY (username/phone) to credit.
        """
        config = AsyncBillingService._get_mpesa_config()

        if not config["consumer_key"] or not config["passkey"]:
            logger.warning("M-PESA not configured. Returning mock response.")
            return {
                "ResponseCode": "0",
                "CustomerMessage": "[DEV MODE] M-PESA not configured. Set MPESA_* env vars.",
            }

        # Get OAuth token
        try:
            access_token = await AsyncBillingService._get_access_token(config)
        except Exception as e:
            logger.error(f"Failed to get token: {e}")
            raise

        # Build STK Push
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
        password = base64.b64encode(
            f"{config['shortcode']}{config['passkey']}{timestamp}".encode()
        ).decode()

        callback_url = f"{config['callback_base']}{callback_path}"

        payload = {
            "BusinessShortCode": config["shortcode"],
            "Password": password,
            "Timestamp": timestamp,
            "TransactionType": "CustomerPayBillOnline",
            "Amount": int(amount),
            "PartyA": phone_number,
            "PartyB": config["shortcode"],
            "PhoneNumber": phone_number,
            "CallBackURL": callback_url,
            "AccountReference": account_ref,
            "TransactionDesc": "Internet Payment",
        }

        base_url = AsyncBillingService._get_base_url(config["env"])
        stk_url = f"{base_url}/mpesa/stkpush/v1/processrequest"

        async with aiohttp.ClientSession() as session:
            async with session.post(
                stk_url,
                json=payload,
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Content-Type": "application/json",
                },
                timeout=aiohttp.ClientTimeout(total=30),
            ) as resp:
                data = await resp.json()
                logger.info(f"STK Push response: {data}")

                # Save Transaction to DB
                checkout_req_id = data.get("CheckoutRequestID")
                if checkout_req_id:
                    async with AsyncSessionLocal() as db_session:
                        # Fetch plan details mostly for the record
                        stmt = select(Plan).where(Plan.id == plan_id)
                        plan_res = await db_session.execute(stmt)
                        plan = plan_res.scalars().first()
                        plan_name = plan.name_plan if plan else "Unknown"

                        new_trx = PaymentGateway(
                            username=account_ref, # BENEFICIARY
                            gateway="mpesa",
                            gateway_trx_id=checkout_req_id, # Key for callback lookup
                            plan_id=plan_id,
                            plan_name=plan_name,
                            price=str(amount),
                            status=1, # Unpaid
                            routers_id=0,
                            routers="All",
                            created_date=datetime.now(timezone.utc),
                            pg_request=str(payload)
                        )
                        db_session.add(new_trx)
                        await db_session.commit()
                        logger.info(f"Created pending transaction for {account_ref}, req_id={checkout_req_id}")

                return data

    @staticmethod
    async def process_mpesa_callback(data: dict):
        """
        Handle M-PESA Callback (Webhook).
        Update transaction status and activate service.
        """
        logger.info(f"Processing M-PESA Callback: {data}")

        stk_callback = data.get("Body", {}).get("stkCallback", {})
        result_code = stk_callback.get("ResultCode")
        
        # CheckoutRequestID is the link between the push and the callback
        checkout_request_id = stk_callback.get("CheckoutRequestID", "")

        async with AsyncSessionLocal() as session:
            # Find pending transaction by CheckoutRequestID (stored in gateway_trx_id)
            stmt = select(PaymentGateway).where(
                PaymentGateway.gateway_trx_id == checkout_request_id
            )
            result = await session.execute(stmt)
            transaction = result.scalars().first()

            if not transaction:
                logger.warning(f"No pending transaction found for ReqID: {checkout_request_id}")
                return False

            if result_code == 0:
                # Payment Successful
                metadata_items = stk_callback.get("CallbackMetadata", {}).get("Item", [])
                meta = {}
                for item in metadata_items:
                    meta[item.get("Name")] = item.get("Value")

                mpesa_receipt = meta.get("MpesaReceiptNumber", "")
                
                # Mark as Paid
                transaction.status = 2 # Paid
                transaction.pg_paid_response = mpesa_receipt
                transaction.paid_date = datetime.now(timezone.utc)
                transaction.trx_invoice = mpesa_receipt
                
                await session.commit()
                logger.info(f"Transaction {transaction.id} marked as PAID. Receipt: {mpesa_receipt}")

                # ACTIVATE SERVICE (Gift Voucher logic handled here)
                # transaction.username is already set to beneficiary from initiate_mpesa_stk
                success, msg = await ActivationService.activate_service_async(session, transaction)
                if success:
                    logger.info(f"Service Activated: {msg}")
                else:
                    logger.error(f"Service Activation Failed: {msg}")

            else:
                # Payment Failed / Cancelled
                transaction.status = 3 # Failed
                transaction.pg_paid_response = str(result_code) # store error code
                await session.commit()
                logger.warning(f"Payment failed: Code {result_code}")

        return True
