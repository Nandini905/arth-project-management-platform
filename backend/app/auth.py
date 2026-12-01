import os
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import delete, insert, select

from .db import database, sessions, users
from .schemas import Login, Register, Token, UserView

router = APIRouter(prefix="/api/auth", tags=["Authentication"])
hasher = PasswordHasher()
dummy_hash = hasher.hash(str(uuid4()))
secret = os.environ["SECRET_KEY"]
if len(secret.encode()) < 32:
    raise RuntimeError("SECRET_KEY must contain at least 32 bytes.")
bearer = HTTPBearer(auto_error=False)
issuer = "arth-workspace"


def identity(
    credentials: HTTPAuthorizationCredentials = Depends(bearer), db=Depends(database)
):
    invalid = HTTPException(
        401, "Please sign in again.", headers={"WWW-Authenticate": "Bearer"}
    )
    if not credentials:
        raise invalid
    try:
        claims = jwt.decode(
            credentials.credentials,
            secret,
            algorithms=["HS256"],
            issuer=issuer,
            options={"require": ["sub", "exp", "iat", "jti"]},
        )
        uid = int(claims["sub"])
    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise invalid
    user = (
        db.execute(
            select(users.c.id, users.c.name, users.c.email)
            .join(sessions)
            .where(users.c.id == uid, sessions.c.id == claims["jti"])
        )
        .mappings()
        .first()
    )
    if not user:
        raise invalid
    return dict(user), claims["jti"]


def current(auth=Depends(identity)):
    return auth[0]


@router.post("/register", status_code=201, response_model=UserView)
def register(data: Register, db=Depends(database)):
    user = (
        db.execute(
            insert(users)
            .values(
                name=data.name,
                email=str(data.email).lower(),
                password_hash=hasher.hash(data.password),
            )
            .returning(users.c.id, users.c.name, users.c.email)
        )
        .mappings()
        .one()
    )
    db.commit()
    return dict(user)


@router.post("/login", response_model=Token)
def login(data: Login, db=Depends(database)):
    user = (
        db.execute(select(users).where(users.c.email == str(data.email).lower()))
        .mappings()
        .first()
    )
    try:
        hasher.verify(user["password_hash"] if user else dummy_hash, data.password)
    except VerifyMismatchError:
        raise HTTPException(401, "Email or password is incorrect.")
    if not user:
        raise HTTPException(401, "Email or password is incorrect.")
    now = datetime.now(timezone.utc)
    expiry = now + timedelta(
        minutes=int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
    )
    sid = str(uuid4())
    db.execute(delete(sessions).where(sessions.c.expires_at <= now))
    db.execute(insert(sessions).values(id=sid, user_id=user["id"], expires_at=expiry))
    token = jwt.encode(
        dict(sub=str(user["id"]), exp=expiry, iat=now, jti=sid, iss=issuer),
        secret,
        algorithm="HS256",
    )
    db.commit()
    return {"access_token": token, "token_type": "bearer"}


@router.get("/me", response_model=UserView)
def me(user=Depends(current)):
    return user


@router.post("/logout", status_code=204)
def logout(auth=Depends(identity), db=Depends(database)):
    db.execute(delete(sessions).where(sessions.c.id == auth[1]))
    db.commit()
