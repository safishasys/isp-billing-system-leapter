"""
RADIUS Service
Manages FreeRADIUS database entries (radcheck, radreply, etc.).
Used for centralized authentication across multiple MikroTik routers.
"""

from app.extensions import db
from app.models.radius import RadCheck, RadReply, RadUserGroup, RadGroupReply, RadGroupCheck
from app.models.plan import Plan

class RadiusService:
    
    @staticmethod
    def add_user(username, password, plan_name, service_type="Hotspot"):
        """
        Add or update a user in RADIUS.
        1. Set Password in radcheck.
        2. Assign Group (Plan) in radusergroup.
        """
        try:
            # 1. Update Password (RadCheck)
            # Clear-text password for PAP/Simultaneous-Use checking
            user_check = RadCheck.query.filter_by(username=username, attribute="Cleartext-Password").first()
            if not user_check:
                user_check = RadCheck(username=username, attribute="Cleartext-Password", op=":=", value=password)
                db.session.add(user_check)
            else:
                user_check.value = password

            # 2. Assign Group/Plan (RadUserGroup)
            # Remove existing group assignments first (usually one plan per user)
            RadUserGroup.query.filter_by(username=username).delete()
            
            ug = RadUserGroup(username=username, groupname=plan_name, priority=1)
            db.session.add(ug)
            
            # 3. Ensure Service Type check (Optional but good)
            # e.g. Framed-Protocol = PPP for PPPoE
            # limiting to service type can be done via groups or user checks
                
            db.session.commit()
            return True, "User synced to RADIUS"
            
        except Exception as e:
            db.session.rollback()
            return False, str(e)

    @staticmethod
    def remove_user(username):
        """Remove a user from RADIUS completely."""
        try:
            RadCheck.query.filter_by(username=username).delete()
            RadReply.query.filter_by(username=username).delete()
            RadUserGroup.query.filter_by(username=username).delete()
            db.session.commit()
            return True, "User removed from RADIUS"
        except Exception as e:
            db.session.rollback()
            return False, str(e)

    @staticmethod
    def sync_plan(plan_id):
        """
        Sync a Plan to a RADIUS Group (radgroupreply).
        Sets Rate-Limit, Session-Timeout, etc.
        """
        try:
            plan = Plan.query.get(plan_id)
            if not plan:
                return False, "Plan not found"
                
            groupname = plan.name_plan
            
            # Clear existing group attributes
            RadGroupReply.query.filter_by(groupname=groupname).delete()
            RadGroupCheck.query.filter_by(groupname=groupname).delete()
            
            # 1. Rate Limit (MikroTik-Rate-Limit)
            # Plan often has download/upload speed. Need to parse specific fields if they exist.
            # Assuming Plan model has 'bandwidth' or similar relation.
            # For now, we will assume plan.bandwidth contains ID to Bandwidth model
            if plan.id_bandwidth:
                from app.models.bandwidth import Bandwidth
                bw = Bandwidth.query.get(plan.id_bandwidth)
                if bw:
                    # Format: 5M/5M 
                    limit_str = f"{bw.rate_up}{bw.unit_up[0]}/{bw.rate_down}{bw.unit_down[0]}" 
                    # unit_up might be "Mbps" -> "M"
                    # We need to normalize units.
                    limit_str = limit_str.replace("Kbps", "k").replace("Mbps", "M")
                    
                    db.session.add(RadGroupReply(groupname=groupname, attribute="MikroTik-Rate-Limit", op="=", value=limit_str))

            # 2. Session Timeout (if specific validity)
            # time_limit, time_unit
            if plan.type == "Hotspot" and plan.time_limit > 0:
                seconds = 0
                if plan.time_unit == "Mins": seconds = plan.time_limit * 60
                elif plan.time_unit == "Hours": seconds = plan.time_limit * 3600
                elif plan.time_unit == "Days": seconds = plan.time_limit * 86400
                
                if seconds > 0:
                    db.session.add(RadGroupReply(groupname=groupname, attribute="Session-Timeout", op="=", value=str(seconds)))
                    # Also Max-All-Session ?
            
            # 3. Validity (Expiration)
            # RADIUS usually handles this via Expiration attribute or external cron.
            # We can set 'Expiration' check if plan has fixed expiry date, 
            # but usually Plans are templates. User instances have expiry.
            # So Expiry is a USER Check, not Group.
            
            # 4. Simultaneous Use
            if plan.shared_users:
                 db.session.add(RadGroupCheck(groupname=groupname, attribute="Simultaneous-Use", op=":=", value=str(plan.shared_users)))

            db.session.commit()
            return True, "Plan synced to RADIUS Group"
            
        except Exception as e:
            db.session.rollback()
            return False, str(e)

    @staticmethod
    def set_user_expiry(username, expiry_date):
        """
        Set Expiration attribute for a user (YYYY-MM-DD format usually, or 'May 10 2025 00:00:00').
        FreeRADIUS Expiration attribute format: "Jan 01 2020 00:00:00"
        """
        try:
            # Format: %b %d %Y %H:%M:%S
            fmt = expiry_date.strftime("%b %d %Y %H:%M:%S")
            
            check = RadCheck.query.filter_by(username=username, attribute="Expiration").first()
            if check:
                check.value = fmt
            else:
                check = RadCheck(username=username, attribute="Expiration", op=":=", value=fmt)
                db.session.add(check)
                
            db.session.commit()
            return True, "Expiry set"
        except Exception as e:
            return False, str(e)
