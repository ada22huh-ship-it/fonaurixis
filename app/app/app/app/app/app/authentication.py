
"""
FONAURIXIS MEGALODON
FALCON MASTER EDITION

User registration, login and authentication.
"""

import re
import logging

from datetime import datetime, timezone

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from pydantic import BaseModel, EmailStr, Field

from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.security import (
    hash_password,
    verify_password,
    create_access_token,
    verify_access_token,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])

bearer_scheme = HTTPBearer(auto_error=False)


# ============================================================
# REQUEST AND RESPONSE MODELS
# ============================================================

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)
    full_name: str = Field(min_length=2, max_length=150)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserResponse(BaseModel):
    id: str
    email: str
    full_name: str | None
    is_active: bool
    email_verified: bool


# ============================================================
# USER REGISTRATION
# ============================================================

@router.post("/register", status_code=status.HTTP_201_CREATED)
def register_user(
    request: RegisterRequest,
    db: Session = Depends(get_db),
):
    email = str(request.email).strip().lower()

    existing_user = (
        db.query(User)
        .filter(User.email == email)
        .first()
    )

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists.",
        )

    try:
        user = User(
            email=email,
            full_name=request.full_name.strip(),
            password_hash=hash_password(request.password),
            authentication_provider="email",
            is_active=True,
            email_verified=False,
        )

        db.add(user)
        db.flush()

        db.commit()
        db.refresh(user)

        logger.info("New user registered: %s", user.id)

        return {
            "message": "Registration successful.",
            "user_id": user.id,
            "email": user.email,
            "email_verified": user.email_verified,
            "next_step": "Email verification must be configured.",
        }

    except Exception:
        db.rollback()
        logger.exception("User registration failed.")

        raise HTTPException(
            status_code=500,
            detail="Registration could not be completed.",
        )


# ============================================================
# USER LOGIN
# ============================================================

@router.post("/login")
def login_user(
    request: LoginRequest,
    db: Session = Depends(get_db),
):
    email = str(request.email).strip().lower()

    user = (
        db.query(User)
        .filter(User.email == email)
        .first()
    )

    if not user or not user.password_hash:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password.",
        )

    if not verify_password(
        request.password,
        user.password_hash,
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=403,
            detail="This account is disabled.",
        )

    token = create_access_token(user.id)

    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": 1800,
        "user": {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
        },
    }


# ============================================================
# AUTHENTICATED USER DEPENDENCY
# ============================================================

def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(
        bearer_scheme
    ),
    db: Session = Depends(get_db),
):
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = verify_access_token(credentials.credentials)

    if not user_id:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired access token.",
        )

    user = (
        db.query(User)
        .filter(User.id == user_id)
        .first()
    )

    if not user or not user.is_active:
        raise HTTPException(
            status_code=401,
            detail="User account is unavailable.",
        )

    return user


# ============================================================
# CURRENT USER PROFILE
# ============================================================

@router.get("/me", response_model=UserResponse)
def get_my_profile(
    current_user: User = Depends(get_current_user),
):
    return {
        "id": current_user.id,
        "email": current_user.email,
        "full_name": current_user.full_name,
        "is_active": current_user.is_active,
        "email_verified": current_user.email_verified,
    }


# ============================================================
# LOGOUT
# ============================================================

@router.post("/logout")
def logout_user(
    current_user: User = Depends(get_current_user),
):
    """
    JWT logout is currently client-side token removal.

    Server-side token revocation will be added with
    persistent session management.
    """

    return {
        "message": "Logout acknowledged.",
        "user_id": current_user.id,
        "instruction": "Delete the access token on your device.",
    }
