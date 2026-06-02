from pydantic import BaseModel
from datetime import date
from typing import Optional

# =========================
# APPLY LOAN
# =========================
class LoanCreate(BaseModel):
    member_id: int
    loan_type_id: int
    principal_amount: float
    interest_rate: float
    tenure_months: int
    start_date: Optional[date] = None


# =========================
# DISBURSE LOAN
# =========================
class LoanDisburseRequest(BaseModel):
    loan_id: int
    amount: float
    date: date
    has_share: bool = False
    old_loan_adjustment: Optional[float] = 0


# =========================
# LOAN PAYMENT
# =========================
class LoanPaymentRequest(BaseModel):
    loan_id: int
    date: date
    principal: float
    interest: float
    penalty: Optional[float] = 0

class LoanApproveRequest(BaseModel):
    user_id: int
    remarks: str | None = None

class LoanListResponse(BaseModel):
    id: int
    member_name: str
    loan_type: str
    principal_amount: float
    emi_amount: float | None
    status: str

    class Config:
        from_attributes = True

class LoanTypeResponse(BaseModel):
    id: int
    name: str
    interest_rate: float
    tenure_months: int
    max_amount: float

    class Config:
        from_attributes = True