from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from api.core.database import get_db
from api.schemas.transaction import TransactionCreate
from api.crud import transaction as txn_crud
from api.models.transaction import Transaction

from api.crud.account import log_audit

router = APIRouter()


@router.post("/deposit")
def deposit(data: TransactionCreate, db: Session = Depends(get_db)):
    return txn_crud.deposit(db, data.account_id, data.amount)


@router.post("/withdraw")
def withdraw(data: TransactionCreate, db: Session = Depends(get_db)):
    try:
        return txn_crud.withdraw(db, data.account_id, data.amount)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/balance/{account_id}")
def get_balance(account_id: int, db: Session = Depends(get_db)):
    balance = txn_crud.get_balance(db, account_id)
    return {"account_id": account_id, "balance": balance}
 

@router.post("/transactions/")
def create_transaction(account_id: int, txn_type: str, amount: float, reference_type: str, reference_id: int, remarks: str, transaction_type: str, db: Session = Depends(get_db)):
    if txn_type not in ["DEBIT", "CREDIT"]:
        raise HTTPException(status_code=400, detail="Invalid transaction type")

    txn = Transaction(
        account_id=account_id,
        txn_type=txn_type,
        amount=amount,
        reference_type=reference_type,
        reference_id=reference_id,
        remarks=remarks,
        transaction_type=transaction_type
    )
    db.add(txn)
    db.commit()
    db.refresh(txn)

    log_audit(
        db=db,
        user_id=123,
        action="CREATE",
        module="Transaction",
        record_id=txn.id,
        new_data={
            "account_id": account_id,
            "txn_type": txn_type,
            "amount": amount,
            "reference_type": reference_type,
            "reference_id": reference_id,
            "remarks": remarks,
            "transaction_type": transaction_type
        }
    )

    return {"status": "success", "transaction_id": txn.id}

@router.get("/transactions/{account_id}")
def get_transactions(account_id: int, db: Session = Depends(get_db)):
    txns = db.query(Transaction).filter(Transaction.account_id == account_id).order_by(Transaction.txn_date.desc()).all()
    if not txns:
        raise HTTPException(status_code=404, detail="No transactions found for this account")
    return txns 