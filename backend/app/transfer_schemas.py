from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class TransferResponse(BaseModel):
    id: UUID
    source_currency: str
    destination_currency: str
    source_amount: Decimal = Field(gt=0)
    destination_amount: Decimal = Field(gt=0)
    fee_amount: Decimal = Field(ge=0)
    exchange_rate: Decimal = Field(gt=0)
    beneficiary_name: str
    beneficiary_country: str
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
