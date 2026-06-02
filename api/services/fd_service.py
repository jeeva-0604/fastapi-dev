from dateutil.relativedelta import relativedelta
from fastapi import HTTPException
from api.models import fd
from api.crud.receipt import get_ledger_by_code
from api.models.account import Account, JournalDetail, JournalEntry
from api.models.fd import FixedDeposit
from decimal import Decimal
from fastapi import HTTPException
from datetime import date
from api.schemas.fd import FDCreate
from sqlalchemy.orm import Session
from decimal import Decimal

#from api.models.journal import JournalEntry, JournalDetail

def calculate_fd_maturity(
    principal,
    roi,
    months,
    yield_rate=7.34
):

    years = Decimal(months) / Decimal(12)

    interest = (
        Decimal(principal)
        * Decimal(yield_rate)
        * years
    ) / Decimal(100)

    maturity = Decimal(principal) + interest

    return (
        round(interest, 2),
        round(maturity, 2)
    )

def create_fd(db, data: FDCreate):
    maturity_date = data.start_date + relativedelta(months=data.tenure_months)

    interest_amount, maturity_amount = calculate_fd_maturity(
        data.deposit_amount,
        data.interest_rate,
        data.tenure_months
    )

    # Ledger Fetch
    fd_ledger = 24 #get_ledger_by_code(db, "2201")
    interest_ledger = 29 #get_ledger_by_code(db, "4101")

    if not fd_ledger:
        
        raise HTTPException(500, "FD Ledger missing")

    if not interest_ledger:
        raise HTTPException(500, "Interest Ledger missing")

    fd = FixedDeposit(
        account_id=data.account_id,
        deposit_amount=data.deposit_amount,
        interest_rate=data.interest_rate,
        tenure_months=data.tenure_months,
        start_date=data.start_date,
        maturity_date=maturity_date,
        maturity_amount=maturity_amount,
        interest_amount=interest_amount,
        fd_ledger_id=fd_ledger,
        interest_ledger_id=interest_ledger,
        status="PENDING"
    )

    db.add(fd)
    db.commit()
    db.refresh(fd)

    return fd

def approve_fd(db, fd_id, user_id):

    fd = db.query(FixedDeposit).filter_by(id=fd_id).first()

    if not fd:
        raise HTTPException(404, "FD not found")

    if fd.status != "PENDING":
        raise HTTPException(400, "Only pending FD can be approved")

    # Journal Entry
    journal = JournalEntry(
        entry_date=date.today(),
        reference_type="FD_APPROVAL",
        reference_id=fd.id,
        description="FD Opening",
        created_by=user_id
    )

    db.add(journal)
    db.flush()

    CASH_LEDGER = get_ledger_by_code(db, "1101")

    # Debit Cash/Bank
    db.add(JournalDetail(
        journal_id=journal.id,
        ledger_id=CASH_LEDGER.id,
        debit=fd.deposit_amount,
        credit=0
    ))

    # Credit FD Liability
    db.add(JournalDetail(
        journal_id=journal.id,
        ledger_id=fd.fd_ledger_id,
        debit=0,
        credit=fd.deposit_amount
    ))

    fd.status = "ACTIVE"
    fd.approved_by = user_id

    db.commit()
    db.refresh(fd)

    return fd

def close_fd(db, fd_id, user_id):

    fd = db.query(FixedDeposit).filter_by(id=fd_id).first()

    # Ledger Fetch
    fd_ledger = 24 #get_ledger_by_code(db, "2201")
    interest_ledger = 29 #get_ledger_by_code(db, "4101")

    if not fd:
        raise HTTPException(404, "FD not found")

    if not fd.fd_ledger_id:
        raise HTTPException(500, "FD Ledger missing")

    if not fd.interest_ledger_id:
        raise HTTPException(500, "Interest Ledger missing")

    if not fd.fd_ledger_id:
        raise HTTPException(500, "Member Account Ledger missing")
    
    principal = Decimal(fd.deposit_amount)

    interest, maturity = calculate_fd_maturity(
        principal,
        fd.interest_rate,
        fd.tenure_months
    )

    fd.interest_amount = interest
    fd.maturity_amount = maturity

    journal = JournalEntry(
        entry_date=date.today(),
        reference_type="FD_MATURITY",
        reference_id=fd.id,
        description=f"FD Closure {fd.id}",
        created_by=user_id
    )

    db.add(journal)
    db.flush()

    # Debit FD Liability
    db.add(JournalDetail(
        journal_id=journal.id,
        ledger_id=fd.fd_ledger_id,
        debit=fd.deposit_amount,
        credit=0
    ))

    # Debit Interest Expense
    db.add(JournalDetail(
        journal_id=journal.id,
        ledger_id=fd.interest_ledger_id,
        debit=fd.interest_amount,
        credit=0
    ))

    # Credit Customer Account
    db.add(JournalDetail(
        journal_id=journal.id,
        ledger_id=fd_ledger,
        debit=0,
        credit=fd.maturity_amount
    ))

    fd.status = "CLOSED"
    fd.maturity_posted = True
    fd.closed_by = user_id

    db.commit()
    db.refresh(fd)

    return fd

