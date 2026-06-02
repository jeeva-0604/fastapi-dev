from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from api.core.database import get_db
from api.models.account import Ledger
from api.services import report_service

router = APIRouter()


@router.get("/ledgers")
def get_ledgers(db: Session = Depends(get_db)):
    ledgers = db.query(Ledger).filter(Ledger.is_group == False).all()

    return [
        {
            "id": l.id,
            "name": l.name,
            "code": l.code,
            "group_type": l.group_type
        }
        for l in ledgers
    ]

# =========================
# DAY BOOK
# =========================
@router.get("/day-book")
def day_book(from_date: str, to_date: str, db: Session = Depends(get_db)):
    return report_service.get_day_book(db, from_date, to_date)


# =========================
# CASH BOOK
# =========================
@router.get("/cash-book")
def cash_book(from_date: str, to_date: str, db: Session = Depends(get_db)):
    return report_service.get_cash_book(db, from_date, to_date)


# =========================
# BANK BOOK
# =========================
@router.get("/bank-book")
def bank_book(from_date: str, to_date: str, db: Session = Depends(get_db)):
    return report_service.get_bank_book(db, from_date, to_date)


# =========================
# TRIAL BALANCE
# =========================
@router.get("/trial-balance")
def trial_balance(db: Session = Depends(get_db)):
    return report_service.get_trial_balance(db)


# =========================
# LEDGER STATEMENT
# =========================
@router.get("/ledger-statement")
def ledger_statement(ledger_id: int, from_date: date, to_date: date, db: Session = Depends(get_db)):
    return report_service.get_ledger_statement(db, ledger_id, from_date, to_date)