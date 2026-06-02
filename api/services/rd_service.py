from datetime import datetime, timedelta
import math
from api.models.member import Member, MemberNominee
from api.schemas import rd
from api.crud.receipt import get_ledger_by_code
from api.models.account import Account, JournalDetail, JournalEntry, Ledger
from api.models.rd import RecurringDeposit, RecurringDepositInstallment
from api.schemas.rd import RDCreate
from sqlalchemy.orm import Session

from datetime import date
from dateutil.relativedelta import relativedelta
from fastapi import HTTPException
from decimal import Decimal
from decimal import Decimal
from math import pow

def create_rd(db, data: RDCreate):

    # ✅ Calculate maturity date
    maturity_date = data.start_date + relativedelta(months=data.tenure_months)

    # ✅ Fetch Ledger Configurations
   # rd_ledger = get_ledger_by_code(db, "0005")
    rd_ledger = db.query(Ledger).filter(Ledger.code == "0005").first()
  #  interest_ledger = get_ledger_by_code(db, "0138")
    interest_ledger = db.query(Ledger).filter(Ledger.code == "0138").first()
 
    # ✅ Validation
    if not rd_ledger:
        raise HTTPException(
            status_code=500,
            detail="RD Ledger not configured"
        )

    if not interest_ledger:
        raise HTTPException(
            status_code=500,
            detail="Interest Ledger not configured"
        )
    # ✅ Create RD
    rd = RecurringDeposit(
        account_id=data.account_id,
        monthly_amount=data.monthly_amount,
        interest_rate=data.interest_rate,
        tenure_months=data.tenure_months,
        start_date=data.start_date,
        maturity_date=maturity_date,
        status="PENDING",

        # ✅ Store Ledger IDs
        rd_ledger_id=rd_ledger.id,
        interest_ledger_id=interest_ledger.id
    )

    db.add(rd)

    try:
        db.commit()
    except:
        db.rollback()
        raise

    db.refresh(rd)

    return rd

def approve_rd(rd_id: int, db: Session, user_id: int):

    rd = db.query(RecurringDeposit).filter_by(id=rd_id).first()

    if not rd:
        raise HTTPException(status_code=404, detail="RD not found")

    if rd.status != "PENDING":
        raise HTTPException(status_code=400, detail="Only pending RD can be approved")

    # 🔹 Generate Installments (EMI creation here ✅)
    for i in range(1, rd.tenure_months + 1):
        inst = RecurringDepositInstallment(
            rd_id=rd.id,
            installment_no=i,
            due_date=rd.start_date + relativedelta(months=i),
            amount=rd.monthly_amount
        )
        db.add(inst)

    # 🔹 Ledger validation
    CASH_LEDGER = get_ledger_by_code(db, "1300")
    RD_LEDGER = get_ledger_by_code(db, "0005")

    if not CASH_LEDGER or not RD_LEDGER:
        raise HTTPException(status_code=500, detail="Ledger configuration missing")

    # 🔹 Journal Entry
    journal = JournalEntry(
        entry_date=date.today(),
        reference_type="RD_APPROVAL",
        reference_id=rd.id,
        description="RD First Installment",
        created_by=user_id
    )

    db.add(journal)
    db.flush()

    # 🔹 Accounting Entry
    db.add(JournalDetail(
        journal_id=journal.id,
        ledger_id=CASH_LEDGER.id,
        debit=rd.monthly_amount,
        credit=0
    ))

    db.add(JournalDetail(
        journal_id=journal.id,
        ledger_id=RD_LEDGER.id,
        debit=0,
        credit=rd.monthly_amount
    ))

    # 🔹 Update RD
    rd.status = "APPROVED"
    rd.journal_id = journal.id
    rd.approved_by = user_id

    try:
        db.commit()
    except:
        db.rollback()
        raise

    db.refresh(rd)
    
    return rd

