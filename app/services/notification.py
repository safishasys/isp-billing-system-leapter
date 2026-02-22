import logging
# Placeholder for real SMS gateway (e.g., Africa's Talking)

logger = logging.getLogger("nuxbill.notifications")

class NotificationService:
    @staticmethod
    def send_sms(to, message):
        """
        Sends an SMS message.
        Placeholder implementation: logs to console/file.
        replace with actual SMS gateway integration.
        """
        if not to:
            return False
            
        logger.info(f"SMS to {to}: {message}")
        print(f"SMS to {to}: {message}")
        
        # Integration logic here
        # import africastalking
        # ...
        
        return True
