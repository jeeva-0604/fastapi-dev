from sqlalchemy.orm import Session
from api.models.account import JournalEntry, JournalDetail


def create_journal(db: Session, date, description, entries, user_id, reference_type=None, reference_id=None):
    """
    entries = [
        {"ledger_id": 1, "debit": 1000},
        {"ledger_id": 10, "credit": 1000}
    ]
    """

    total_debit = sum(e.get("debit", 0) for e in entries)
    total_credit = sum(e.get("credit", 0) for e in entries)

    # ✅ IMPORTANT VALIDATION
    if total_debit != total_credit:
        raise ValueError("Journal not balanced (Debit != Credit)")

    journal = JournalEntry(
        entry_date=date,
        description=description,
        created_by=user_id,
        reference_type=reference_type,
        reference_id=reference_id
    )

    db.add(journal)
    db.flush()  # get journal.id

    for e in entries:
        detail = JournalDetail(
            journal_id=journal.id,
            ledger_id=e["ledger_id"],
            debit=e.get("debit", 0),
            credit=e.get("credit", 0)
        )
        db.add(detail)

    return journal