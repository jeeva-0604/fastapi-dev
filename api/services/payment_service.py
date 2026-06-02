from sqlalchemy.orm import Session
from api.models.transaction import Payment, Transaction
from api.models.member import Member
from api.models.account import Ledger
from api.crud.journal import create_journal


def create_payment(db: Session, data, user_id: int):

    member = db.query(Member).filter(Member.id == data.member_id).first()

    if not member:
        raise Exception("Member not found")

    member_ledger_id = member.ledger_id

    # =====================
    # 1. PAYMENT ENTRY
    # =====================
    payment = Payment(
        payment_date=data.payment_date,
        member_id=data.member_id,
        amount=data.amount,
        payment_mode=data.payment_mode,
        reference_no=data.reference_no,
        narration=data.narration,
        created_by=user_id
    )
    db.add(payment)
    db.flush()

    # =====================
    # 2. LEDGERS
    # =====================
    cash_ledger = db.query(Ledger).filter(Ledger.code == "CASH").first()
    bank_ledger = db.query(Ledger).filter(Ledger.code == "BANK").first()

    cash_bank_ledger_id = cash_ledger.id if data.payment_mode == "CASH" else bank_ledger.id

    # =====================
    # 3. JOURNAL
    # =====================
    journal = create_journal(
        db=db,
        date=data.payment_date,
        description=f"Payment #{payment.id}",
        user_id=user_id,
        reference_type="PAYMENT",
        reference_id=payment.id,
        entries=[
            {"ledger_id": member_ledger_id, "debit": data.amount},
            {"ledger_id": cash_bank_ledger_id, "credit": data.amount},
        ]
    )

    payment.journal_id = journal.id

    # =====================
    # 4. TRANSACTION
    # =====================
    txn = Transaction(
        account_id=data.account_id,
        txn_type="DEBIT",
        amount=data.amount,
        reference_type="PAYMENT",
        reference_id=payment.id,
        remarks=data.narration
    )
    db.add(txn)

    db.commit()
    db.refresh(payment)

    return payment