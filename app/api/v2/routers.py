from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from typing import List

from app.database import get_db, AsyncSession
from app.models.router import Router
from app.schemas.core import RouterCreate, RouterResponse, RouterUpdate
from app.utils.crypto import Crypto
from app.services.mikrotik_async import AsyncMikroTikService
from app.api.v2.auth import require_admin

router = APIRouter()

MAX_PAGE_LIMIT = 500


@router.get("/", response_model=List[RouterResponse])
async def get_routers(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_admin),
):
    """List all routers. Requires admin."""
    limit = max(1, min(limit, MAX_PAGE_LIMIT))
    skip = max(0, skip)
    result = await db.execute(select(Router).offset(skip).limit(limit))
    return result.scalars().all()


@router.post("/", response_model=RouterResponse, status_code=status.HTTP_201_CREATED)
async def create_router(
    router_data: RouterCreate,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_admin),
):
    """Create a new router. Requires admin."""
    # Check duplicate name
    existing = await db.execute(select(Router).where(Router.name == router_data.name))
    if existing.scalars().first():
        raise HTTPException(status_code=400, detail="Router name already exists")

    # Encrypt password
    enc_password = Crypto.encrypt(router_data.password)

    new_router = Router(
        name=router_data.name,
        ip_address=router_data.ip_address,
        username=router_data.username,
        password=enc_password,
        description=router_data.description,
        coordinates=router_data.coordinates,
        status=router_data.status,
        coverage=router_data.coverage,
        enabled=router_data.enabled,
    )

    db.add(new_router)
    await db.commit()
    await db.refresh(new_router)
    return new_router


@router.get("/{router_id}", response_model=RouterResponse)
async def get_router(
    router_id: int,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_admin),
):
    """Get router details. Requires admin."""
    result = await db.execute(select(Router).where(Router.id == router_id))
    db_router = result.scalars().first()
    if not db_router:
        raise HTTPException(status_code=404, detail="Router not found")
    return db_router


@router.put("/{router_id}", response_model=RouterResponse)
async def update_router(
    router_id: int,
    router_update: RouterUpdate,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_admin),
):
    """Update router. Requires admin."""
    result = await db.execute(select(Router).where(Router.id == router_id))
    db_router = result.scalars().first()
    if not db_router:
        raise HTTPException(status_code=404, detail="Router not found")

    update_data = router_update.model_dump(exclude_unset=True)

    if "password" in update_data and update_data["password"]:
        update_data["password"] = Crypto.encrypt(update_data["password"])

    for key, value in update_data.items():
        setattr(db_router, key, value)

    await db.commit()
    await db.refresh(db_router)
    return db_router


@router.delete("/{router_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_router(
    router_id: int,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_admin),
):
    """Delete router. Requires admin."""
    result = await db.execute(select(Router).where(Router.id == router_id))
    db_router = result.scalars().first()
    if not db_router:
        raise HTTPException(status_code=404, detail="Router not found")

    await db.delete(db_router)
    await db.commit()
    return None


@router.post("/{router_id}/kick-user", status_code=200)
async def kick_user(
    router_id: int,
    username: str,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_admin),
):
    """Kick a user from MikroTik. Requires admin."""
    result = await db.execute(select(Router).where(Router.id == router_id))
    db_router = result.scalars().first()
    if not db_router:
        raise HTTPException(status_code=404, detail="Router not found")

    success, msg = await AsyncMikroTikService.kick_user(db_router.name, username)
    if not success:
        raise HTTPException(status_code=500, detail=msg)

    return {"message": f"User {username} kicked successfully", "router": db_router.name}
