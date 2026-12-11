"""Admin marketplace management request and response schemas."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from app.schemas.auth import UserRole, VerificationStatus

AdminReportDecision = Literal["review", "dismiss", "remove"]
AdminListingStatus = Literal["all", "active", "expired", "cancelled", "draft", "sold_out", "reported"]


class AdminUserItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    role: UserRole
    phone: str | None
    is_active: bool
    created_at: datetime


class AdminUsersResponse(BaseModel):
    users: list[AdminUserItem]
    total: int
    offset: int
    limit: int


class AdminUserStatusRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_active: bool


class AdminProducerItem(BaseModel):
    id: int
    user_id: int
    owner_name: str
    owner_email: EmailStr
    phone: str | None
    business_name: str
    business_type: str
    address: str
    verification_status: VerificationStatus
    listings_count: int


class AdminListingItem(BaseModel):
    id: int
    producer_id: int
    business_name: str
    food_name: str
    category: str
    available_quantity: Decimal
    quantity_unit: str
    status: str
    pickup_end: datetime
    expiry_datetime: datetime
    open_report_count: int


class AdminListingsResponse(BaseModel):
    listings: list[AdminListingItem]
    total: int
    offset: int
    limit: int


class CreateListingReportRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason: str = Field(min_length=10, max_length=1000)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 10:
            raise ValueError("Please provide at least 10 characters describing the issue.")
        return cleaned


class ListingReportResponse(BaseModel):
    id: int
    listing_id: int
    food_name: str
    producer_name: str
    reporter_name: str
    reporter_email: EmailStr
    reason: str
    status: str
    admin_note: str | None
    created_at: datetime
    resolved_at: datetime | None


class CreateListingReportResponse(BaseModel):
    id: int
    listing_id: int
    status: Literal["open"]
    created_at: datetime


class AdminReportsResponse(BaseModel):
    reports: list[ListingReportResponse]
    total: int
    offset: int
    limit: int


class ModerateListingReportRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: AdminReportDecision
    admin_note: str | None = Field(default=None, max_length=1000)

    @field_validator("admin_note")
    @classmethod
    def clean_note(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class AdminReservationItem(BaseModel):
    id: int
    consumer_name: str
    consumer_email: EmailStr
    producer_name: str
    food_name: str
    quantity: Decimal
    quantity_unit: str
    total_amount: Decimal
    reservation_status: str
    payment_status: str | None
    payment_method: str | None
    is_demo_payment: bool | None
    transaction_id: str | None
    pickup_status: str
    picked_up_at: datetime | None
    created_at: datetime


class AdminReservationsResponse(BaseModel):
    reservations: list[AdminReservationItem]
    total: int


class AdminNGOCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    organization_name: str = Field(min_length=2, max_length=200)
    contact: str = Field(min_length=2, max_length=120)
    address: str = Field(min_length=5, max_length=2000)

    @field_validator("organization_name", "contact", "address")
    @classmethod
    def clean_required_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("This field cannot be blank.")
        return cleaned


class AdminNGOUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    organization_name: str | None = Field(default=None, min_length=2, max_length=200)
    contact: str | None = Field(default=None, min_length=2, max_length=120)
    address: str | None = Field(default=None, min_length=5, max_length=2000)

    @field_validator("organization_name", "contact", "address")
    @classmethod
    def clean_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("This field cannot be blank.")
        return cleaned

    @model_validator(mode="after")
    def require_update(self) -> AdminNGOUpdateRequest:
        if not any(
            value is not None
            for value in (self.organization_name, self.contact, self.address)
        ):
            raise ValueError("At least one NGO profile field must be provided.")
        return self


class AdminNGOVerificationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    verification_status: VerificationStatus


class AdminNGOItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    organization_name: str
    contact: str
    address: str
    verification_status: VerificationStatus


class AdminAuditLogItem(BaseModel):
    id: int
    actor_user_id: int
    actor_email: EmailStr
    action: str
    entity_type: str
    entity_id: int | None
    details: dict[str, Any]
    created_at: datetime


class AdminAuditLogsResponse(BaseModel):
    logs: list[AdminAuditLogItem]
