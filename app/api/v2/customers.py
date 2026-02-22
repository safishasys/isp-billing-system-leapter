from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from typing import List
import logging

from app.database import get_db, AsyncSession
from app.models.customer import Customer
from app.models.router import Router
from app.models.plan import Plan
from app.schemas.core import CustomerCreate, CustomerResponse
from app.utils.crypto import Crypto
from app.services.mikrotik_async import AsyncMikroTikService
from app.api.v2.auth import require_admin

logger = logging.getLogger("nuxbill.customers")

router = APIRouter()

MAX_PAGE_LIMIT = 500


@router.get("/", response_model=List[CustomerResponse])
async def get_customers(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_admin),
):
    """List all customers. Requires admin."""
    limit = max(1, min(limit, MAX_PAGE_LIMIT))
    skip = max(0, skip)
    result = await db.execute(select(Customer).offset(skip).limit(limit))
    return result.scalars().all()


@router.post("/", response_model=CustomerResponse, status_code=status.HTTP_201_CREATED)
async def create_customer(
    customer_data: CustomerCreate,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_admin),
):
    """Create a new customer. Requires admin."""
    # Check duplicate username
    existing = await db.execute(
        select(Customer).where(Customer.username == customer_data.username)
    )
    if existing.scalars().first():
        raise HTTPException(status_code=400, detail="Username already exists")

    # Password confirmation is validated by Pydantic schema (model_validator)

    new_customer = Customer(
        username=customer_data.username,
        fullname=customer_data.fullname,
        email=customer_data.email,
        phonenumber=customer_data.phonenumber,
        address=customer_data.address,
        city=customer_data.city,
        password=Crypto.encrypt(customer_data.password),
        pppoe_password=Crypto.encrypt(customer_data.password),
        service_type=customer_data.type,
        status=customer_data.status,
        auto_renewal=customer_data.auto_renewal,
    )

    db.add(new_customer)
    await db.commit()
    await db.refresh(new_customer)
    return new_customer


@router.get("/{customer_id}", response_model=CustomerResponse)
async def get_customer(
    customer_id: int,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_admin),
):
    """Get customer details. Requires admin."""
    result = await db.execute(select(Customer).where(Customer.id == customer_id))
    customer = result.scalars().first()
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    return customer


@router.post("/{customer_id}/enable", status_code=200)
async def enable_customer_service(
    customer_id: int,
    router_id: int,
    plan_id: int,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_admin),
):
    """Enable customer service on MikroTik. Requires admin."""
    # Fetch Customer
    result = await db.execute(select(Customer).where(Customer.id == customer_id))
    customer = result.scalars().first()
    if not customer:
        raise HTTPException(404, "Customer not found")

    # Fetch Router
    result = await db.execute(select(Router).where(Router.id == router_id))
    target_router = result.scalars().first()
    if not target_router:
        raise HTTPException(404, "Router not found")

    # Fetch Plan
    result = await db.execute(select(Plan).where(Plan.id == plan_id))
    plan = result.scalars().first()
    if not plan:
        raise HTTPException(404, "Plan not found")

    # Decrypt password for router
    try:
        if customer.pppoe_password:
            router_pwd = Crypto.decrypt(customer.pppoe_password)
        else:
            router_pwd = Crypto.decrypt(customer.password)
    except (ValueError, Exception) as e:
        logger.error(f"Failed to decrypt password for customer {customer.username}: {e}")
        raise HTTPException(500, "Password decryption failed. Check FERNET_KEY config.")

    # Call Async Service
    success, msg = await AsyncMikroTikService.enable_user(
        target_router.name,
        customer.username,
        router_pwd,
        plan.name_plan,
        customer.service_type or "Hotspot",
    )

    if not success:
        raise HTTPException(500, f"Router Sync Failed: {msg}")

    return {"message": "Customer enabled successfully", "router": target_router.name}
