import jwt
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.responses import success
from app.core.security import decode_token
from app.database.connection import get_db
from app.models import User
from app.schemas.auth import Login, Register, UserView
from app.services import auth

router = APIRouter(prefix="/api/auth", tags=["Auth"])
bearer = HTTPBearer(auto_error=False)


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(bearer), db=Depends(get_db)):
    invalid = HTTPException(401, "Please sign in again.", headers={"WWW-Authenticate": "Bearer"})
    if credentials is None:
        raise invalid
    try:
        user_id = decode_token(credentials.credentials)
    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise invalid
    user = db.get(User, user_id)
    if user is None:
        raise invalid
    return user


@router.post("/register", status_code=201)
def register(data: Register, db=Depends(get_db)):
    return success(auth.register(db, data), "Account created.")


@router.post("/login")
def login(data: Login, db=Depends(get_db)):
    return success(auth.login(db, data), "Signed in.")


@router.post("/logout")
def logout(user=Depends(get_current_user)):
    return success(message="Signed out.")


@router.get("/me")
def me(user=Depends(get_current_user)):
    return success(UserView.model_validate(user))
