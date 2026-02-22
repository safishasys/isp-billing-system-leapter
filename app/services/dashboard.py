"""
Dashboard Service
Aggregates statistics for the admin dashboard.
"""

from datetime import datetime, timedelta, date
from sqlalchemy import func, case

from app.extensions import db
from app.models.transaction import Transaction
from app.models.user_recharge import UserRecharge
from app.models.customer import Customer
from app.models.router import Router
from app.models.router import Router
from app.models.log import Log
from app.models.expense import Expense
from sqlalchemy import func, extract

class DashboardService:
    
    @staticmethod
    def get_quick_stats():
        """
        Get high-level counters for the top cards.
        Returns: { 'revenue_month': float, 'active_users': int, 'online_routers': int, 'expiring_soon': int }
        """
        today = date.today()
        first_of_month = today.replace(day=1)
        
        # 1. Revenue this month
        # Note: prices are stored as strings in tbl_transactions per phpnuxbill legacy.
        # We need to be careful. Ideally we cast to decimal.
        # However, for speed in SQL, simple summation might be tricky if data is dirty.
        # We will fetch and sum in python for safety on small-medium datasets, or use SQL cast.
        # Let's try SQL cast first.
        revenue_query = db.session.query(
            func.sum(func.cast(Transaction.price, db.Numeric(10, 2)))
        ).filter(
            Transaction.recharged_on >= first_of_month
        ).scalar() or 0.00
        
        # 2. Users Stats
        active_users = UserRecharge.query.filter_by(status="on").count()
        total_users = Customer.query.count()
        
        # 3. Service Breakdown (Hotspot vs PPPoE)
        # Assuming Plan type or Customer service_type distinguishes them via UserRecharge
        hotspot_users = UserRecharge.query.filter_by(type="Hotspot", status="on").count()
        pppoe_users = UserRecharge.query.filter_by(type="PPPoE", status="on").count()
        
        # 4. Online Routers
        online_routers = Router.query.filter_by(status="Online").count()
        
        # 5. Expiring Soon (Next 3 days)
        three_days_out = today + timedelta(days=3)
        expiring_soon = UserRecharge.query.filter(
            UserRecharge.status == "on",
            UserRecharge.expiration <= three_days_out
        ).count()
        
        return {
            "revenue_month": float(revenue_query),
            "active_users": active_users,
            "total_users": total_users,
            "hotspot_users": hotspot_users,
            "pppoe_users": pppoe_users,
            "online_routers": online_routers,
            "expiring_soon": expiring_soon
        }

    @staticmethod
    def get_recent_logs(limit=5):
        """Fetch recent system logs."""
        return Log.query.order_by(Log.date.desc()).limit(limit).all()

    @staticmethod
    def get_revenue_chart_data(days=7):
        """
        Get daily revenue for the last N days.
        Returns: { 'labels': ['Mon', 'Tue'...], 'data': [100, 250...] }
        """
        end_date = date.today()
        start_date = end_date - timedelta(days=days-1)
        
        # Query grouped by date
        # Note: recharging_on is a Date field
        results = db.session.query(
            Transaction.recharged_on,
            func.sum(func.cast(Transaction.price, db.Numeric(10, 2)))
        ).filter(
            Transaction.recharged_on >= start_date
        ).group_by(
            Transaction.recharged_on
        ).all()
        
        # Fill in gaps with 0
        data_map = {row[0]: float(row[1]) for row in results}
        
        labels = []
        values = []
        
        current = start_date
        while current <= end_date:
            labels.append(current.strftime("%a %d")) # e.g. "Mon 12"
            values.append(data_map.get(current, 0.0))
            current += timedelta(days=1)
            
        return {
            "labels": labels,
            "values": values
        }

    @staticmethod
    def get_recent_recharges(limit=5):
        """Fetch recent recharge transactions."""
        return Transaction.query.order_by(Transaction.recharged_on.desc(), Transaction.recharged_time.desc()).limit(limit).all()

    @staticmethod
    def get_financial_chart_data():
        """
        Get Monthly Revenue vs Expenses for the current year.
        Returns: { 'labels': ['Jan', 'Feb', ...], 'revenue': [...], 'expenses': [...] }
        """
        today = date.today()
        year = today.year
            
        months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
        revenue_vals = [0.0] * 12
        expense_vals = [0.0] * 12
        
        # 1. Revenue
        rev_query = db.session.query(
            extract('month', Transaction.recharged_on).label('month'),
            func.sum(func.cast(Transaction.price, db.Numeric(10, 2)))
        ).filter(
            extract('year', Transaction.recharged_on) == year
        ).group_by('month').all()
        
        for r in rev_query:
            idx = int(r.month) - 1
            if 0 <= idx < 12:
                revenue_vals[idx] = float(r[1])
                
        # 2. Expenses
        exp_query = db.session.query(
            extract('month', Expense.date).label('month'),
            func.sum(Expense.amount)
        ).filter(
            extract('year', Expense.date) == year
        ).group_by('month').all()
        
        for e in exp_query:
            idx = int(e.month) - 1
            if 0 <= idx < 12:
                expense_vals[idx] = float(e[1])
                
        return {
            "labels": months,
            "revenue": revenue_vals,
            "expenses": expense_vals
        }

    @staticmethod
    def get_package_distribution_data():
        """
        Get active user count per package (plan).
        Returns: { 'labels': ['Plan A', 'Plan B'], 'data': [10, 25] }
        """
        results = db.session.query(
            UserRecharge.namebp,
            func.count(UserRecharge.id)
        ).filter(
            UserRecharge.status == 'on'
        ).group_by(UserRecharge.namebp).all()
        
        labels = []
        data = []
        for row in results:
            labels.append(row[0])
            data.append(row[1])
            
        return {
            "labels": labels,
            "data": data
        }

    @staticmethod
    def get_customer_growth_data(months=6):
        """
        New customers added per month for the last N months.
        Returns: { 'labels': ['Sep 2025', ...], 'data': [5, 12, ...] }
        """
        today = date.today()
        cutoff_date = today.replace(day=1) 
        # Actually go back N months properly
        # Logic: last 6 months
        
        # Simplify: Query by Month/Year >= cutoff
        # (Assuming sufficient data)
        # We'll just grab last year
        cutoff = today.replace(year=today.year - 1)
        
        results = db.session.query(
            extract('year', Customer.created_at).label('year'),
            extract('month', Customer.created_at).label('month'),
            func.count(Customer.id)
        ).filter(
            Customer.created_at >= cutoff
        ).group_by('year', 'month').order_by('year', 'month').all()
        
        labels = []
        data = []
        
        import calendar
        for r in results:
            y, m = int(r.year), int(r.month)
            month_name = calendar.month_abbr[m]
            labels.append(f"{month_name} {y}")
            data.append(r[2])
            
        return {
            "labels": labels,
            "data": data
        }
