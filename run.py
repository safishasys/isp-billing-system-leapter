"""
NuxBill — Entry Point (Hybrid Async)
Run with: python run.py
"""

import uvicorn
from app.asgi import fastapi_app

if __name__ == "__main__":
    # Use uvicorn programmatically for dev convenience
    uvicorn.run(
        "app.asgi:fastapi_app", 
        host="0.0.0.0", 
        port=5000, 
        reload=True
    )
