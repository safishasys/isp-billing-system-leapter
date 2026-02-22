"""
Scheduler Extension
Configures APScheduler for background tasks (The Reaper).
"""

from flask_apscheduler import APScheduler

scheduler = APScheduler()

def init_scheduler(app):
    """Initialize the scheduler and start it."""
    
    # Configure
    app.config["SCHEDULER_API_ENABLED"] = False  # Disable external API for security
    
    scheduler.init_app(app)
    scheduler.start()
    
    # Register jobs
    from app.services.billing import BillingService
    
    @scheduler.task("interval", id="check_expired", seconds=60)
    def check_expired_job():
        """Run expiration check every 60 seconds."""
        with app.app_context():
            print(f"[*] [Scheduler] Running expiration check... {datetime.now()}")
            results = BillingService.check_expired_users()
            if results:
                print(f"[*] [Scheduler] Processed {len(results)} expired users.")
    
    print("[*] Scheduler started. Expiration check every 60s.")

from datetime import datetime
