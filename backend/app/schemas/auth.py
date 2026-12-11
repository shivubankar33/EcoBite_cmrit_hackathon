"""Pydantic request and response schemas for EcoBite authentication and profiles."""

from __future__ import annotations

import re
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.core.security import validate_password_strength

BusinessType = Literal["bakery", "cafe", "restaurant", "grocery", "supermarket", "other"]
VerificationStatus = Literal["pending", "verified", "rejected", "suspended"]
UserRole = Literal["consumer", "producer", "admin", "ngo"]

_PHONE_PATTERN = re.compile(r"^\+?[0-9\s\-()]{7,20}$")


def _clean_required_text(value: str, *, field_label: str, min_len: int = 2, max_len: int = 120) -> str:
    cleaned = value.strip()
    if len(cleaned) < min_len:
        raise ValueError(f"{field_label} must be at least {min_len} characters long.")
    if len(cleaned) > max_len:
        raise ValueError(f"{field_label} must not exceed {max_len} characters.")
    return cleaned


def _clean_phone(value: str) -> str:
    cleaned = value.strip()
    if not _PHONE_PATTERN.match(cleaned):
        raise ValueError("Please enter a valid phone number (7-20 digits, optional +, spaces, or dashes).")
    digits = [ch for ch in cleaned if ch.isdigit()]
    if len(digits) < 7:
        raise ValueError("Phone number must contain at least 7 digits.")
    return cleaned


class SavedLocationSchema(BaseModel):
    """Saved consumer pickup neighborhood or address."""

    model_config = ConfigDict(extra="forbid")

    label: str = Field(..., min_length=1, max_length=60)
    address: str = Field(..., min_length=2, max_length=250)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)

    @field_validator("label", "address")
    @classmethod
    def strip_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank.")
        return cleaned


class ConsumerRegisterRequest(BaseModel):
    """Public registration payload for Consumer accounts."""

    model_config = ConfigDict(extra="forbid")

    name: str
    email: EmailStr
    password: str
    phone: str

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        return _clean_required_text(value, field_label="Full name", min_len=2, max_len=120)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        return validate_password_strength(value)

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        return _clean_phone(value)


class ProducerRegisterRequest(BaseModel):
    """Public registration payload for Producer (food business) accounts."""

    model_config = ConfigDict(extra="forbid")

    name: str
    email: EmailStr
    password: str
    phone: str
    business_name: str
    business_type: BusinessType
    address: str
    latitude: Decimal = Field(default=Decimal("0.000000"), ge=Decimal("-90"), le=Decimal("90"))
    longitude: Decimal = Field(default=Decimal("0.000000"), ge=Decimal("-180"), le=Decimal("180"))

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        return _clean_required_text(value, field_label="Contact name", min_len=2, max_len=120)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        return validate_password_strength(value)

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        return _clean_phone(value)

    @field_validator("business_name")
    @classmethod
    def validate_business_name(cls, value: str) -> str:
        return _clean_required_text(value, field_label="Business name", min_len=2, max_len=180)

    @field_validator("address")
    @classmethod
    def validate_address(cls, value: str) -> str:
        return _clean_required_text(value, field_label="Business address", min_len=5, max_len=500)


class AdminCreateRequest(BaseModel):
    """Admin-only payload for provisioning a new administrator account."""

    model_config = ConfigDict(extra="forbid")

    name: str
    email: EmailStr
    password: str
    phone: str | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        return _clean_required_text(value, field_label="Full name", min_len=2, max_len=120)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        return validate_password_strength(value)

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        return _clean_phone(value)


class LoginRequest(BaseModel):
    """Email and password login request."""

    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()


class ProfileUpdateRequest(BaseModel):
    """Partial update payload for authenticated user profile management."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = None
    phone: str | None = None
    business_name: str | None = None
    business_type: BusinessType | None = None
    address: str | None = None
    latitude: Decimal | None = Field(default=None, ge=Decimal("-90"), le=Decimal("90"))
    longitude: Decimal | None = Field(default=None, ge=Decimal("-180"), le=Decimal("180"))
    saved_locations: list[SavedLocationSchema] | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _clean_required_text(value, field_label="Full name", min_len=2, max_len=120)

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str | None) -> str | None:
        if value is None:
            return None
        if not value.strip():
            raise ValueError("Phone number cannot be blank.")
        return _clean_phone(value)

    @field_validator("business_name")
    @classmethod
    def validate_business_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _clean_required_text(value, field_label="Business name", min_len=2, max_len=180)

    @field_validator("address")
    @classmethod
    def validate_address(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _clean_required_text(value, field_label="Business address", min_len=5, max_len=500)


class PasswordChangeRequest(BaseModel):
    """Request payload for updating the authenticated user's password."""

    model_config = ConfigDict(extra="forbid")

    current_password: str = Field(..., min_length=1, max_length=128)
    new_password: str

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, value: str) -> str:
        return validate_password_strength(value)


class ProducerVerificationUpdateRequest(BaseModel):
    """Admin request payload to update a producer's verification status."""

    model_config = ConfigDict(extra="forbid")

    verification_status: VerificationStatus


class ProducerProfileResponse(BaseModel):
    """Serialized producer business profile."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    business_name: str
    business_type: str
    address: str
    latitude: Decimal
    longitude: Decimal
    verification_status: str


class ConsumerProfileResponse(BaseModel):
    """Serialized consumer profile."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    saved_locations: list[dict]


class UserResponse(BaseModel):
    """Authenticated user account and nested role profile."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    role: UserRole
    phone: str | None
    is_active: bool
    created_at: datetime
    producer_profile: ProducerProfileResponse | None = None
    consumer_profile: ConsumerProfileResponse | None = None


class TokenResponse(BaseModel):
    """JWT access token response returned on login and registration."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int
    expires_at: datetime
    user: UserResponse


class MessageResponse(BaseModel):
    """Simple confirmation message response."""

    message: str


class ForgotPasswordRequest(BaseModel):
    """Request a 6-digit password reset verification code via email."""

    model_config = ConfigDict(extra="forbid")

    email: EmailStr

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()


class ForgotPasswordResponse(BaseModel):
    """Response after requesting a password reset verification code."""

    message: str
    delivery_mode: Literal["smtp", "dev_preview"]
    dev_verification_code: str | None = None


class ResetPasswordRequest(BaseModel):
    """Verify the 6-digit email code and set a new password."""

    model_config = ConfigDict(extra="forbid")

    email: EmailStr
    code: str = Field(..., min_length=6, max_length=6)
    new_password: str

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()

    @field_validator("code")
    @classmethod
    def validate_code(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned.isdigit() or len(cleaned) != 6:
            raise ValueError("Verification code must be a 6-digit number.")
        return cleaned

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, value: str) -> str:
        return validate_password_strength(value)
