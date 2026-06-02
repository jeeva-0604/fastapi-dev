from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from api.core.database import get_db
from api.core.deps import get_current_user
from api.models.member import Member
from api.schemas.account import AccountCreate, AccountResponse
from api.crud import account as account_crud
from api.crud import loan as loan_crud
from api.models.account import Branch, DailyAccountBalance, DailyClosing, EMISchedule, InterestConfig, InterestPosting, JournalDetail, JournalEntry, Ledger, Loan, LoanPayment, LoanType, Role, User
from api.schemas.loan import (
    LoanApproveRequest,
    LoanCreate,
    LoanDisburseRequest,
    LoanListResponse,
    LoanPaymentRequest,
    LoanTypeResponse
)

router = APIRouter() 

@router.get("/list/loan-types", response_model=list[LoanTypeResponse])
def list_loan_types(db: Session = Depends(get_db)):
    return db.query(LoanType).all()

@router.get("/list", response_model=list[LoanListResponse])
def list_loans(db: Session = Depends(get_db)):
    loans = (
        db.query(Loan)
        .join(Member)
        .join(LoanType)
        .all()
    )

    result = []
    for loan in loans:
        result.append({
            "id": loan.id,
            "member_name": loan.member.member_name,
            "loan_type": loan.loan_type.name,
            "principal_amount": float(loan.principal_amount),
            "emi_amount": float(loan.emi_amount or 0),
            "status": loan.status
        })

    return result

@router.post("/apply")
def apply_loan(
    data: LoanCreate,
    db: Session = Depends(get_db)
):
    return loan_crud.apply_loan(db, data)


@router.post("/approve/{loan_id}")
def approve_loan(
    loan_id: int,
    request: LoanApproveRequest,
    db: Session = Depends(get_db)
):
    return loan_crud.approve_loan(db, loan_id, request.user_id)


@router.post("/disburse")
def disburse_loan(data: LoanDisburseRequest, db: Session = Depends(get_db)):
    return loan_crud.disburse_loan(db, data)


@router.post("/payment")
def pay_loan(data: LoanPaymentRequest, db: Session = Depends(get_db)):
    return loan_crud.loan_payment(db, data)


# =========================
# GET EMI SCHEDULE
# =========================
@router.get("/emi/{loan_id}")
def get_emi_schedule(loan_id: int, db: Session = Depends(get_db)):
    return loan_crud.loan_emi_schedule(db, loan_id)


@router.get("/verify/policy/{member_id}")
def get_loan_policy(member_id: int, db: Session = Depends(get_db)):
    return loan_crud.get_loan_policy_for_member(db, member_id)