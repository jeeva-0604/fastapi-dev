from sqlalchemy.orm import Session
from sqlalchemy import text
from datetime import datetime

from api.models.account import Account, Ledger, JournalDetail, JournalEntry
from api.models.transaction import Receipt, Transaction
from api.models.member import Member
from api.crud.journal import create_journal


# ─────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────

def get_ledger_by_code(db: Session, code: str) -> Ledger:
    """Fetch a Ledger by its chart-of-accounts code. Raises ValueError if missing."""
    ledger = db.query(Ledger).filter(Ledger.code == code).first()
    if not ledger:
        raise ValueError(
            f"Ledger with code '{code}' not found. "
            "Ensure ledger seed data is loaded (run all_inserts.sql)."
        )
    return ledger


def _get_payment_ledger(db: Session, payment_mode: str) -> Ledger:
    """Return the Cash or Bank ledger depending on payment mode."""
    mode = payment_mode.upper()
    if mode == "CASH":
        return get_ledger_by_code(db, "1101")   # Cash in Hand
    elif mode in ("BANK", "UPI", "ONLINE"):
        return get_ledger_by_code(db, "1102")   # Bank Account - Main
    else:
        raise ValueError(
            f"Invalid payment_mode '{payment_mode}'. Allowed: CASH, BANK, UPI, ONLINE"
        )


def _generate_receipt_no(receipt_id: int) -> str:
    today = datetime.utcnow()
    return f"RCP-{today.strftime('%Y%m%d')}-{str(receipt_id).zfill(5)}"


# ─────────────────────────────────────────────
# CREATE
# ─────────────────────────────────────────────

def create_receipt(db: Session, data, user_id: int) -> dict:
    """
    Create receipt + journal entry (double-entry) + transaction record.

    Raises ValueError for domain validation errors (member missing, bad ledger, etc.)
    All DB work is rolled back on any exception.
    """
    try:
        # 1. Validate member & resolve their ledger
        member = db.query(Member).filter(Member.id == data.member_id).first()
        if not member:
            raise ValueError(f"Member ID {data.member_id} not found")
        if not member.ledger_id:
            raise ValueError(
                f"Member '{member.member_name}' has no ledger configured. "
                "Contact the administrator to assign a member ledger."
            )
        member_ledger_id = member.ledger_id

        # 2. Create Receipt row (flush to get auto-id)
        receipt = Receipt(
            receipt_date=data.receipt_date,
            member_id=data.member_id,
            account_id=data.account_id,
            amount=data.amount,
            payment_mode=data.payment_mode.upper(),
            reference_no=data.reference_no,
            narration=data.narration,
            created_by=user_id,
            status="POSTED",
        )
        db.add(receipt)
        db.flush()  # populate receipt.id before using it

        # 3. Assign receipt_no after flush (need id)
        receipt.receipt_no = _generate_receipt_no(receipt.id)

        # 4. Resolve Cash / Bank ledger
        payment_ledger = _get_payment_ledger(db, data.payment_mode)

        # 5. Double-entry journal
        #    DR Cash/Bank | CR Member Ledger
        journal = create_journal(
            db=db,
            date=data.receipt_date,
            description=f"Receipt {receipt.receipt_no} — {member.member_name}",
            user_id=user_id,
            reference_type="RECEIPT",
            reference_id=receipt.id,
            entries=[
                {"ledger_id": payment_ledger.id, "debit": float(data.amount), "credit": 0},
                {"ledger_id": member_ledger_id,   "debit": 0, "credit": float(data.amount)},
            ],
        )

        # 6. Link journal to receipt
        receipt.journal_id = journal.id

        # 7. Transaction record (account balance tracking)
        if data.account_id:
            db.add(Transaction(
                account_id=data.account_id,
                txn_type="CREDIT",
                amount=data.amount,
                reference_type="RECEIPT",
                reference_id=receipt.id,
                remarks=data.narration or f"Receipt {receipt.receipt_no}",
            ))

        db.commit()
        db.refresh(receipt)

        return {
            "message": "Receipt created successfully",
            "receipt_id": receipt.id,
            "receipt_no": receipt.receipt_no,
            "journal_id": receipt.journal_id,
            "amount": float(receipt.amount),
            "payment_mode": receipt.payment_mode,
        }

    except Exception:
        db.rollback()
        raise


# ─────────────────────────────────────────────
# UPDATE
# ─────────────────────────────────────────────

