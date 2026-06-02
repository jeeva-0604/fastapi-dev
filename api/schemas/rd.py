
from typing import Optional

from pydantic import BaseModel
from datetime import date
from decimal import Decimal

class RDCreate(BaseModel):
    account_id: int
    monthly_amount: Decimal
    interest_rate: Decimal
    tenure_months: int
    start_date: date


class RDResponse(BaseModel):
    id: int
    account_id: int
    monthly_amount: Decimal
    tenure_months: int
    maturity_date: date
    status: str

class Config:
        from_attributes = True
    
class RDPreCloseResponse(BaseModel):
    rd_id: int
    closure_amount: Decimal
    penalty: Decimal

from pydantic import BaseModel
from datetime import date
from decimal import Decimal


class RDCloseRequest(BaseModel):
    rd_id: int


class RDCloseResponse(BaseModel):
    rd_id: int
    maturity_amount: Decimal
    interest_amount: Decimal
    total_deposit: Decimal
    closed_date: date
    status: str


class RDPreviewResponse(BaseModel):

    rd_id: int

    account_id: Optional[int] = None

    member_id: Optional[int] = None

    member_no: Optional[str] = None

    member_name: Optional[str] = None

    account_number: Optional[str] = None

    monthly_amount: Decimal

    interest_rate: Decimal

    tenure_months: int

    start_date: date

    maturity_date: date

    status: str

    total_installments_paid: int

    total_deposit: Decimal

    interest_amount: Decimal

    maturity_amount: Decimal

    nominee_name: Optional[str] = None

    relation: Optional[str] = None

    age: Optional[int] = None

    