def calculate_rd_preclosure(rd, closure_date):
    """
    RD Preclosure Calculation
    Rule:
    - Up to 6 recoveries -> No interest
    - 7 to 11 months -> 6.25% simple interest
    """

    total_deposit = Decimal(0)
    paid_installments = []

    # Collect paid installments
    for inst in rd.installments:
        if inst.status == "PAID" and inst.paid_date:
            total_deposit += Decimal(inst.amount)
            paid_installments.append(inst)

    recovery_count = len(paid_installments)

    # No interest for <= 6 recoveries
    if recovery_count <= 6:
        return {
            "principal": total_deposit,
            "interest": Decimal(0),
            "total_amount": total_deposit
        }

    # First installment date
    first_paid_date = min(inst.paid_date for inst in paid_installments)

    # Calculate completed months
    completed_months = (
        (closure_date.year - first_paid_date.year) * 12
        + (closure_date.month - first_paid_date.month)
    )

    # Interest rule
    interest_rate = Decimal("6.25")

    # Simple Interest
    interest = (
        total_deposit
        * interest_rate
        * Decimal(completed_months)
        / Decimal(12 * 100)
    )

    interest = interest.quantize(Decimal("0.01"))

    total_amount = total_deposit + interest

    return {
        "principal": total_deposit,
        "interest": interest,
        "total_amount": total_amount
    }

def preclose_rd(rd_id: int, db):

    rd = db.query(RecurringDeposit).filter_by(id=rd_id).first()

    if not rd:
        raise HTTPException(404, "RD not found")

    if rd.status != "APPROVED":
        raise HTTPException(400, "Only approved RD can be closed")

    closure_date = date.today()

    result = calculate_rd_preclosure(rd, closure_date)

    principal = result["principal"]
    interest = result["interest"]
    amount = result["total_amount"]

    # Create Journal Entry
    journal = JournalEntry(
        entry_date=closure_date,
        reference_type="RD_PRECLOSURE",
        reference_id=rd.id,
        description="RD Pre Closure",
        created_by=1
    )

    db.add(journal)
    db.flush()

    rd_ledger = get_ledger_by_code(db, "0005")
    cash_ledger = get_ledger_by_code(db, "1300")

    # Debit RD Ledger
    db.add(JournalDetail(
        journal_id=journal.id,
        ledger_id=rd_ledger.id,
        debit=amount,
        credit=0
    ))

    # Credit Cash/Bank
    db.add(JournalDetail(
        journal_id=journal.id,
        ledger_id=cash_ledger.id,
        debit=0,
        credit=amount
    ))

    # Update RD
    rd.status = "CLOSED"
    rd.preclosure_date = closure_date
    rd.preclosure_amount = amount
    rd.interest_amount = interest
    rd.closed_by = 1

    db.commit()

    return {
        "rd_id": rd.id,
        "principal_amount": principal,
        "interest_amount": interest,
        "closure_amount": amount,
        "interest_rate": "6.25%"
    }

def calculate_rd_maturity(rd):
    """
    RD maturity calculation with quarterly compounding
    """

    monthly_deposit = float(rd.monthly_amount)
    annual_rate = float(rd.interest_rate)
    months = int(rd.tenure_months)

    # Quarterly interest rate
    q_rate = annual_rate / 400  # 7.25% => 0.018125

    maturity = 0

    # Each installment earns interest for remaining months
    for month in range(months):
        remaining_months = months - month

        # Convert months into quarters
        quarters = remaining_months / 3

        amount = monthly_deposit * pow((1 + q_rate), quarters)

        maturity += amount

    maturity = round(maturity, 2)

    total_deposit = monthly_deposit * months
    interest = round(maturity - total_deposit, 2)

    return total_deposit, interest, maturity

