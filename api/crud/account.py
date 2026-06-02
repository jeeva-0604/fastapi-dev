from sqlalchemy.orm import Session
from api.models.account import Account, AuditLog, JournalDetail, JournalEntry
import random

def generate_account_number():
    return f"AC{random.randint(10000,99999)}"

def create_account(db: Session, member_id: int, account_type: str):
    account = Account(
        account_number=generate_account_number(),
        member_id=member_id,
        account_type=account_type
    )
    db.add(account)
    db.commit()
    db.refresh(account)
    return account
from sqlalchemy.orm import joinedload

def get_accounts(db: Session):
    accounts = db.query(Account).options(
        joinedload(Account.member),
        joinedload(Account.ledger),
        joinedload(Account.account_type),
        joinedload(Account.branch)
    ).all()

    result = []
    for acc in accounts:
        result.append({
            "id": acc.id,
            "account_number": acc.account_number,
            "status": acc.status,
            "balance": float(acc.balance or 0),

            "member_name": acc.member.member_name if acc.member else None,
            "account_type": acc.account_type.name if acc.account_type else None,
            "ledger_name": acc.ledger.name if acc.ledger else None,
            "branch_name": acc.branch.name if acc.branch else None,
        })

    return result
 

def log_audit(
    db: Session,
    user_id: int,
    action: str,
    module: str,
    record_id: int,
    ip_address: str = None,
    user_agent: str = None,
    old_data: dict = None,
    new_data: dict = None
):
    audit_entry = AuditLog(
        user_id=user_id,
        action=action,
        module=module,
        record_id=record_id,
        ip_address=ip_address,
        user_agent=user_agent,
        old_data=old_data,
        new_data=new_data
    )
    db.add(audit_entry)
    db.commit()

def create_journal_entry(db, date, description, entries, user_id):
    journal = JournalEntry(
        entry_date=date,
        description=description,
        created_by=user_id
    )
    db.add(journal)
    db.flush()

    for e in entries:
        detail = JournalDetail(
            journal_id=journal.id,
            ledger_id=e["ledger_id"],
            debit=e.get("debit", 0),
            credit=e.get("credit", 0)
        )
        db.add(detail)

    db.commit()