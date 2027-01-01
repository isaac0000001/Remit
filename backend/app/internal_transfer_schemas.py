from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field


class InternalWalletTransferCreate(BaseModel):
    recipient_remit_id: str = Field(min_length=34, max_length=34, pattern=r"^RM[0-9A-Fa-f]{32}$")
    sender_wallet_id: UUID
    amount: Decimal = Field(gt=0, max_digits=20, decimal_places=8)


class InternalWalletTransferResponse(BaseModel):
    id: UUID
    sender_remit_id: str
    recipient_remit_id: str
    amount: Decimal
    currency: str
    status: str
    created_at: datetime
    completed_at: datetime | None
