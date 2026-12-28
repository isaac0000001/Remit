import re
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class BeneficiaryCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=200)
    country: str = Field(min_length=2, max_length=2)
    currency: str = Field(min_length=3, max_length=3)
    payout_method: str = Field(min_length=2, max_length=30)
    provider: str = Field(min_length=2, max_length=50)
    provider_beneficiary_id: str = Field(min_length=3, max_length=150)
    account_last4: str = Field(min_length=4, max_length=4)

    @field_validator("full_name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 2 or any(ord(char) < 32 for char in value):
            raise ValueError("Invalid beneficiary name")
        return value

    @field_validator("country")
    @classmethod
    def clean_country(cls, value: str) -> str:
        value = value.upper().strip()
        if not re.fullmatch(r"[A-Z]{2}", value):
            raise ValueError("Country must be an ISO 3166-1 alpha-2 code")
        return value

    @field_validator("currency")
    @classmethod
    def clean_currency(cls, value: str) -> str:
        value = value.upper().strip()
        if not re.fullmatch(r"[A-Z]{3}", value):
            raise ValueError("Currency must be a three-letter code")
        return value

    @field_validator("account_last4")
    @classmethod
    def clean_last4(cls, value: str) -> str:
        if not re.fullmatch(r"[A-Za-z0-9]{4}", value):
            raise ValueError("Only the final four account characters are accepted")
        return value

    @field_validator("payout_method", "provider")
    @classmethod
    def clean_labels(cls, value: str) -> str:
        value = value.strip().lower()
        if not re.fullmatch(r"[a-z0-9_-]{2,50}", value):
            raise ValueError("Invalid provider or payout method")
        return value

    @field_validator("provider_beneficiary_id")
    @classmethod
    def clean_provider_reference(cls, value: str) -> str:
        value = value.strip()
        if any(ord(char) < 32 for char in value):
            raise ValueError("Invalid provider beneficiary reference")
        return value


class BeneficiaryResponse(BaseModel):
    id: UUID
    full_name: str
    country: str
    currency: str
    payout_method: str
    provider: str
    account_last4: str
    is_verified: bool
    is_active: bool

    model_config = ConfigDict(from_attributes=True)
