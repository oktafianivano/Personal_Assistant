"""FastAPI dependencies (dependency injection)."""

from typing import Optional

from fastapi import Header, HTTPException

from app.auth import verify_token


def require_auth(authorization: Optional[str] = Header(None)) -> str:
    """Ambil username dari header `Authorization: Bearer <token>`."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid Authorization header")
    username = verify_token(authorization.split(" ", 1)[1])
    if not username:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return username