def preview_rd_closure(db, rd_id):
    rd = (
        db.query(RecurringDeposit)
        .filter(RecurringDeposit.id == rd_id)
        .first()
    )

    if not rd:
        raise HTTPException(
            status_code=404,
            detail="RD not found"
        )

    # =========================
    # RD Calculation
    # =========================

    total_deposit, interest, maturity = \
        calculate_rd_maturity(rd)

    # =========================
    # Member + Account Details
    # =========================

    account = (
        db.query(Account)
        .filter(Account.id == rd.account_id)
        .first()
    )

    member = None

    if account:

        member = (
            db.query(Member)
            .filter(
                Member.id == account.member_id
            )
            .first()
        )

        age = calculate_age(member.dob)

        nominee = db.query(MemberNominee).filter(MemberNominee.member_id == member.id).first()
    # =========================
    # Response
    # =========================

    return {

        "rd_id": rd.id,

        "account_id": rd.account_id,

        "member_id":
            member.id if member else None,

        "member_no":
            member.member_no
            if member else "",

        "member_name":
            member.member_name
            if member else "",

        "account_number":
            account.account_number
            if account else "",

        "monthly_amount":
            rd.monthly_amount,

        "interest_rate":
            rd.interest_rate,

        "tenure_months":
            rd.tenure_months,

        "start_date":
            rd.start_date,

        "maturity_date":
            rd.maturity_date,

        "status":
            rd.status,

        "total_installments_paid":
            rd.total_installments_paid,

        "total_deposit":
            total_deposit,

        "interest_amount":
            interest,

        "maturity_amount":
            maturity,

        "nominee_name":
            nominee.nominee if nominee else None,
        "relation":
            nominee.relation_ship if nominee else None,
        "age": age

    }

from datetime import date

def calculate_age(dob):

    today = date.today()

    age = (
        today.year
        - dob.year
        - (
            (today.month, today.day)
            < (dob.month, dob.day)
        )
    )

    return age

from datetime import date
from fastapi import HTTPException

def close_rd_account(db, rd_id, user_id):
    rd = db.query(RecurringDeposit).get(rd_id)

    if not rd:
        raise HTTPException(404, "RD not found")

    if rd.status != "ACTIVE":
        raise HTTPException(400, "RD already closed")

    if rd.total_installments_paid < rd.tenure_months:
        raise HTTPException(400, "RD not matured")

    if rd.maturity_posted:
        raise HTTPException(400, "Already posted")

    total_deposit, interest, maturity = calculate_rd_maturity(rd)

    # ✅ Create Journal Entry
    journal = create_rd_maturity_journal(
        db, rd, total_deposit, interest, maturity, user_id=1
    )

    # ✅ Update RD
    rd.maturity_amount = maturity
    rd.status = "CLOSED"
    rd.maturity_posted = True
    rd.maturity_posted_at = date.today()
    rd.maturity_posted_by = 1

    db.commit()
    db.refresh(rd)

    return {
        "rd_id": rd.id,
        "maturity_amount": maturity,
        "interest_amount": interest,
        "total_deposit": total_deposit,
        "closed_date": date.today(),
        "status": rd.status
    }
def create_rd_maturity_journal(db, rd, principal, interest, maturity, user_id):

    from datetime import date

    journal = JournalEntry(
        entry_date=date.today(),
        reference_type="RD_MATURITY",
        reference_id=rd.id,
        created_by=user_id,
        description=f"RD Maturity Closure {rd.id}"
    )
    db.add(journal)
    db.flush()

    account = db.query(Account).filter(Account.id == rd.account_id).first()

    print ("Creating maturity journal for RD ID:", rd.rd_ledger_id)
    print ("Creating maturity journal for Interest ID:", rd.interest_ledger_id)
    # Debit RD Liability
    db.add(JournalDetail(
        journal_id=journal.id,
        ledger_id=rd.rd_ledger_id,
        member_id=account.member_id,
        debit=principal
    ))

    # Debit Interest Expense
    db.add(JournalDetail(
        journal_id=journal.id,
        ledger_id=rd.interest_ledger_id,
        member_id=account.member_id,
        debit=math.floor(interest)
    ))

    # print account
    print("Account details:")
    print("Account ID:", account.id)
    print("Member ID:", account.member_id)
    print("Ledger ID:", account.ledger_id)
    # Credit Member Account
    db.add(JournalDetail(
        journal_id=journal.id,
        ledger_id=rd.account.ledger_id,
        member_id=account.member_id,
        credit=math.floor(maturity)
    ))

    return journal