def update_receipt(db: Session, receipt_id: int, data, user_id: int) -> dict:
    """
    Update receipt amount/mode/date + re-build journal detail lines + update transaction.

    Member cannot be changed on an existing receipt.
    All DB work is rolled back on any exception.
    """
    try:
        # 1. Fetch receipt
        receipt = db.query(Receipt).filter(Receipt.id == receipt_id).first()
        if not receipt:
            raise ValueError(f"Receipt #{receipt_id} not found")

        if getattr(receipt, "status", None) == "LOCKED":
            raise ValueError("Cannot edit a locked receipt")

        # 2. Guard: member change not allowed
        if receipt.member_id != data.member_id:
            raise ValueError(
                "Changing the member on an existing receipt is not allowed. "
                "Cancel this receipt and create a new one."
            )

        # 3. Resolve member ledger
        member = db.query(Member).filter(Member.id == data.member_id).first()
        if not member or not member.ledger_id:
            raise ValueError("Member ledger is not configured")
        member_ledger_id = member.ledger_id

        # 4. Resolve Cash / Bank ledger
        payment_ledger = _get_payment_ledger(db, data.payment_mode)
        cash_bank_ledger_id = payment_ledger.id

        # 5. Update Receipt scalar fields
        receipt.receipt_date = data.receipt_date
        receipt.account_id   = data.account_id
        receipt.amount       = data.amount
        receipt.payment_mode = data.payment_mode.upper()
        receipt.reference_no = data.reference_no
        receipt.narration    = data.narration

        # 6. Rebuild journal detail lines
        #    BUG FIX: was using JournalEntry (the header) — must use JournalDetail (the lines)
        if not receipt.journal_id:
            raise ValueError("No journal entry is linked to this receipt")

        journal = db.query(JournalEntry).filter(JournalEntry.id == receipt.journal_id).first()
        if not journal:
            raise ValueError("Linked journal entry not found")

        # Delete old detail lines (NOT the journal header)
        db.query(JournalDetail).filter(
            JournalDetail.journal_id == journal.id
        ).delete(synchronize_session=False)

        # Update journal header
        journal.entry_date   = data.receipt_date
        journal.description  = f"Updated Receipt #{receipt.id}"

        # Insert fresh detail lines
        db.add_all([
            JournalDetail(
                journal_id=journal.id,
                ledger_id=cash_bank_ledger_id,
                debit=float(data.amount),
                credit=0,
            ),
            JournalDetail(
                journal_id=journal.id,
                ledger_id=member_ledger_id,
                debit=0,
                credit=float(data.amount),
            ),
        ])

        # 7. Update / create transaction record
        txn = db.query(Transaction).filter(
            Transaction.reference_type == "RECEIPT",
            Transaction.reference_id  == receipt.id,
        ).first()

        if txn:
            txn.account_id = data.account_id
            txn.amount     = data.amount
            txn.remarks    = data.narration
        elif data.account_id:
            db.add(Transaction(
                account_id=data.account_id,
                txn_type="CREDIT",
                amount=data.amount,
                reference_type="RECEIPT",
                reference_id=receipt.id,
                remarks=data.narration,
            ))

        db.commit()
        db.refresh(receipt)

        return {
            "message": "Receipt updated successfully",
            "receipt_id": receipt.id,
            "receipt_no": receipt.receipt_no,
            "amount": float(receipt.amount),
            "payment_mode": receipt.payment_mode,
            "journal_id": receipt.journal_id,
        }

    except Exception:
        db.rollback()
        raise


# ─────────────────────────────────────────────
# READ — single
# ─────────────────────────────────────────────

def get_receipt(db: Session, receipt_id: int):
    r = (
        db.query(
            Receipt.id,
            Receipt.receipt_no,
            Receipt.receipt_date,
            Receipt.member_id,
            Receipt.account_id,
            Receipt.amount,
            Receipt.payment_mode,
            Receipt.reference_no,
            Receipt.narration,
            Receipt.journal_id,
            Receipt.status,
            Member.member_name,
            Account.account_number,
        )
        .join(Member, Member.id == Receipt.member_id)
        .outerjoin(Account, Account.id == Receipt.account_id)
        .filter(Receipt.id == receipt_id)
        .first()
    )

    if not r:
        return None

    return {
        "id":             r.id,
        "receipt_no":     r.receipt_no,
        "receipt_date":   str(r.receipt_date),
        "member_id":      r.member_id,
        "member_name":    r.member_name,
        "account_id":     r.account_id,
        "account_number": r.account_number,
        "amount":         float(r.amount),
        "payment_mode":   r.payment_mode,
        "reference_no":   r.reference_no,
        "narration":      r.narration,
        "journal_id":     r.journal_id,
        "status":         r.status,
    }


# ─────────────────────────────────────────────
# READ — list
# ─────────────────────────────────────────────

def get_receipts(db: Session):
    results = (
        db.query(
            Receipt.id,
            Receipt.receipt_no,
            Receipt.receipt_date,
            Receipt.amount,
            Receipt.payment_mode,
            Receipt.reference_no,
            Receipt.narration,
            Receipt.status,
            Member.member_name,
            Member.id.label("member_id"),
            Account.account_number,
            Account.id.label("account_id"),
        )
        .join(Member, Member.id == Receipt.member_id)
        .outerjoin(Account, Account.id == Receipt.account_id)
        .order_by(Receipt.receipt_date.desc(), Receipt.id.desc())
        .all()
    )

    return [
        {
            "id":             r.id,
            "receipt_no":     r.receipt_no,
            "receipt_date":   str(r.receipt_date),
            "amount":         float(r.amount),
            "payment_mode":   r.payment_mode,
            "reference_no":   r.reference_no,
            "narration":      r.narration,
            "status":         r.status,
            "member_name":    r.member_name,
            "member_id":      r.member_id,
            "account_number": r.account_number,
            "account_id":     r.account_id,
        }
        for r in results
    ]
