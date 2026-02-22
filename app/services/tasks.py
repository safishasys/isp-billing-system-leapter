import asyncio
from datetime import datetime, date
from sqlalchemy import select, and_, or_
from app.database import AsyncSessionLocal
from app.models.user_recharge import UserRecharge
from app.services.mikrotik_async import AsyncMikroTikService
import logging

logger = logging.getLogger("uh_tasks")

class TaskService:
    """
    Background Task Logic.
    Intended to be run by APScheduler or FastAPI BackgroundTasks.
    """
    
    @staticmethod
    async def check_expired_users(ctx=None):
        """
        Check for expired user recharges and disconnect them.
        Run via ARQ (ctx provided) or directly (ctx=None).
        """
        logger.info("Starting expiration check...")
        async with AsyncSessionLocal() as session:
            now = datetime.now()
            today = now.date()
            current_time = now.time()
            
            # Query for active recharges that are expired
            # Logic: (Expires before today) OR (Expires today AND time passed)
            stmt = select(UserRecharge).where(
                UserRecharge.status == 'on',
                or_(
                    UserRecharge.expiration < today,
                    and_(UserRecharge.expiration == today, UserRecharge.time < current_time)
                )
            )
            
            result = await session.execute(stmt)
            expired_recharges = result.scalars().all()
            
            count = 0
            for recharge in expired_recharges:
                logger.info(f"Processing expired user: {recharge.username}")
                
                # 1. Kick/Disable on Router
                # We need router name. 'routers' column likely stores it.
                router_name = recharge.routers
                
                # We should probably Disable, not just Kick, to prevent auto-reconnect
                # But typically 'off' status in DB prevents RADIUS login (if using RADIUS).
                # If using Hotspot local users, we must Disable.
                
                # Let's try Disable first
                success, msg = await AsyncMikroTikService.disable_user(
                    router_name, 
                    recharge.username, 
                    recharge.type or "Hotspot"
                )
                
                if success:
                    logger.info(f"Disabled {recharge.username} on {router_name}")
                else:
                    logger.error(f"Failed to disable {recharge.username}: {msg}")
                
                # 2. Update DB
                recharge.status = 'off'
                count += 1
            
            if count > 0:
                await session.commit()
                logger.info(f"Processed {count} expired users.")
            else:
                logger.debug("No expired users found.")
