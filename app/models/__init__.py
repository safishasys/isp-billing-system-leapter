"""
NuxBill ORM Models
Maps exactly to the phpnuxbill database schema for backward compatibility.
"""

from app.models.customer import Customer
from app.models.customer_field import CustomerField
from app.models.customer_inbox import CustomerInbox
from app.models.plan import Plan
from app.models.bandwidth import Bandwidth
from app.models.transaction import Transaction
from app.models.user_recharge import UserRecharge
from app.models.router import Router
from app.models.pool import Pool
from app.models.port_pool import PortPool
from app.models.voucher import Voucher
from app.models.user import User
from app.models.payment_gateway import PaymentGateway
from app.models.app_config import AppConfig
from app.models.log import Log
from app.models.meta import Meta
from app.models.coupon import Coupon
from app.models.widget import Widget
from app.models.message_log import MessageLog
from app.models.rad_acct import RadAcct
from app.models.odp import Odp

from app.models.radius import RadCheck, RadReply, RadUserGroup, RadGroupReply, RadGroupCheck

__all__ = [
    "Customer",
    "CustomerField",
    "CustomerInbox",
    "Plan",
    "Bandwidth",
    "Transaction",
    "UserRecharge",
    "Router",
    "Pool",
    "PortPool",
    "Voucher",
    "User",
    "PaymentGateway",
    "AppConfig",
    "Log",
    "Meta",
    "Coupon",
    "Widget",
    "MessageLog",
    "RadAcct",
    "Odp",
    "RadCheck",
    "RadReply",
    "RadUserGroup",
    "RadGroupReply",
    "RadGroupCheck",
]
