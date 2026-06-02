from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from api.core.database import get_db
from api.schemas.account import AccountCreate, AccountResponse
from api.crud import account as account_crud
from api.models.account import Branch, DailyAccountBalance, DailyClosing, EMISchedule, InterestConfig, InterestPosting, JournalDetail, JournalEntry, Ledger, Loan, LoanPayment, LoanType, Role, User

router = APIRouter() 

@router.post("/users/")
def create_user(name: str, email: str, phone: str, password_hash: str, role_id: int, branch_id: int, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already exists")

    user = User(
        name=name,
        email=email,
        phone=phone,
        password_hash=password_hash,
        role_id=role_id,
        branch_id=branch_id
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    account_crud.log_audit(
        db=db,
        user_id=user.id,
        action="CREATE",
        module="User",
        record_id=user.id,
        new_data={
            "name": name,
            "email": email,
            "phone": phone,
            "role_id": role_id,
            "branch_id": branch_id
        }
    )

    return {"status": "success", "user_id": user.id}

@router.get("/users/{user_id}")
def get_user(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.post("/", response_model=AccountResponse)
def create_account(data: AccountCreate, db: Session = Depends(get_db)):
    return account_crud.create_account(db, data.member_id, data.account_type)


@router.get("/", response_model=list[AccountResponse])
def get_accounts(db: Session = Depends(get_db)):
    return account_crud.get_accounts(db)

@router.get("/branches/")
def get_branches(db: Session = Depends(get_db)):
    return db.query(Branch).all()

@router.get("/branches/{branch_id}")
def get_branch(branch_id: int, db: Session = Depends(get_db)):
    branch = db.query(Branch).filter(Branch.id == branch_id).first()
    if not branch:
        raise HTTPException(status_code=404, detail="Branch not found")
    return branch

@router.post("/branches/")
def create_branch(
    name: str, 
    address: str, 
    unit_number: str, 
    building_name: str, 
    db: Session = Depends(get_db)):
    branch = Branch(name=name, address=address, unit_number=unit_number, building_name=building_name)
    db.add(branch)
    db.commit()
    db.refresh(branch)

    # Audit log entry
    account_crud.log_audit(
        db=db,
        user_id=123,
        action="CREATE",
        module="Branch",
        record_id=branch.id,   # ✔ This is the integer value
        new_data={"name": branch.name, "address": branch.address, "unit_number": branch.unit_number, "building_name": branch.building_name}  # ✔ Include new fields
    )

    return {"status": "success", "branch_id": branch.id}

@router.put("/branches/{branch_id}")
def update_branch(
    branch_id: int, 
    name: str, 
    address: str, 
    unit_number: str, 
    building_name: str, 
    db: Session = Depends(get_db)):
    branch = db.query(Branch).filter(Branch.id == branch_id).first()
    if not branch:
        raise HTTPException(status_code=404, detail="Branch not found")

    old_data = {"name": branch.name, "address": branch.address, "unit_number": branch.unit_number, "building_name": branch.building_name}
    branch.name = name
    branch.address = address
    branch.unit_number = unit_number
    branch.building_name = building_name
    db.commit()
    db.refresh(branch)

    # Audit log entry
    account_crud.log_audit(
        db=db,
        user_id=123,
        action="UPDATE",
        module="Branch",
        record_id=branch.id,
        old_data=old_data,
        new_data={"name": name, "address": address, "unit_number": unit_number, "building_name": building_name}
    )

    return {"status": "success", "branch_id": branch.id}


@router.post("/balances/")
def create_balance(account_id: int, balance_date: str, closing_balance: float, db: Session = Depends(get_db)):
    existing = db.query(DailyAccountBalance).filter(
        DailyAccountBalance.account_id == account_id,
        DailyAccountBalance.balance_date == balance_date
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Balance already exists for this account/date")

    balance = DailyAccountBalance(
        account_id=account_id,
        balance_date=balance_date,
        closing_balance=closing_balance
    )
    db.add(balance)
    db.commit()
    db.refresh(balance)

    account_crud.log_audit(
        db=db,
        user_id=123,  # replace with actual logged-in user
        action="CREATE",
        module="DailyAccountBalance",
        record_id=balance.id,
        new_data={"account_id": account_id, "balance_date": balance_date, "closing_balance": closing_balance}
    )

    return {"status": "success", "balance_id": balance.id}

@router.get("/balances/{account_id}")
def get_balances(account_id: int, db: Session = Depends(get_db)):
    balances = db.query(DailyAccountBalance).filter(DailyAccountBalance.account_id == account_id).all()
    if not balances:
        raise HTTPException(status_code=404, detail="No balances found")
    return balances
 

@router.post("/daily-closing/")
def create_daily_closing(
    closing_date: str,
    total_deposit: float,
    total_withdrawal: float,
    total_loan_disbursed: float,
    total_loan_collected: float,
    cash_in_hand: float,
    bank_balance: float,
    db: Session = Depends(get_db)
):
    existing = db.query(DailyClosing).filter(DailyClosing.closing_date == closing_date).first()
    if existing:
        raise HTTPException(status_code=400, detail="Closing already exists for this date")

    closing = DailyClosing(
        closing_date=closing_date,
        total_deposit=total_deposit,
        total_withdrawal=total_withdrawal,
        total_loan_disbursed=total_loan_disbursed,
        total_loan_collected=total_loan_collected,
        cash_in_hand=cash_in_hand,
        bank_balance=bank_balance
    )
    db.add(closing)
    db.commit()
    db.refresh(closing)

    account_crud.log_audit(
        db=db,
        user_id=123,  # replace with actual logged-in user
        action="CREATE",
        module="DailyClosing",
        record_id=closing.id,
        new_data={
            "closing_date": closing_date,
            "total_deposit": total_deposit,
            "total_withdrawal": total_withdrawal,
            "total_loan_disbursed": total_loan_disbursed,
            "total_loan_collected": total_loan_collected,
            "cash_in_hand": cash_in_hand,
            "bank_balance": bank_balance
        }
    )

    return {"status": "success", "closing_id": closing.id}

@router.get("/daily-closing/{closing_date}")
def get_daily_closing(closing_date: str, db: Session = Depends(get_db)):
    closing = db.query(DailyClosing).filter(DailyClosing.closing_date == closing_date).first()
    if not closing:
        raise HTTPException(status_code=404, detail="No closing found for this date")
    return closing

 

@router.post("/emi-schedule/")
def create_emi_schedule(
    loan_id: int,
    installment_no: int,
    due_date: str,
    principal: float,
    interest: float,
    db: Session = Depends(get_db)
):
    total_amount = principal + interest
    emi = EMISchedule(
        loan_id=loan_id,
        installment_no=installment_no,
        due_date=due_date,
        principal=principal,
        interest=interest,
        total_amount=total_amount
    )
    db.add(emi)
    db.commit()
    db.refresh(emi)

    account_crud.log_audit(
        db=db,
        user_id=123,  # replace with actual logged-in user
        action="CREATE",
        module="EMISchedule",
        record_id=emi.id,
        new_data={
            "loan_id": loan_id,
            "installment_no": installment_no,
            "due_date": due_date,
            "principal": principal,
            "interest": interest,
            "total_amount": total_amount
        }
    )

    return {"status": "success", "emi_id": emi.id}

@router.put("/emi-schedule/{emi_id}/pay")
def pay_emi(emi_id: int, paid_amount: float, db: Session = Depends(get_db)):
    emi = db.query(EMISchedule).filter(EMISchedule.id == emi_id).first()
    if not emi:
        raise HTTPException(status_code=404, detail="EMI not found")

    old_data = {"paid_amount": emi.paid_amount, "status": emi.status}
    emi.paid_amount += paid_amount
    if emi.paid_amount >= emi.total_amount:
        emi.status = "PAID"
    db.commit()
    db.refresh(emi)

    account_crud.log_audit(
        db=db,
        user_id=123,
        action="UPDATE",
        module="EMISchedule",
        record_id=emi.id,
        old_data=old_data,
        new_data={"paid_amount": emi.paid_amount, "status": emi.status}
    )

    return {"status": "success", "emi_id": emi.id, "status": emi.status}
 

@router.post("/interest-config/")
def create_interest_config(
    product_type: str,
    min_amount: float,
    max_amount: float,
    interest_rate: float,
    penalty_rate: float,
    effective_from: str,
    db: Session = Depends(get_db)
):
    config = InterestConfig(
        product_type=product_type,
        min_amount=min_amount,
        max_amount=max_amount,
        interest_rate=interest_rate,
        penalty_rate=penalty_rate,
        effective_from=effective_from
    )
    db.add(config)
    db.commit()
    db.refresh(config)

    account_crud.log_audit(
        db=db,
        user_id=123,
        action="CREATE",
        module="InterestConfig",
        record_id=config.id,
        new_data={
            "product_type": product_type,
            "min_amount": min_amount,
            "max_amount": max_amount,
            "interest_rate": interest_rate,
            "penalty_rate": penalty_rate,
            "effective_from": effective_from
        }
    )

    return {"status": "success", "config_id": config.id}

@router.get("/interest-config/{product_type}")
def get_interest_config(product_type: str, db: Session = Depends(get_db)):
    config = db.query(InterestConfig).filter(
        InterestConfig.product_type == product_type,
        InterestConfig.status == "ACTIVE"
    ).order_by(InterestConfig.effective_from.desc()).first()

    if not config:
        raise HTTPException(status_code=404, detail="No active interest config found")

    return config


@router.post("/interest-postings/")
def create_interest_posting(account_id: int, interest_amount: float, posting_date: str, db: Session = Depends(get_db)):
    posting = InterestPosting(
        account_id=account_id,
        interest_amount=interest_amount,
        posting_date=posting_date
    )
    db.add(posting)
    db.commit()
    db.refresh(posting)

    account_crud.log_audit(
        db=db,
        user_id=123,  # replace with actual logged-in user
        action="CREATE",
        module="InterestPosting",
        record_id=posting.id,
        new_data={
            "account_id": account_id,
            "interest_amount": interest_amount,
            "posting_date": posting_date
        }
    )

    return {"status": "success", "posting_id": posting.id}

@router.get("/interest-postings/{account_id}")
def get_interest_postings(account_id: int, db: Session = Depends(get_db)):
    postings = db.query(InterestPosting).filter(InterestPosting.account_id == account_id).all()
    if not postings:
        raise HTTPException(status_code=404, detail="No interest postings found")
    return postings
 
@router.post("/journal-details/")
def add_journal_detail(journal_id: int, ledger_id: int, debit: float = 0, credit: float = 0, db: Session = Depends(get_db)):
    if debit < 0 or credit < 0:
        raise HTTPException(status_code=400, detail="Debit and Credit must be non-negative")

    detail = JournalDetail(
        journal_id=journal_id,
        ledger_id=ledger_id,
        debit=debit,
        credit=credit
    )
    db.add(detail)
    db.commit()
    db.refresh(detail)

    account_crud.log_audit(
        db=db,
        user_id=123,
        action="CREATE",
        module="JournalDetail",
        record_id=detail.id,
        new_data={
            "journal_id": journal_id,
            "ledger_id": ledger_id,
            "debit": debit,
            "credit": credit
        }
    )

    return {"status": "success", "detail_id": detail.id}

@router.get("/journal-details/{journal_id}")
def get_journal_details(journal_id: int, db: Session = Depends(get_db)):
    details = db.query(JournalDetail).filter(JournalDetail.journal_id == journal_id).all()
    if not details:
        raise HTTPException(status_code=404, detail="No journal details found")
    return details
 
 

@router.post("/journal-entries/")
def create_journal_entry(entry_date: str, reference_type: str, reference_id: int, description: str, created_by: int, db: Session = Depends(get_db)):
    entry = JournalEntry(
        entry_date=entry_date,
        reference_type=reference_type,
        reference_id=reference_id,
        description=description,
        created_by=created_by
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)

    account_crud.log_audit(
        db=db,
        user_id=created_by,
        action="CREATE",
        module="JournalEntry",
        record_id=entry.id,
        new_data={
            "entry_date": entry_date,
            "reference_type": reference_type,
            "reference_id": reference_id,
            "description": description
        }
    )

    return {"status": "success", "entry_id": entry.id}

@router.get("/journal-entries/{entry_id}")
def get_journal_entry(entry_id: int, db: Session = Depends(get_db)):
    entry = db.query(JournalEntry).filter(JournalEntry.id == entry_id).first()
    if not entry:
        raise HTTPException(status_code=404, detail="Journal entry not found")
    return entry
 

@router.post("/ledgers/")
def create_ledger(name: str, type: str, db: Session = Depends(get_db)):
    ledger = Ledger(name=name, type=type)
    db.add(ledger)
    db.commit()
    db.refresh(ledger)

    account_crud.log_audit(
        db=db,
        user_id=123,
        action="CREATE",
        module="Ledger",
        record_id=ledger.id,
        new_data={"name": name, "type": type}
    )

    return {"status": "success", "ledger_id": ledger.id}

@router.get("/ledgers/")
def get_ledgers(db: Session = Depends(get_db)):
    return db.query(Ledger).all()



@router.post("/loan-payments/")
def create_loan_payment(loan_id: int, payment_date: str, amount: float, payment_mode: str, reference_no: str, created_by: int, db: Session = Depends(get_db)):
    payment = LoanPayment(
        loan_id=loan_id,
        payment_date=payment_date,
        amount=amount,
        payment_mode=payment_mode,
        reference_no=reference_no,
        created_by=created_by
    )
    db.add(payment)
    db.commit()
    db.refresh(payment)

    account_crud.log_audit(
        db=db,
        user_id=created_by,
        action="CREATE",
        module="LoanPayment",
        record_id=payment.id,
        new_data={
            "loan_id": loan_id,
            "payment_date": payment_date,
            "amount": amount,
            "payment_mode": payment_mode,
            "reference_no": reference_no
        }
    )

    return {"status": "success", "payment_id": payment.id}

@router.get("/loan-payments/{loan_id}")
def get_loan_payments(loan_id: int, db: Session = Depends(get_db)):
    payments = db.query(LoanPayment).filter(LoanPayment.loan_id == loan_id).all()
    if not payments:
        raise HTTPException(status_code=404, detail="No payments found for this loan")
    return payments
 

@router.post("/loan-types/")
def create_loan_type(name: str, interest_rate: float, max_amount: float, tenure_months: int, db: Session = Depends(get_db)):
    loan_type = LoanType(
        name=name,
        interest_rate=interest_rate,
        max_amount=max_amount,
        tenure_months=tenure_months
    )
    db.add(loan_type)
    db.commit()
    db.refresh(loan_type)

    account_crud.log_audit(
        db=db,
        user_id=123,
        action="CREATE",
        module="LoanType",
        record_id=loan_type.id,
        new_data={
            "name": name,
            "interest_rate": interest_rate,
            "max_amount": max_amount,
            "tenure_months": tenure_months
        }
    )

    return {"status": "success", "loan_type_id": loan_type.id}

@router.get("/loan-types/")
def get_loan_types(db: Session = Depends(get_db)):
    return db.query(LoanType).all()

 

@router.post("/loans/")
def create_loan(member_id: int, loan_type_id: int, principal_amount: float, interest_rate: float, tenure_months: int, emi_amount: float, start_date: str, end_date: str, ledger_id: int, db: Session = Depends(get_db)):
    loan = Loan(
        member_id=member_id,
        loan_type_id=loan_type_id,
        principal_amount=principal_amount,
        interest_rate=interest_rate,
        tenure_months=tenure_months,
        emi_amount=emi_amount,
        start_date=start_date,
        end_date=end_date,
        ledger_id=ledger_id
    )
    db.add(loan)
    db.commit()
    db.refresh(loan)

    account_crud.log_audit(
        db=db,
        user_id=123,
        action="CREATE",
        module="Loan",
        record_id=loan.id,
        new_data={
            "member_id": member_id,
            "loan_type_id": loan_type_id,
            "principal_amount": principal_amount,
            "interest_rate": interest_rate,
            "tenure_months": tenure_months,
            "emi_amount": emi_amount,
            "start_date": start_date,
            "end_date": end_date,
            "ledger_id": ledger_id
        }
    )

    return {"status": "success", "loan_id": loan.id}

@router.get("/loans/{member_id}")
def get_loans(member_id: int, db: Session = Depends(get_db)):
    loans = db.query(Loan).filter(Loan.member_id == member_id).all()
    if not loans:
        raise HTTPException(status_code=404, detail="No loans found for this member")
    return loans
 
 

@router.post("/roles/")
def create_role(role_name: str, description: str, db: Session = Depends(get_db)):
    existing = db.query(Role).filter(Role.role_name == role_name).first()
    if existing:
        raise HTTPException(status_code=400, detail="Role already exists")

    role = Role(role_name=role_name, description=description)
    db.add(role)
    db.commit()
    db.refresh(role)

    account_crud.log_audit(
        db=db,
        user_id=123,
        action="CREATE",
        module="Role",
        record_id=role.id,
        new_data={"role_name": role_name, "description": description}
    )

    return {"status": "success", "role_id": role.id}

@router.get("/roles/")
def get_roles(db: Session = Depends(get_db)):
    return db.query(Role).all()
