import secrets
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlmodel import Session, select
from ..config import settings
from ..database import get_session
from ..models import User, RevokedToken, PasswordResetToken
from ..schemas import (
    UserCreate,
    UserOut,
    LoginOut,
    ForgotPasswordRequest,
    ResetPasswordRequest,
)
from ..auth import (
    hash_password,
    verify_password,
    hash_token,
    create_access_token,
    get_current_user,
    get_token_payload,
)

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/register", response_model=UserOut, status_code=201)
def register(user_data: UserCreate, session: Session = Depends(get_session)):
    existing = session.exec(select(User).where(User.email == user_data.email)).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    new_user = User(
        name=user_data.name,
        email=user_data.email,
        password_hash=hash_password(user_data.password),
        role=user_data.role,
    )
    session.add(new_user)
    session.commit()
    session.refresh(new_user)
    return new_user


@router.post("/login", response_model=LoginOut)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    session: Session = Depends(get_session),
):
    user = session.exec(select(User).where(User.email == form_data.username)).first()
    if not user or not verify_password(form_data.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token = create_access_token({"user_id": user.id, "role": user.role})
    return {
        "message": "Login successful",
        "token_type": "bearer",
        "access_token": token,
        "user": user,
    }


@router.get("/me", response_model=UserOut)
def get_my_profile(current_user: User = Depends(get_current_user)):
    return current_user


@router.post("/logout")
def logout(
    payload: dict = Depends(get_token_payload),
    session: Session = Depends(get_session),
):
    jti = payload["jti"]
    if not session.exec(select(RevokedToken).where(RevokedToken.jti == jti)).first():
        session.add(RevokedToken(jti=jti))
        session.commit()
    return {"message": "Logged out successfully"}


@router.post("/forgot-password")
def forgot_password(
    data: ForgotPasswordRequest,
    session: Session = Depends(get_session),
):
    user = session.exec(select(User).where(User.email == data.email)).first()
    if not user:
        raise HTTPException(status_code=404, detail="Email not found")

    raw_token = secrets.token_urlsafe(24)
    expires_at = datetime.now(timezone.utc) + timedelta(
        minutes=settings.RESET_TOKEN_EXPIRE_MINUTES
    )
    reset_entry = PasswordResetToken(
        user_id=user.id,
        token_hash=hash_token(raw_token),
        expires_at=expires_at,
        used=False,
    )
    session.add(reset_entry)
    session.commit()
    session.refresh(reset_entry)

    # print reset code in terminal for local testing
    print(f"Password reset code for {user.email}: {raw_token}")

    return {
        "message": f"Password reset instructions sent to {user.email}",
        "expires_in_minutes": settings.RESET_TOKEN_EXPIRE_MINUTES,
    }


@router.post("/reset-password")
def reset_password(
    data: ResetPasswordRequest,
    session: Session = Depends(get_session),
):
    reset_entry = None
    if data.reset_code:
        token_hashed = hash_token(data.reset_code)
        reset_entry = session.exec(
            select(PasswordResetToken).where(PasswordResetToken.token_hash == token_hashed)
        ).first()

    if not reset_entry and data.email:
        user = session.exec(select(User).where(User.email == data.email)).first()
        if user:
            reset_entry = session.exec(
                select(PasswordResetToken)
                .where(PasswordResetToken.user_id == user.id)
                .order_by(PasswordResetToken.id.desc())
            ).first()

    if not reset_entry:
        raise HTTPException(status_code=400, detail="Invalid reset token")

    if reset_entry.used:
        raise HTTPException(status_code=400, detail="Reset token has already been used")

    expires_at = reset_entry.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if datetime.now(timezone.utc) > expires_at:
        raise HTTPException(status_code=400, detail="Reset token has expired")

    user = session.get(User, reset_entry.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.password_hash = hash_password(data.new_password)
    reset_entry.used = True
    session.add(user)
    session.add(reset_entry)
    session.commit()

    return {"message": "Password reset successful"}
