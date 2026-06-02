from sqlalchemy.orm import Session
from sqlalchemy import func
from api.models.transaction import Transaction


# ✅ Get Balance
def get_balance(db: Session, account_id: int):
    credit = db.query(func.coalesce(func.sum(Transaction.amount), 0))\
        .filter(Transaction.account_id == account_id, Transaction.transaction_type == "CREDIT")\
        .scalar()

    debit = db.query(func.coalesce(func.sum(Transaction.amount), 0))\
        .filter(Transaction.account_id == account_id, Transaction.transaction_type == "DEBIT")\
        .scalar()

    return float(credit - debit)


# ✅ Deposit
def deposit(db: Session, account_id: int, amount: float):
    txn = Transaction(
        account_id=account_id,
        amount=amount,
        transaction_type="CREDIT"
    )
    db.add(txn)
    db.commit()
    db.refresh(txn)
    return txn


# ✅ Withdraw
def withdraw(db: Session, account_id: int, amount: float):
    balance = get_balance(db, account_id)

    if balance < amount:
        raise Exception("Insufficient balance")

    txn = Transaction(
        account_id=account_id,
        amount=amount,
        transaction_type="DEBIT"
    )
    db.add(txn)
    db.commit()
    db.refresh(txn)
    return txn