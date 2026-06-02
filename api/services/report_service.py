from sqlalchemy.orm import Session
from api.models.account import JournalEntry, JournalDetail, Ledger 
from sqlalchemy import and_, func



def get_day_book(db: Session, from_date, to_date):

    # =========================
    # 1. OPENING BALANCE
    # =========================
    opening_balance = (
        db.query(
            func.coalesce(func.sum(JournalDetail.debit - JournalDetail.credit), 0)
        )
        .join(JournalEntry, JournalEntry.id == JournalDetail.journal_id)
        .filter(JournalEntry.entry_date < from_date)
        .scalar()
    )

    # =========================
    # 2. DAY BOOK DATA
    # =========================
    results = (
        db.query(
            JournalEntry.id,
            JournalEntry.entry_date,
            JournalEntry.description,
            Ledger.name.label("ledger_name"),
            JournalDetail.debit,
            JournalDetail.credit
        )
        .join(JournalDetail, JournalEntry.id == JournalDetail.journal_id)
        .join(Ledger, Ledger.id == JournalDetail.ledger_id)
        .filter(
            and_(
                JournalEntry.entry_date >= from_date,
                JournalEntry.entry_date <= to_date
            )
        )
        .order_by(JournalEntry.entry_date.asc())
        .all()
    )

    data = []
    for entry_id, date, description, ledger_name, debit, credit in results:
        data.append({
            "entry_id": entry_id,
            "date": date,
            "description": description,
            "ledger": ledger_name,
            "debit": float(debit or 0),
            "credit": float(credit or 0),
        })

    # =========================
    # 3. RETURN BOTH
    # =========================
    print("Opening Balance:", opening_balance)
    return {
        "opening_balance": float(opening_balance),
        "data": data
    }


def get_cash_book(db: Session, from_date, to_date):

    results = (
        db.query(
            JournalEntry.entry_date,
            JournalEntry.description,
            Ledger.name.label("ledger_name"),
            JournalDetail.debit,
            JournalDetail.credit
        )
        .join(JournalDetail, JournalEntry.id == JournalDetail.journal_id)
        .join(Ledger, Ledger.id == JournalDetail.ledger_id)
        .filter(
            Ledger.code == "1101",
            JournalEntry.entry_date.between(from_date, to_date)
        )
        .order_by(JournalEntry.entry_date.asc())
        .all()
    )

    data = []
    for entry_id, date, description, ledger_name, debit, credit in results:
        data.append({
            "entry_id": entry_id,
            "date": date,
            "description": description,
            "ledger": ledger_name,
            "debit": debit,
            "credit": credit,
        })

    return data


from sqlalchemy.orm import Session
from api.models.account import JournalEntry, JournalDetail, Ledger

def get_bank_book(db: Session, from_date, to_date):

    results = (
        db.query(
            JournalEntry.id,
            JournalEntry.entry_date,
            JournalEntry.description,
            Ledger.name.label("bank_name"),
            JournalDetail.debit,
            JournalDetail.credit
        )
        .join(JournalDetail, JournalEntry.id == JournalDetail.journal_id)
        .join(Ledger, Ledger.id == JournalDetail.ledger_id)
        .filter(
            Ledger.code.in_(["1102", "1103"]),
            JournalEntry.entry_date.between(from_date, to_date)
        )
        .order_by(JournalEntry.entry_date.asc())
        .all()
    )

    data = []
    for entry_id, date, description, bank_name, debit, credit in results:
        data.append({
            "entry_id": entry_id,
            "date": date,
            "description": description,
            "bank": bank_name,
            "debit": debit,
            "credit": credit,
        })

    return data

from sqlalchemy.orm import Session
from sqlalchemy import func
from api.models.account import JournalDetail, Ledger


def get_trial_balance(db: Session):
    results = (
        db.query(
            Ledger.id,
            Ledger.name,
            func.coalesce(func.sum(JournalDetail.debit), 0).label("total_debit"),
            func.coalesce(func.sum(JournalDetail.credit), 0).label("total_credit")
        )
        .join(JournalDetail, Ledger.id == JournalDetail.ledger_id)
        .group_by(Ledger.id, Ledger.name)
        .order_by(Ledger.name)
        .all()
    )

    data = []
    total_dr = 0
    total_cr = 0

    for row in results:
        balance = row.total_debit - row.total_credit

        debit = balance if balance > 0 else 0
        credit = abs(balance) if balance < 0 else 0

        total_dr += debit
        total_cr += credit

        data.append({
            "ledger_id": row.id,
            "ledger_name": row.name,
            "debit": float(debit),
            "credit": float(credit)
        })

    return {
        "data": data,
        "total_debit": float(total_dr),
        "total_credit": float(total_cr)
    }


from sqlalchemy.orm import Session
from sqlalchemy import and_
from api.models.account import JournalEntry, JournalDetail, Ledger


def get_ledger_statement(db: Session, ledger_id: int, from_date, to_date):

    results = (
        db.query(
            JournalEntry.entry_date,
            JournalEntry.description,
            JournalDetail.debit,
            JournalDetail.credit
        )
        .join(JournalDetail, JournalEntry.id == JournalDetail.journal_id)
        .filter(
            JournalDetail.ledger_id == ledger_id,
            JournalEntry.entry_date >= from_date,
            JournalEntry.entry_date <= to_date
        )
        .order_by(JournalEntry.entry_date.asc())
        .all()
    )

    balance = 0
    statement = []

    for r in results:
        debit = r.debit or 0
        credit = r.credit or 0

        # assume liability ledger (adjust if asset later)
        balance += credit - debit

        statement.append({
            "date": r.entry_date,
            "particulars": r.description,
            "debit": debit,
            "credit": credit,
            "balance": balance
        })

    return statement


def get_opening_balance(db: Session, ledger_id: int, from_date):

    result = (
        db.query(
            func.coalesce(func.sum(JournalDetail.debit), 0),
            func.coalesce(func.sum(JournalDetail.credit), 0),
        )
        .join(JournalEntry, JournalEntry.id == JournalDetail.journal_id)
        .filter(
            JournalDetail.ledger_id == ledger_id,
            JournalEntry.entry_date < from_date
        )
        .first()
    )

    debit, credit = result
    return debit - credit