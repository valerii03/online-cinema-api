from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.security import (create_access_token, create_refresh_token,
                               decode_token, generate_activation_token,
                               hash_password, verify_password)
from app.db.session import get_db
from app.models import User
from app.schemas.auth import (ActivationRequest, LoginRequest, RefreshRequest,
                              RegisterRequest, TokenPair, UserResponse)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserResponse, status_code=201,
             summary="Register a user")
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    if db.scalar(select(User).where(User.email == payload.email)):
        raise HTTPException(status_code=409, detail="Email already registered")
    user = User(
        email=payload.email,
        hashed_password=hash_password(payload.password),
        activation_token=generate_activation_token(),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/activate", response_model=UserResponse,
             summary="Activate an account using its token")
def activate(payload: ActivationRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.activation_token == payload.token))
    if not user:
        raise HTTPException(status_code=400, detail="Invalid activation token")
    user.is_active = True
    user.activation_token = None
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=TokenPair, summary="Login and receive JWT tokens")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == payload.email))
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is not activated")
    access = create_access_token(str(user.id))
    refresh = create_refresh_token(str(user.id))
    user.refresh_token = refresh
    db.commit()
    return TokenPair(access_token=access, refresh_token=refresh)


@router.post("/refresh", response_model=TokenPair, summary="Refresh an access token")
def refresh(payload: RefreshRequest, db: Session = Depends(get_db)):
    try:
        user_id = int(decode_token(payload.refresh_token, "refresh"))
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid refresh token")
    user = db.get(User, user_id)
    if not user or user.refresh_token != payload.refresh_token:
        raise HTTPException(status_code=401, detail="Refresh token revoked")
    new_refresh = create_refresh_token(str(user.id))
    user.refresh_token = new_refresh
    db.commit()
    return TokenPair(
        access_token=create_access_token(str(user.id)),
        refresh_token=new_refresh,
    )


@router.post("/logout", status_code=204, summary="Revoke the current refresh token")
def logout(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    user.refresh_token = None
    db.commit()


@router.get("/me", response_model=UserResponse, summary="Get current user")
def me(user: User = Depends(get_current_user)):
    return user
