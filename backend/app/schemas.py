import json
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field, HttpUrl, field_validator


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Credentials(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(ORM):
    id: int
    email: EmailStr


class ApiKeyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class ApiKeyOut(ORM):
    id: int
    name: str
    prefix: str
    revoked: bool
    created_at: datetime


class ApiKeyCreated(ApiKeyOut):
    key: str  # full key, only returned once


class EndpointCreate(BaseModel):
    url: HttpUrl
    description: str | None = Field(default=None, max_length=255)
    event_types: list[str] = []


class EndpointUpdate(BaseModel):
    url: HttpUrl | None = None
    description: str | None = Field(default=None, max_length=255)
    event_types: list[str] | None = None
    is_active: bool | None = None


class EndpointOut(ORM):
    id: int
    url: str
    description: str | None
    secret: str
    event_types: list[str]
    is_active: bool
    consecutive_failures: int
    disabled_reason: str | None
    created_at: datetime


class EventCreate(BaseModel):
    event_type: str = Field(min_length=1, max_length=100, pattern=r"^[\w.\-:]+$")
    payload: dict[str, Any]
    idempotency_key: str | None = Field(default=None, max_length=255)

    @field_validator("payload")
    @classmethod
    def payload_not_huge(cls, v: dict) -> dict:
        if len(json.dumps(v)) > 256_000:
            raise ValueError("payload exceeds 256 KB")
        return v


class EventAccepted(BaseModel):
    id: int
    deliveries: int
    duplicate: bool = False


class DeliverySummary(ORM):
    id: int
    endpoint_id: int
    status: str
    attempt_count: int


class EventOut(ORM):
    id: int
    event_type: str
    payload: dict[str, Any]
    idempotency_key: str | None
    created_at: datetime


class EventDetail(EventOut):
    deliveries: list[DeliverySummary]


class AttemptOut(ORM):
    id: int
    attempt_number: int
    success: bool
    status_code: int | None
    response_ms: int
    error: str | None
    response_body: str | None
    created_at: datetime


class DeliveryOut(ORM):
    id: int
    event_id: int
    endpoint_id: int
    status: str
    attempt_count: int
    next_retry_at: datetime | None
    last_status_code: int | None
    created_at: datetime
    event_type: str
    endpoint_url: str
    attempts: list[AttemptOut]
