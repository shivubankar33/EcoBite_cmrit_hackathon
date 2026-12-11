"""Authentication and user profile management routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_token_payload, get_current_user
from app.models.user import User
from app.schemas.auth import (
    ConsumerRegisterRequest,
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    LoginRequest,
    MessageResponse,
    PasswordChangeRequest,
    ProducerRegisterRequest,
    ProfileUpdateRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserResponse,
)
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/register/consumer",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new Consumer account",
)
def register_consumer_route(
    payload: ConsumerRegisterRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Register a consumer user and issue a JWT access token."""
    return auth_service.register_consumer(db, payload)


@router.post(
    "/register/producer",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new Producer (food business) account",
)
def register_producer_route(
    payload: ProducerRegisterRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Register a producer user with pending verification and issue a JWT access token."""
    return auth_service.register_producer(db, payload)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Sign in with email and password",
)
def login_route(
    payload: LoginRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """Authenticate user credentials and return a JWT access token."""
    return auth_service.authenticate_user(db, payload)


@router.post(
    "/logout",
    response_model=MessageResponse,
    summary="Log out and revoke the active JWT access token",
)
def logout_route(
    token_payload: dict = Depends(get_current_token_payload),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Revoke the current Bearer token so it can no longer be used."""
    auth_service.revoke_token(db, token_payload)
    return MessageResponse(message="Signed out successfully.")


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get the authenticated user's profile",
)
def get_me_route(
    current_user: User = Depends(get_current_user),
) -> UserResponse:
    """Return the authenticated user's details and role-specific profile."""
    return UserResponse.model_validate(current_user)


@router.patch(
    "/me",
    response_model=UserResponse,
    summary="Update the authenticated user's profile",
)
def update_me_route(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserResponse:
    """Update profile fields permitted for the authenticated user's role."""
    updated = auth_service.update_user_profile(db, current_user, payload)
    return UserResponse.model_validate(updated)


@router.post(
    "/change-password",
    response_model=MessageResponse,
    summary="Change the authenticated user's password",
)
def change_password_route(
    payload: PasswordChangeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Validate the current password and store a newly hashed password."""
    auth_service.change_user_password(db, current_user, payload)
    return MessageResponse(message="Password updated successfully.")


@router.post(
    "/forgot-password",
    response_model=ForgotPasswordResponse,
    summary="Send a 6-digit password reset verification code to the user's email",
)
def forgot_password_route(
    payload: ForgotPasswordRequest,
    db: Session = Depends(get_db),
) -> ForgotPasswordResponse:
    """Issue a time-limited 6-digit verification code via Gmail SMTP."""
    return auth_service.request_password_reset(db, payload)


@router.post(
    "/reset-password",
    response_model=MessageResponse,
    summary="Verify the 6-digit email code and reset the user's password",
)
def reset_password_route(
    payload: ResetPasswordRequest,
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Verify the 6-digit code and store the newly hashed password."""
    auth_service.reset_password_with_code(db, payload)
    return MessageResponse(message="Password reset successfully. You can now sign in.")
