# crud/payment.py

from api.models.transaction import Payment
from api.crud.journal import create_journal

def create_payment(db, data, user_id):

    payment = Payment(
        payment_date=data.payment_date,
        account_id=data.account_id,
        amount=data.amount,
        payment_mode=data.payment_mode,
        reference_no=data.reference_no,
        narration=data.narration,
        created_by=user_id
    )
    db.add(payment)
    db.flush()

    cash_or_bank = 1 if data.payment_mode == "CASH" else 2

    journal = create_journal(
        db,
        date=data.payment_date,
        description=f"Payment #{payment.id}",
        user_id=user_id,
        entries=[
            {"ledger_id": data.expense_ledger_id, "debit": data.amount},
            {"ledger_id": cash_or_bank, "credit": data.amount}
        ]
    )

    payment.journal_id = journal.id

    db.commit()
    db.refresh(payment)

    return payment