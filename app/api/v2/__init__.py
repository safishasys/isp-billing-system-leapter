from fastapi import APIRouter

api_router = APIRouter()

# Import sub-routers
from app.api.v2 import routers as routers_endpoint
from app.api.v2 import customers
from app.api.v2 import transactions

# Include them
api_router.include_router(routers_endpoint.router, prefix="/routers", tags=["Routers"])
api_router.include_router(customers.router, prefix="/customers", tags=["Customers"])
api_router.include_router(transactions.router, prefix="/payments", tags=["Transactions"])
