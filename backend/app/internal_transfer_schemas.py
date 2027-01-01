from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class InternalWalletTransferCreate(BaseModel):
    recipient_remit_id: str = Field(min_length=34, max_length=34, pattern=r"^RM[0-9A-Fa-f]{32}$")
    sender_wallet_id: UUID
    amount: Decimal = Field(gt=0, max_digits=20, decimal_places=8)


class InternalWalletTransferResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    sender_customer_id: UUID
    recipient_customer_id: UUID
    sender_wallet_id: UUID
    recipient_wallet_id: UUID
    amount: Decimal
    currency: str
    status: str
    created_at: datetime
    completed_at: datetime | None
