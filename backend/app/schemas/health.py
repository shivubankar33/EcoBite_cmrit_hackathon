"""Pydantic response and request schemas."""

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Health check response schema."""

    status: str
    app: str
    version: str
    environment: str
    database: str
