from uuid import uuid4
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from secrets import token_urlsafe

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.core.security import hash_password, verify_password, issue_token
from app.models import LoginSession, User
from app.schemas.auth import UserView
from app.core.config import get_settings
from app.services.events import record

dummy_hash = hash_password(str(uuid4()))


def register(db, data):
    user = User(name=data.name, email=str(data.email).lower(), password_hash=hash_password(data.password))
    db.add(user)
    try:
        db.flush()
        record(db, user, "auth.register")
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
    session = LoginSession(id=str(uuid4()), user_id=user.id,
                           expires_at=datetime.now(timezone.utc) + timedelta(days=get_settings().refresh_token_expire_days))
    db.add(session)
    record(db, user, "auth.login")
    return rotate(db, user, session)


def digest(token):
    return sha256(token.encode()).hexdigest()


def rotate(db, user, session):
    token = token_urlsafe(48)
    session.refresh_digest = digest(token)
    db.commit()
    return {"access_token": issue_token(user.id, session.id), "refresh_token": token,
            "token_type": "bearer", "user": UserView.model_validate(user)}


def active_session(db, user_id, session_id):
    return db.scalar(select(LoginSession).where(
        LoginSession.id == session_id, LoginSession.user_id == user_id,
        LoginSession.revoked_at.is_(None), LoginSession.expires_at > datetime.now(timezone.utc)))


def refresh(db, token):
    session = db.scalar(select(LoginSession).where(
        LoginSession.refresh_digest == digest(token), LoginSession.revoked_at.is_(None),
        LoginSession.expires_at > datetime.now(timezone.utc)).with_for_update())
    if session is None:
        raise HTTPException(401, "Refresh session expired. Please sign in.")
    return rotate(db, db.get(User, session.user_id), session)


def logout(db, user, session_id):
    session = active_session(db, user.id, session_id)
    if session:
        session.revoked_at = datetime.now(timezone.utc)
        record(db, user, "auth.logout")
        db.commit()
