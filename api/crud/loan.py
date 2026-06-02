from api.services.approval_service import get_ledger_by_code
from api.models.account import JournalDetail, JournalEntry, Ledger, Loan, LoanDisbursement, LoanPayment, LoanPolicy
from datetime import date, datetime
from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import func
from api.models.member import Member, MemberEmployment, EmployeeThriftConfig
from api.models.account import Account, Branch, Loan, EMISchedule
from api.models.demand import DemandMaster, DemandDetail  
from dateutil.relativedelta import relativedelta
from datetime import date
from dateutil.relativedelta import relativedelta
from calendar import monthrange

def apply_loan(db, data):
    loan = Loan(
        member_id=data.member_id,
        loan_type_id=data.loan_type_id,
        principal_amount=data.principal_amount,
        interest_rate=data.interest_rate,
        tenure_months=data.tenure_months,
        start_date=data.start_date,
        status="PENDING"
    )

    db.add(loan)
    db.commit()
    db.refresh(loan)

    return loan

def approve_loan(db, loan_id, user_id):
    loan = db.get(Loan, loan_id)

    if loan.status != "PENDING":
        raise Exception("Already processed")

    # 1. CREATE LOAN LEDGER
    ledger = Ledger(
        name=f"Loan A/c - {loan.id}",
        code=f"L-{loan.id}",
        group_type="ASSET",
        level=4
    )
    db.add(ledger)
    db.flush()

    loan.ledger_id = ledger.id

    
    db.flush()

    loan.status = "APPROVED"

    db.commit()
    return loan


def disburse_loan(db, data):

    loan = db.get(Loan, data.loan_id)

    # ✅ VALIDATION
    if loan.status != "APPROVED":
        raise Exception("Loan not approved yet")

    gross = float(data.amount)

    share = gross * 0.04 if not data.has_share else 0
    old_adjust = float(data.old_loan_adjustment or 0)

    net = gross - share - old_adjust

    disb = LoanDisbursement(
        loan_id=loan.id,
        gross_amount=gross,
        share_deduction=share,
        old_loan_adjustment=old_adjust,
        net_amount=net,
        disbursement_date=data.date
    )

    db.add(disb)

    # ✅ 🔥 ADD HERE (VERY IMPORTANT)
    loan.status = "DISBURSED"
    loan.start_date = disb.disbursement_date
    db.flush()

    # ✅ ACCOUNTING ENTRY
    create_disbursement_entry(db, loan, gross, share, old_adjust, net)

    # 3. GENERATE EMI SCHEDULE
    generate_emi_schedule(db, loan)

    db.commit()
    return disb

def create_disbursement_entry(db, loan, gross, share, old_adjust, net):

    journal = JournalEntry(
        entry_date=date.today(),
        description="Loan Disbursement",
        created_by=1  # 🔥 move to param
    )
    db.add(journal)
    db.flush()

    loan_ledger = loan.ledger
    bank_ledger = get_ledger_by_code(db, "1102")
    share_ledger = get_ledger_by_code(db, "3100")

    entries = [
        JournalDetail(journal_id=journal.id, ledger_id=loan_ledger.id, debit=gross),
        JournalDetail(journal_id=journal.id, ledger_id=bank_ledger.id, credit=net),
    ]

    if share > 0:
        entries.append(JournalDetail(journal_id=journal.id, ledger_id=share_ledger.id, credit=share))

    old_loan_ledger = get_ledger_by_code(db, "LOAN_SETTLEMENT")

    if old_adjust > 0:
        entries.append(
            JournalDetail(
                journal_id=journal.id,
                ledger_id=old_loan_ledger.id,
                credit=old_adjust
            )
        )

    db.add_all(entries)

def round_to_10(value):
    return round(value / 10) * 10

def calculate_interest(balance, rate, days):
    return round((balance * rate / 100) * (days / 365), 2)

