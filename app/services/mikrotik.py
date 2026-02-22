"""
MikroTik Service
Handles communication with RouterOS via API.
"""

import ssl
from librouteros import connect
from librouteros.query import Key

from app.models.router import Router
from app.utils.crypto import Crypto

class MikroTikService:
    
    @staticmethod
    def get_connection(router_name):
        """
        Connect to a router by name.
        Returns: (api_instance, error_message)
        """
        router = Router.query.filter_by(name=router_name).first()
        if not router:
            return None, f"Router {router_name} not found"
            
        try:
            # Decrypt password
            try:
                pwd = Crypto.decrypt(router.password)
            except Exception:
                # Fallback for legacy plaintext or if encryption fails (dev mode)
                pwd = router.password

            # Simple connection
            api = connect(
                username=router.username,
                password=pwd,
                host=router.ip_address,
                port=8728, # API port
                timeout=5
            )
            return api, None
            
        except Exception as e:
            return None, f"Connection Failed: {str(e)}"

    @staticmethod
    def enable_user(router_name, username, password, plan_name, service_type="Hotspot"):
        """
        Enable or Create a user on the router.
        """
        api, error = MikroTikService.get_connection(router_name)
        if not api:
            return False, error
            
        try:
            if service_type == "Hotspot":
                # Check if exists
                users = api.path('ip', 'hotspot', 'user')
                existing = list(users.select().where(Key('name') == username))
                
                if existing:
                    # Update
                    uid = existing[0]['.id']
                    users.update(
                        **{'.id': uid, 'password': password, 'profile': plan_name, 'disabled': False}
                    )
                else:
                    # Create
                    users.add(
                        name=username,
                        password=password,
                        profile=plan_name
                    )
                    
                # Kick active
                active = api.path('ip', 'hotspot', 'active')
                active_user = list(active.select().where(Key('user') == username))
                for a in active_user:
                    active.remove(a['.id'])
                    
            elif service_type == "PPPoE":
                params = api.path('ppp', 'secret')
                existing = list(params.select().where(Key('name') == username))
                
                if existing:
                    uid = existing[0]['.id']
                    params.update(
                        **{'.id': uid, 'password': password, 'profile': plan_name, 'disabled': False, 'service': 'pppoe'}
                    )
                else:
                    params.add(
                        name=username,
                        password=password,
                        profile=plan_name,
                        service='pppoe'
                    )
                
                # Kick active
                active = api.path('ppp', 'active')
                active_user = list(active.select().where(Key('name') == username))
                for a in active_user:
                    active.remove(a['.id'])
                    
            api.close()
            return True, "Synced successfully"
            
        except Exception as e:
            return False, str(e)

    @staticmethod
    def disable_user(router_name, username, service_type="Hotspot"):
        """
        Disable a user on the router and kick them.
        """
        api, error = MikroTikService.get_connection(router_name)
        if not api:
            return False, error
            
        try:
            if service_type == "Hotspot":
                users = api.path('ip', 'hotspot', 'user')
                existing = list(users.select().where(Key('name') == username))
                
                if existing:
                    users.update(**{'.id': existing[0]['.id'], 'disabled': True})
                    
                # Kick
                active = api.path('ip', 'hotspot', 'active')
                active_sessions = list(active.select().where(Key('user') == username))
                for s in active_sessions:
                    active.remove(s['.id'])

            elif service_type == "PPPoE":
                params = api.path('ppp', 'secret')
                existing = list(params.select().where(Key('name') == username))
                
                if existing:
                    params.update(**{'.id': existing[0]['.id'], 'disabled': True})
                    
                # Kick
                active = api.path('ppp', 'active')
                active_sessions = list(active.select().where(Key('name') == username))
                for s in active_sessions:
                    active.remove(s['.id'])
                    
            api.close()
            return True, "Disabled successfully"
            
        except Exception as e:
            return False, str(e)

    @staticmethod
    def kick_user(router_name, username, service_type="Hotspot"):
        """
        Immediately disconnect a user (CoA alternative via API).
        """
        api, error = MikroTikService.get_connection(router_name)
        if not api:
            return False, error
            
        try:
            if service_type == "Hotspot":
                active = api.path('ip', 'hotspot', 'active')
                active_sessions = list(active.select().where(Key('user') == username))
                for s in active_sessions:
                    active.remove(s['.id'])

            elif service_type == "PPPoE":
                active = api.path('ppp', 'active')
                active_sessions = list(active.select().where(Key('name') == username))
                for s in active_sessions:
                    active.remove(s['.id'])
                    
            api.close()
            return True, "User kicked"
            
        except Exception as e:
            return False, str(e)
