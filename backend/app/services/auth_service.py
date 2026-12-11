"""Authentication, registration, token revocation, and profile management services."""

from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.config import settings
from app.core.security import create_access_token, hash_password, verify_password
from app.models.admin import AdminAuditLog
from app.models.auth import PasswordResetCode, RevokedToken
from app.models.user import ConsumerProfile, ProducerProfile, User
from app.schemas.auth import (
    AdminCreateRequest,
    ConsumerRegisterRequest,
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    LoginRequest,
    PasswordChangeRequest,
    ProducerRegisterRequest,
    ProfileUpdateRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserResponse,
)
from app.services.email_service import send_password_reset_email


def _load_user_by_email(db: Session, email: str) -> User | None:
    normalized = email.strip().lower()
    return db.scalar(
        select(User)
        .options(
            selectinload(User.producer_profile),
            selectinload(User.consumer_profile),
        )
        .where(func.lower(User.email) == normalized)
    )


def _load_user_by_id(db: Session, user_id: int) -> User | None:
    return db.scalar(
        select(User)
        .options(
            selectinload(User.producer_profile),
            selectinload(User.consumer_profile),
        )
        .where(User.id == user_id)
    )


def _ensure_email_available(db: Session, email: str) -> None:
    existing = db.scalar(select(User.id).where(func.lower(User.email) == email.strip().lower()))
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
        )


def _build_token_response(user: User) -> TokenResponse:
    token, _, expires_at = create_access_token(
        user_id=user.id,
        email=user.email,
        role=user.role,
    )
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        expires_at=expires_at,
        user=UserResponse.model_validate(user),
    )


def register_consumer(db: Session, payload: ConsumerRegisterRequest) -> TokenResponse:
    """Create a consumer user and linked ConsumerProfile, returning a JWT session."""
    _ensure_email_available(db, payload.email)

    user = User(
        name=payload.name,
        email=payload.email,
        password_hash=hash_password(payload.password),
        role="consumer",
        phone=payload.phone,
    )
    db.add(user)
    try:
        db.flush()
        consumer_profile = ConsumerProfile(user_id=user.id, saved_locations=[])
        db.add(consumer_profile)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
        ) from exc

    created = _load_user_by_id(db, user.id)
    assert created is not None
    return _build_token_response(created)


def register_producer(db: Session, payload: ProducerRegisterRequest) -> TokenResponse:
    """Create a producer user and pending ProducerProfile, returning a JWT session."""
    _ensure_email_available(db, payload.email)

    user = User(
        name=payload.name,
        email=payload.email,
        password_hash=hash_password(payload.password),
        role="producer",
        phone=payload.phone,
    )
    db.add(user)
    try:
        db.flush()
        producer_profile = ProducerProfile(
            user_id=user.id,
            business_name=payload.business_name,
            business_type=payload.business_type,
            address=payload.address,
            latitude=payload.latitude,
            longitude=payload.longitude,
            verification_status="pending",
        )
        db.add(producer_profile)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
        ) from exc

    created = _load_user_by_id(db, user.id)
    assert created is not None
    return _build_token_response(created)


def create_admin_user(
    db: Session,
    payload: AdminCreateRequest,
    *,
    audit_actor: User | None = None,
) -> User:
    """Provision an administrator account via an administrative process."""
    _ensure_email_available(db, payload.email)

    user = User(
        name=payload.name,
        email=payload.email,
        password_hash=hash_password(payload.password),
        role="admin",
        phone=payload.phone,
    )
    db.add(user)
    try:
        db.flush()
        if audit_actor is not None:
            db.add(
                AdminAuditLog(
                    actor_user_id=audit_actor.id,
                    action="admin_user_created",
                    entity_type="user",
                    entity_id=user.id,
                    details={"email": user.email, "role": user.role},
                )
            )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
        ) from exc

    db.refresh(user)
    return user


def authenticate_user(db: Session, payload: LoginRequest) -> TokenResponse:
    """Authenticate email/password credentials and return a signed JWT access token."""
    user = _load_user_by_email(db, payload.email)
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account is suspended. Contact EcoBite support.",
        )

    return _build_token_response(user)


def revoke_token(db: Session, token_payload: dict) -> None:
    """Persist the JWT jti in revoked_tokens so it cannot be reused after logout."""
    jti = token_payload["jti"]
    existing = db.scalar(select(RevokedToken.id).where(RevokedToken.jti == jti))
    if existing is not None:
        return

    expires_at = datetime.fromtimestamp(int(token_payload["exp"]), tz=timezone.utc)
    revoked = RevokedToken(
        jti=jti,
        user_id=int(token_payload["sub"]),
        expires_at=expires_at,
    )
    db.add(revoked)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()


