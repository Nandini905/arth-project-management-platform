import jwt
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.responses import success
from app.core.security import decode_token
from app.database.connection import get_db
from app.models import User
from app.schemas.auth import Login, Register, Refresh, UserView
from app.services import auth

router = APIRouter(prefix="/api/auth", tags=["Auth"])
bearer = HTTPBearer(auto_error=False)


def authenticate_token(db, token):
    invalid = HTTPException(401, "Please sign in again.", headers={"WWW-Authenticate": "Bearer"})
    try:
        user_id, session_id = decode_token(token)
    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise invalid
    user = db.get(User, user_id)
    if user is None or auth.active_session(db, user_id, session_id) is None:
        raise invalid
    return user, session_id


def get_current_session(credentials: HTTPAuthorizationCredentials = Depends(bearer), db=Depends(get_db)):
    if credentials is None:
        raise HTTPException(401, "Please sign in again.", headers={"WWW-Authenticate": "Bearer"})
    return authenticate_token(db, credentials.credentials)


def get_current_user(session=Depends(get_current_session)):
    return session[0]


@router.post("/register", status_code=201)
def register(data: Register, db=Depends(get_db)):
    return success(auth.register(db, data), "Account created.")


@router.post("/login")
def login(data: Login, db=Depends(get_db)):
    return success(auth.login(db, data), "Signed in.")


@router.post("/logout")
def logout(session=Depends(get_current_session), db=Depends(get_db)):
    auth.logout(db, *session)
    return success(message="Signed out.")


@router.post("/refresh")
def refresh(data: Refresh, db=Depends(get_db)):
    return success(auth.refresh(db, data.refresh_token), "Session refreshed.")


@router.get("/me")
def me(user=Depends(get_current_user)):
    return success(UserView.model_validate(user))
