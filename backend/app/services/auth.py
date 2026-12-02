from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.security import hash_password, verify_password, issue_token
from app.models import User
from app.schemas.auth import UserView

dummy_hash = hash_password(str(uuid4()))


def register(db, data):
    user = User(name=data.name, email=str(data.email).lower(), password_hash=hash_password(data.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Email is already registered.")
    return UserView.model_validate(user)


def login(db, data):
    user = db.scalar(select(User).where(User.email == str(data.email).lower()))
    valid = verify_password(data.password, user.password_hash if user else dummy_hash)
    if not user or not valid:
        raise HTTPException(401, "Incorrect email or password.")
    return {"access_token": issue_token(user.id), "token_type": "bearer", "user": UserView.model_validate(user)}