def update_user_profile(db: Session, user: User, payload: ProfileUpdateRequest) -> User:
    """Update common user fields and role-specific profile attributes."""
    if payload.name is not None:
        user.name = payload.name
    if payload.phone is not None:
        user.phone = payload.phone

    producer_fields_set = any(
        value is not None
        for value in (
            payload.business_name,
            payload.business_type,
            payload.address,
            payload.latitude,
            payload.longitude,
        )
    )
    if producer_fields_set:
        if user.role != "producer" or user.producer_profile is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only producer accounts can update business profile details.",
            )
        if payload.business_name is not None:
            user.producer_profile.business_name = payload.business_name
        if payload.business_type is not None:
            user.producer_profile.business_type = payload.business_type
        if payload.address is not None:
            user.producer_profile.address = payload.address
        if payload.latitude is not None:
            user.producer_profile.latitude = payload.latitude
        if payload.longitude is not None:
            user.producer_profile.longitude = payload.longitude

    if payload.saved_locations is not None:
        if user.role != "consumer" or user.consumer_profile is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only consumer accounts can update saved locations.",
            )
        user.consumer_profile.saved_locations = [
            loc.model_dump() for loc in payload.saved_locations
        ]

    db.commit()
    refreshed = _load_user_by_id(db, user.id)
    assert refreshed is not None
    return refreshed


def change_user_password(db: Session, user: User, payload: PasswordChangeRequest) -> None:
    """Verify current password and update password_hash securely."""
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect.",
        )
    if payload.current_password == payload.new_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must be different from your current password.",
        )

    user.password_hash = hash_password(payload.new_password)
    db.commit()


def _hash_reset_code(code: str) -> str:
    return hashlib.sha256(code.strip().encode("utf-8")).hexdigest()


def request_password_reset(
    db: Session,
    payload: ForgotPasswordRequest,
) -> ForgotPasswordResponse:
    """Generate a 6-digit verification code and send it to the user's email."""
    user = db.scalar(select(User).where(User.email == payload.email))
    generic_message = (
        "If an active account exists for that email, a 6-digit verification code has been sent."
    )

    if user is None or not user.is_active:
        return ForgotPasswordResponse(
            message=generic_message,
            delivery_mode="smtp" if not settings.DEBUG else "dev_preview",
            dev_verification_code=None,
        )

    now = datetime.now(timezone.utc)
    # Invalidate any prior unused reset codes for this user
    db.execute(
        update(PasswordResetCode)
        .where(
            PasswordResetCode.user_id == user.id,
            PasswordResetCode.used_at.is_(None),
        )
        .values(used_at=now)
    )

    code = f"{secrets.randbelow(1_000_000):06d}"
    expires_at = now + timedelta(minutes=settings.PASSWORD_RESET_CODE_EXPIRE_MINUTES)
    db.add(
        PasswordResetCode(
            user_id=user.id,
            email=user.email,
            code_hash=_hash_reset_code(code),
            expires_at=expires_at,
        )
    )
    db.commit()

    try:
        delivery_mode = send_password_reset_email(
            recipient_email=user.email,
            recipient_name=user.name,
            verification_code=code,
            expires_minutes=settings.PASSWORD_RESET_CODE_EXPIRE_MINUTES,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to send verification email: {exc}",
        ) from exc

    return ForgotPasswordResponse(
        message=generic_message,
        delivery_mode=delivery_mode,
        dev_verification_code=(
            code
            if delivery_mode == "dev_preview" and not settings.is_production
            else None
        ),
    )


def reset_password_with_code(
    db: Session,
    payload: ResetPasswordRequest,
) -> None:
    """Verify the 6-digit email code and update the user's password."""
    now = datetime.now(timezone.utc)
    record = db.scalar(
        select(PasswordResetCode)
        .where(
            PasswordResetCode.email == payload.email,
            PasswordResetCode.used_at.is_(None),
        )
        .order_by(PasswordResetCode.created_at.desc(), PasswordResetCode.id.desc())
    )
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired verification code.",
        )

    expires_at = record.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at <= now:
        record.used_at = now
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Verification code has expired. Please request a new code.",
        )

    if record.attempts >= 5:
        record.used_at = now
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many failed verification attempts. Please request a new code.",
        )

    expected_hash = record.code_hash
    submitted_hash = _hash_reset_code(payload.code)
    if not hmac.compare_digest(expected_hash, submitted_hash):
        record.attempts += 1
        if record.attempts >= 5:
            record.used_at = now
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid verification code. Please check your email and try again.",
        )

    user = db.get(User, record.user_id)
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Account is unavailable for password reset.",
        )

    user.password_hash = hash_password(payload.new_password)
    record.used_at = now
    db.commit()
