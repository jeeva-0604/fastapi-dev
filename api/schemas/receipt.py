from pydantic import BaseModel, ConfigDict, field_validator
from typing import Optional
from datetime import date
from decimal import Decimal

ALLOWED_PAYMENT_MODES = {"CASH", "BANK", "UPI", "ONLINE"}


class ReceiptCreate(BaseModel):
    receipt_date: date
    member_id: int
    account_id: Optional[int] = None
    amount: Decimal
    payment_mode: str
    reference_no: Optional[str] = None
    narration: Optional[str] = None

    @field_validator("payment_mode")
    @classmethod
    def validate_payment_mode(cls, v: str) -> str:
        if v.upper() not in ALLOWED_PAYMENT_MODES:
            raise ValueError(f"payment_mode must be one of {sorted(ALLOWED_PAYMENT_MODES)}")
        return v.upper()

    @field_validator("amount")
    @classmethod
    def validate_amount(cls, v: Decimal) -> Decimal:
        if v <= 0:
            raise ValueError("amount must be greater than 0")
        return v

    model_config = ConfigDict(from_attributes=True)


class ReceiptResponse(BaseModel):
    id: int
    receipt_no: Optional[str] = None
    receipt_date: date
    member_id: int
    member_name: Optional[str] = None
    account_id: Optional[int] = None
    account_number: Optional[str] = None
    amount: float
    payment_mode: str
    reference_no: Optional[str] = None
    narration: Optional[str] = None
    journal_id: Optional[int] = None
    status: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)
