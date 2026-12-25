import os
import hmac
import hashlib
import base64
import time
from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.orm import Session
from typing import Optional
from pydantic import BaseModel
from dotenv import load_dotenv
from database import get_db
from models import AppUser

load_dotenv()

SECRET = os.getenv("APP_SECRET_KEY", "change-me").encode("utf-8")
TOKEN_TTL_SECONDS = 60 * 60 * 24 * 7  # 7 days

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def hash_password(password: str, salt: Optional[bytes] = None) -> str:
    salt = salt or os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000)
    return base64.b64encode(salt).decode() + "$" + base64.b64encode(digest).decode()


def verify_password(password: str, stored: str) -> bool:
    try:
        salt_b64, digest_b64 = stored.split("$")
        salt = base64.b64decode(salt_b64)
        expected = base64.b64decode(digest_b64)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100_000)
        return hmac.compare_digest(expected, actual)
    except Exception:
        return False


def create_token(username: str) -> str:
    expiry = int(time.time()) + TOKEN_TTL_SECONDS
    payload = f"{username}:{expiry}"
    sig = hmac.new(SECRET, payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return base64.urlsafe_b64encode(f"{payload}:{sig}".encode("utf-8")).decode()


def verify_token(token: str) -> Optional[str]:
    try:
        raw = base64.urlsafe_b64decode(token.encode("utf-8")).decode("utf-8")
        username, expiry, sig = raw.rsplit(":", 2)
        if int(expiry) < int(time.time()):
            return None
        expected = hmac.new(SECRET, f"{username}:{expiry}".encode("utf-8"), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, sig):
            return None
        return username
    except Exception:
        return None


def require_auth(authorization: Optional[str] = Header(None)) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid Authorization header")
    username = verify_token(authorization.split(" ", 1)[1])
    if not username:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return username


class AuthPayload(BaseModel):
    username: str
    password: str


@router.post("/register")
def register(payload: AuthPayload, db: Session = Depends(get_db)):
    if db.query(AppUser).filter(AppUser.username == payload.username).first():
        raise HTTPException(status_code=400, detail="Username already exists")
    if len(payload.password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters")
    user = AppUser(username=payload.username, password_hash=hash_password(payload.password))
    db.add(user)
    db.commit()
    return {"message": "User registered successfully"}


@router.post("/login")
def login(payload: AuthPayload, db: Session = Depends(get_db)):
    user = db.query(AppUser).filter(AppUser.username == payload.username).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    return {"access_token": create_token(user.username), "token_type": "bearer", "username": user.username}


@router.get("/me")
def me(username: str = Depends(require_auth)):
    return {"username": username}
