from decimal import Decimal

from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import date, datetime

class AccountCreate(BaseModel):
    member_id: int
    account_type: str

class AccountResponse(BaseModel):
    id: int
    account_number: str
    status: str
    balance: float

    # 👇 Nested details
    member_name: str | None
    account_type: str | None
    ledger_name: str | None
    branch_name: str | None

    class Config:
        from_attributes = True

 

class AccountTypeBase(BaseModel):
    name: str
    interest_rate: Decimal
    min_balance: Decimal

class AccountTypeCreate(AccountTypeBase):
    pass

class AccountTypeResponse(AccountTypeBase):
    id: int
    created_at: datetime

    # Updated for Pydantic v2 as seen in your earlier logs
    model_config = ConfigDict(from_attributes=True)