"""
FastAPI Authentication Dependencies.
Use as Depends() guards on protected endpoints.
"""

from fastapi import Depends, HTTPException, Request, status
from app.auth_bridge import AuthBridge


async def require_auth(request: Request) -> dict:
    """
    FastAPI dependency that enforces JWT authentication.
    Returns the decoded user payload or raises 401.
    """
    token = request.cookies.get("nuxbill_jwt")
    if not token:
        # Also check Authorization header (Bearer token)
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header[7:]

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated. Provide a valid JWT via cookie or Authorization header.",
        )

    user = AuthBridge.decode_token(token)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token.",
        )

    return user


async def require_admin(user: dict = Depends(require_auth)) -> dict:
    """
    FastAPI dependency that enforces admin role.
    Must be used after require_auth.
    """
    if user.get("role") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required.",
        )
    return user