def generate_emi_schedule(db, loan):

    balance = float(loan.principal_amount)
    rate = 9.25
    months = loan.tenure_months

    principal_fixed = round_to_10(balance / months)

    last_date = loan.start_date

    for i in range(1, months + 1):

        opening_balance = balance
        due_date = last_date + relativedelta(months=1)

        # FIRST MONTH DAYS
        if i == 1:
            month_days = monthrange(last_date.year, last_date.month)[1]
            days = month_days - (last_date.day - 1)
        else:
            days = (due_date - last_date).days

        interest = calculate_interest(opening_balance, rate, days)

        # LAST INSTALLMENT FIX
        if i == months:
            principal = opening_balance
        else:
            principal = principal_fixed

        emi = round(principal + interest, 2)

        closing_balance = round(opening_balance - principal, 2)

        db.add(EMISchedule(
            loan_id=loan.id,
            installment_no=i,
            principal=principal,
            interest=interest,
            total_amount=emi,
            due_date=due_date,
            days=days,
            outstanding=closing_balance
        ))

        balance = closing_balance
        last_date = due_date

def loan_payment(db, data):

    loan = db.query(Loan).get(data.loan_id)

    principal = data.principal
    interest = data.interest
    penalty = data.penalty or 0

    payment = LoanPayment(
        loan_id=loan.id,
        amount=principal + interest + penalty,
        principal_amount=principal,
        interest_amount=interest,
        penalty_amount=penalty,
        payment_date=data.date
    )

    db.add(payment)

    # UPDATE OUTSTANDING
    loan.outstanding_principal -= principal
    loan.outstanding_interest -= interest

    # ACCOUNTING
    create_payment_entry(db, loan, principal, interest, penalty)

    db.commit()
    return payment


def create_payment_entry(db, loan, principal, interest, penalty):

    journal = JournalEntry(
        entry_date=date.today(),
        description="Loan Payment"
    )
    db.add(journal)
    db.flush()

    cash = get_ledger_by_code(db, "CASH")
    interest_income = get_ledger_by_code(db, "INT_INC")

    db.add_all([
        JournalDetail(journal_id=journal.id, ledger_id=cash.id, debit=principal+interest+penalty),
        JournalDetail(journal_id=journal.id, ledger_id=loan.ledger_id, credit=principal),
        JournalDetail(journal_id=journal.id, ledger_id=interest_income.id, credit=interest),
    ])

def loan_emi_schedule(db, loan_id):
    schedule = db.query(EMISchedule).filter(EMISchedule.loan_id == loan_id).all()
    result = []
    for emi in schedule:
        result.append({
            "installment_no": emi.installment_no,
            "principal": float(emi.principal),
            "interest": float(emi.interest),
            "total_amount": float(emi.total_amount),
            "due_date": emi.due_date,
            "status": emi.status
        })
    return result


def get_loan_policy(db, service_years, membership_months):

    return db.query(LoanPolicy).filter(
        LoanPolicy.min_service_years <= service_years,
        LoanPolicy.max_service_years >= service_years,
        LoanPolicy.min_membership_months <= membership_months
    ).order_by(LoanPolicy.max_amount.desc()).first()
    
from fastapi import HTTPException

def get_loan_policy_for_member(db: Session, member_id: int):
    member = db.query(Member).get(member_id)
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    service = member.employment.service_years 
    membership = member.membership_months

    policy = db.query(LoanPolicy).filter(
        LoanPolicy.min_service_years <= service,
        LoanPolicy.min_membership_months <= membership
    ).order_by(
        LoanPolicy.max_amount.desc() # Get the highest sanctioned amount available
    ).first()

    if not policy:
        # ✅ Changed from Exception to HTTPException
        raise HTTPException(
            status_code=400, 
            detail=f"Ineligible: Member has only {service} years service and {membership} months membership."
        )

    return {
        "eligible_sanction_amount": float(policy.max_amount),
        "eligible_max_tenure": policy.max_tenure,
        "interest_rate": 9.25
    }

def validate_loan(db, member, amount, tenure):
    # These now work dynamically!
    service = member.employment.service_years 
    membership = member.membership_months

    # Fetch policy based on these calculated values
    policy = db.query(LoanPolicy).filter(
        LoanPolicy.min_service_years <= service,
        LoanPolicy.max_service_years >= service,
        LoanPolicy.min_membership_months <= membership
    ).first()

    if not policy:
        raise Exception("Ineligible for loan based on service/membership duration")