def get_preclose_rate(original_rate, days):

    if 31 <= days <= 90:
        penalty = Decimal("3")

    elif 91 <= days <= 180:
        penalty = Decimal("2")

    elif 181 <= days <= 365:
        penalty = Decimal("1")

    else:
        penalty = Decimal("0")

    applicable_rate = Decimal(original_rate) - penalty

    if applicable_rate < 0:
        applicable_rate = 0

    return applicable_rate

def preclose_fd(
    db: Session,
    fd_id: int,
    user_id: int,
    penalty_percent: Decimal = Decimal("1")
):

    # =========================
    # FETCH FD
    # =========================
    fd = db.query(FixedDeposit).filter_by(id=fd_id).first()

    if not fd:
        raise HTTPException(404, "FD not found")

    # =========================
    # VALID STATUS
    # =========================
    if fd.status != "ACTIVE":
        raise HTTPException(
            400,
            "Only active FD can be preclosed"
        )

    # =========================
    # DATE CALCULATION
    # =========================
    today = date.today()

    days_completed = (today - fd.start_date).days
    print  ("Days completed:", days_completed)

    if days_completed <= 0:
        raise HTTPException(
            400,
            "Invalid FD duration"
        )

    # =========================
    # INTEREST RECALCULATION
    # =========================

    # Reduce interest rate by penalty
    #applicable_rate = (
       # Decimal(fd.interest_rate)
       # - Decimal(penalty_percent)
    #)

    applicable_rate = get_preclose_rate(
    fd.interest_rate,
    days_completed
    )

    if applicable_rate < 0:
        applicable_rate = 0

    principal = Decimal(fd.deposit_amount)

    interest = (
        principal
        * applicable_rate
        * Decimal(days_completed)
    ) / Decimal(36500)

    interest = round(interest, 2)

    maturity_amount = principal + interest

    # Penalty calculation
    original_interest = Decimal(fd.interest_amount)

    penalty_amount = original_interest - interest

    if penalty_amount < 0:
        penalty_amount = 0

    # =========================
    # VALIDATE LEDGERS
    # =========================
    if not fd.fd_ledger_id:
        raise HTTPException(
            500,
            "FD ledger missing"
        )

    if not fd.interest_ledger_id:
        raise HTTPException(
            500,
            "Interest ledger missing"
        )

    #if not fd.account:
        #raise HTTPException(
          #  500,
            #"Member account missing"
        #)

    #if not fd.account.ledger_id:
       # raise HTTPException(
           # 500,
            #"Member account ledger missing"
       # )

    # =========================
    # CREATE JOURNAL
    # =========================
    journal = JournalEntry(
        entry_date=today,
        reference_type="FD_PRECLOSURE",
        reference_id=fd.id,
        description=f"FD Premature Closure #{fd.id}",
        created_by=user_id
    )

    db.add(journal)
    db.flush()

    # =========================
    # DEBIT FD LIABILITY
    # =========================
    db.add(JournalDetail(
        journal_id=journal.id,
        ledger_id=fd.fd_ledger_id,
        debit=principal,
        credit=0
    ))

    # =========================
    # DEBIT INTEREST EXPENSE
    # =========================

        # Ledger Fetch
    fd_ledger = 24 #get_ledger_by_code(db, "2201")
    interest_ledger = 29 #get_ledger_by_code(db, "4101")

    db.add(JournalDetail(
        journal_id=journal.id,
        ledger_id=interest_ledger,
        debit=interest,
        credit=0
    ))

    # =========================
    # CREDIT MEMBER ACCOUNT
    # =========================
    db.add(JournalDetail(
        journal_id=journal.id,
        ledger_id=fd_ledger,
        debit=0,
        credit=maturity_amount
    ))

    # =========================
    # UPDATE FD
    # =========================
    fd.status = "PREMATURE_CLOSED"
    fd.premature_closed = True
    fd.premature_closed_date = today
    fd.penalty_amount = penalty_amount
    fd.actual_interest_amount = interest
    fd.closed_by = user_id

    # =========================
    # COMMIT
    # =========================
    try:
        db.commit()
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

    db.refresh(fd)

    return {
        "message": "FD prematurely closed successfully",
        "fd_id": fd.id,
        "principal": principal,
        "interest_paid": interest,
        "penalty_amount": penalty_amount,
        "maturity_amount": maturity_amount,
        "days_completed": days_completed,
        "applicable_rate": applicable_rate,
        "journal_id": journal.id,
        "status": fd.status
    }

    from fastapi import HTTPException

def fetch_fd(db, fd_id: int):
    fd = db.query(FixedDeposit).filter(
        FixedDeposit.id == fd_id
    ).first()

    if not fd:
        raise HTTPException(
            status_code=404,
            detail="FD not found"
        )

    return fd

# def fetch_fd_by_account(db, account_id: int):
#     fd_list = db.query(FixedDeposit).filter(
#         FixedDeposit.account_id == account_id
#     ).all()

#     if not fd_list:
#         raise HTTPException(
#             status_code=404,
#             detail="No FD records found"
#         )

#     return fd_list