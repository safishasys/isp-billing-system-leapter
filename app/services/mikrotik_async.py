
import asyncio
from app.database import get_db, AsyncSessionLocal
from app.models.router import Router
from app.utils.crypto import Crypto
from sqlalchemy import select
from librouteros import connect
from librouteros.query import Key

class AsyncMikroTikService:
    """
    Async Wrapper around librouteros using asyncio.to_thread.
    Runs blocking I/O (API calls) in a separate thread pool.
    """

    @staticmethod
    def _fetch_router_sync(router_name, session):
        """Helper to get router details inside async context."""
        stmt = select(Router).where(Router.name == router_name)
        # Note: session here must be async session
        # But we can't execute async query inside sync function easily unless we separate it.
        pass

    @staticmethod
    async def get_router_creds(router_name: str):
        """Fetch router credentials asynchronously."""
        async with AsyncSessionLocal() as session:
            stmt = select(Router).where(Router.name == router_name)
            result = await session.execute(stmt)
            router = result.scalars().first()
            
            if not router:
                return None, f"Router {router_name} not found"
            
            try:
                pwd = Crypto.decrypt(router.password)
            except Exception:
                pwd = router.password
            
            ip, port = router.ip_and_port
            return {
                "host": ip,
                "port": port,
                "username": router.username,
                "password": pwd
            }, None

    @staticmethod
    def _sync_kick_user(creds, username, service_type):
        """Synchronous blocking function to be run in thread."""
        try:
            api = connect(
                username=creds['username'],
                password=creds['password'],
                host=creds['host'],
                port=creds['port'],
                timeout=5
            )
            
            if service_type == "Hotspot":
                active = api.path('ip', 'hotspot', 'active')
                key = Key('user')
            elif service_type == "PPPoE":
                active = api.path('ppp', 'active')
                key = Key('name')
            else:
                return False, "Invalid Service Type"

            # Execute Query & Remove
            active_sessions = list(active.select().where(key == username))
            for s in active_sessions:
                active.remove(s['.id'])

            api.close()
            return True, "User kicked"
        except Exception as e:
            return False, str(e)

    @staticmethod
    def _sync_enable_user(creds, username, password, plan_name, service_type):
        try:
            api = connect(
                username=creds['username'],
                password=creds['password'],
                host=creds['host'],
                port=creds['port'],
                timeout=5
            )

            if service_type == "Hotspot":
                users = api.path('ip', 'hotspot', 'user')
                existing = list(users.select().where(Key('name') == username))
                
                if existing:
                    users.update(**{'.id': existing[0]['.id'], 'password': password, 'profile': plan_name, 'disabled': False})
                else:
                    users.add(name=username, password=password, profile=plan_name)
                    
                # Kick to apply changes
                active = api.path('ip', 'hotspot', 'active')
                active_user = list(active.select().where(Key('user') == username))
                for a in active_user:
                    active.remove(a['.id'])

            elif service_type == "PPPoE":
                params = api.path('ppp', 'secret')
                existing = list(params.select().where(Key('name') == username))
                
                if existing:
                    params.update(**{'.id': existing[0]['.id'], 'password': password, 'profile': plan_name, 'disabled': False, 'service': 'pppoe'})
                else:
                    params.add(name=username, password=password, profile=plan_name, service='pppoe')

                # Kick
                active = api.path('ppp', 'active')
                active_user = list(active.select().where(Key('name') == username))
                for a in active_user:
                    active.remove(a['.id'])

            api.close()
            return True, "Synced successfully"
        except Exception as e:
            return False, str(e)

    @staticmethod
    async def enable_user(router_name, username, password, plan_name, service_type="Hotspot"):
        creds, error = await AsyncMikroTikService.get_router_creds(router_name)
        if not creds: return False, error
        
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, AsyncMikroTikService._sync_enable_user, creds, username, password, plan_name, service_type)

    @staticmethod
    def _sync_disable_user(creds, username, service_type):
        try:
            api = connect(
                username=creds['username'],
                password=creds['password'],
                host=creds['host'],
                port=creds['port'],
                timeout=5
            )

            if service_type == "Hotspot":
                users = api.path('ip', 'hotspot', 'user')
                existing = list(users.select().where(Key('name') == username))
                if existing:
                    users.update(**{'.id': existing[0]['.id'], 'disabled': True})
                
                # Kick
                active = api.path('ip', 'hotspot', 'active')
                sessions = list(active.select().where(Key('user') == username))
                for s in sessions: active.remove(s['.id'])

            elif service_type == "PPPoE":
                params = api.path('ppp', 'secret')
                existing = list(params.select().where(Key('name') == username))
                if existing:
                    params.update(**{'.id': existing[0]['.id'], 'disabled': True})
                
                # Kick
                active = api.path('ppp', 'active')
                sessions = list(active.select().where(Key('name') == username))
                for s in sessions: active.remove(s['.id'])

            api.close()
            return True, "Disabled successfully"
        except Exception as e:
            return False, str(e)

    @staticmethod
    async def disable_user(router_name, username, service_type="Hotspot"):
        creds, error = await AsyncMikroTikService.get_router_creds(router_name)
        if not creds: return False, error
        
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, AsyncMikroTikService._sync_disable_user, creds, username, service_type)

    @staticmethod
    async def kick_user(router_name: str, username: str, service_type: str = "Hotspot"):
        """
        Asynchronously kick a user. 
        Non-blocking for the main event loop.
        """
        creds, error = await AsyncMikroTikService.get_router_creds(router_name)
        if not creds:
            return False, error
            
        # Run sync block in thread pool
        loop = asyncio.get_running_loop()
        success, msg = await loop.run_in_executor(
            None, 
            AsyncMikroTikService._sync_kick_user, 
            creds, 
            username, 
            service_type
        )
        return success, msg
