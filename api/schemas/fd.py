from pydantic import BaseModel
from datetime import date
from decimal import Decimal

class FDCreate(BaseModel):
    account_id: int
    deposit_amount: Decimal
    interest_rate: Decimal
    tenure_months: int
    start_date: date


class FDResponse(BaseModel):
    id: int
    account_id: int
    deposit_amount: Decimal
    interest_rate: Decimal
    tenure_months: int
    maturity_amount: Decimal
    status: str

class Config:
        orm_mode = True

class FDStatus:
    PENDING = "PENDING"
    ACTIVE = "ACTIVE"
    CLOSED = "CLOSED"
    PREMATURE_CLOSED = "PREMATURE_CLOSED"