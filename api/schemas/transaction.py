from pydantic import BaseModel

class TransactionCreate(BaseModel):
    account_id: int
    amount: float

class TransactionResponse(BaseModel):
    id: int
    account_id: int
    amount: float
    transaction_type: str

    class Config:
        from_attributes = True


# schemas/transaction.py

from pydantic import BaseModel
from datetime import date
from typing import Optional

class ReceiptCreate(BaseModel):
    receipt_date: date
    member_id: Optional[int]
    account_id: Optional[int]
    amount: float
    payment_mode: str
    reference_no: Optional[str]
    narration: Optional[str]

class PaymentCreate(BaseModel):
    payment_date: date
    account_id: Optional[int]
    amount: float
    payment_mode: str
    reference_no: Optional[str]
    expense_ledger_id: int   # VERY IMPORTANT
    narration: Optional[str]