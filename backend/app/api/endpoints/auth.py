"""Endpoint autentikasi: register, login, profil."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.dependencies import require_auth
from app.auth import create_token, verify_password
from app.crud import user as crud_user
from app.database import get_db
from app.schemas import AuthPayload

router = APIRouter()


@router.post("/register")
def register(payload: AuthPayload, db: Session = Depends(get_db)):
    if crud_user.get_user_by_username(db, payload.username):
        raise HTTPException(status_code=400, detail="Username already exists")
    if len(payload.password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters")
    crud_user.create_user(db, payload.username, payload.password)
    return {"message": "User registered successfully"}


@router.post("/login")
def login(payload: AuthPayload, db: Session = Depends(get_db)):
    user = crud_user.get_user_by_username(db, payload.username)
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    return {"access_token": create_token(user.username), "token_type": "bearer", "username": user.username}


@router.get("/me")
def me(username: str = Depends(require_auth)):
    return {"username": username}
