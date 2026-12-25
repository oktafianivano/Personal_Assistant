"""CRUD pengguna aplikasi."""

from typing import Optional

from sqlalchemy.orm import Session

from app.auth import hash_password
from app.models import AppUser


def get_user_by_username(db: Session, username: str) -> Optional[AppUser]:
    return db.query(AppUser).filter(AppUser.username == username).first()


def create_user(db: Session, username: str, password: str) -> AppUser:
    user = AppUser(username=username, password_hash=hash_password(password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return user
