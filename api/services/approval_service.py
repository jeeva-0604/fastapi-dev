from sqlalchemy.orm import Session
from api.core.constants import INSURANCE_FEE, MEMBERSHIP_FEE, SHARE_CAPITAL
from api.models.transaction import Voucher
from api.models.member import Member  
from api.models.account import Account, AccountType, Ledger, JournalEntry, JournalDetail

def approve_member(db: Session, member_id: int, user_id: int):

    try:
        member = db.query(Member).filter(Member.id == member_id).first()

        if not member:
            raise Exception("Member not found")

        if member.status == "APPROVED":
            return member

        # =========================
        # 1. CREATE MEMBER LEDGER
        # =========================
        ledger = db.query(Ledger).filter(
            Ledger.code == f"M-{member.member_no}"
        ).first()

        if not ledger:
            ledger = Ledger(
                name=f"{member.member_name} - Ledger",
                code=f"M-{member.member_no}",
                group_type="LIABILITY",
                is_group=False,
                level=4
            )
            db.add(ledger)
            db.flush()

        member.ledger_id = ledger.id

        # =========================
        # 2. CREATE ONLY THRIFT ACCOUNT ✅
        # =========================

        if not db.query(Account).filter_by(
            member_id=member.id,
            account_type_id=1
        ).first():
            db.add(Account(
                member_id=member.id,
                account_number=f"TH-{member.member_no}",
                account_type_id=1,
                status="ACTIVE"
            ))

        # =========================
        # 3. CREATE VOUCHER
        # =========================
        total_amount = SHARE_CAPITAL + INSURANCE_FEE

        voucher = db.query(Voucher).filter(
            Voucher.voucher_no == f"JV-{member.member_no}"
        ).first()

        if not voucher:
            voucher = Voucher(
                voucher_no=f"JV-{member.member_no}",
                voucher_type="JV",
                voucher_date=member.admission_date,
                narration="Member Joining Entry",
                amount=total_amount,
                created_by=user_id
            )
            db.add(voucher)
            db.flush()

        # =========================
        # 4. JOURNAL ENTRY
        # =========================
        journal = JournalEntry(
            entry_date=member.admission_date,
            description="Member Joining Entry",
            voucher_id=voucher.id,
            created_by=user_id
        )
        db.add(journal)
        db.flush()

        # =========================
        # 5. LEDGERS
        # =========================
        cash_ledger = get_ledger_by_code(db, "1101")
        share_ledger = get_ledger_by_code(db, "3100")
        insurance_ledger = get_ledger_by_code(db, "2104")

        # =========================
        # 6. CORRECT ACCOUNTING ENTRY ✅
        # =========================
        db.add_all([

            # 1️⃣ Cash Dr (No member)
            JournalDetail(
                journal_id=journal.id,
                ledger_id=cash_ledger.id,
                debit=total_amount,
                credit=0
            ),

            # 2️⃣ Member Control Cr (IMPORTANT)
            JournalDetail(
                journal_id=journal.id,
                ledger_id=member.ledger_id,
                debit=0,
                credit=total_amount,
                member_id=member.id   # ✅ ADD THIS
            ),

            # 3️⃣ Share Allocation
            JournalDetail(
                journal_id=journal.id,
                ledger_id=member.ledger_id,
                debit=SHARE_CAPITAL,
                credit=0,
                member_id=member.id   # ✅ ADD
            ),
            JournalDetail(
                journal_id=journal.id,
                ledger_id=share_ledger.id,
                debit=0,
                credit=SHARE_CAPITAL,
                member_id=member.id   # ✅ ADD (VERY IMPORTANT)
            ),

            # 4️⃣ Insurance Allocation
            JournalDetail(
                journal_id=journal.id,
                ledger_id=member.ledger_id,
                debit=INSURANCE_FEE,
                credit=0,
                member_id=member.id   # ✅ ADD
            ),
            JournalDetail(
                journal_id=journal.id,
                ledger_id=insurance_ledger.id,
                debit=0,
                credit=INSURANCE_FEE,
                member_id=member.id   # ✅ ADD
            ),
        ])

        # =========================
        # 7. APPROVE
        # =========================
        member.status = "APPROVED"

        db.commit()
        db.refresh(member)

        return member

    except Exception as e:
        db.rollback()
        raise e
    
def get_ledger_by_code(db, code: str):
    return db.query(Ledger).filter(Ledger.code == code).first()


from sqlalchemy import func

def get_member_balances(db, member_id):

    def get_balance(ledger_code):
        return db.query(func.coalesce(func.sum(
            JournalDetail.credit - JournalDetail.debit
        ), 0))\
        .join(Ledger, Ledger.id == JournalDetail.ledger_id)\
        .filter(Ledger.code == ledger_code)\
        .filter(JournalDetail.member_id == member_id)\
        .scalar()

    return {
        "share_balance": get_balance("3100"),
        "td_balance": get_balance("2101"),
        "loan_balance": get_balance("1204")
    }

def get_member_share_ledger(db, member_id):
    return db.query(Ledger).filter(
        Ledger.member_id == member_id,
        Ledger.parent_id == get_ledger_by_code(db, "3100").id
    ).first()

def get_member_td_ledger(db, member_id):
    return db.query(Ledger).filter(
        Ledger.member_id == member_id,
        Ledger.parent_id == get_ledger_by_code(db, "2101").id
    ).first()

def get_ledger_balance(db, ledger_id):
    result = db.execute("""
        SELECT 
            COALESCE(SUM(debit),0) - COALESCE(SUM(credit),0) as balance
        FROM journal_details
        WHERE ledger_id = :ledger_id
    """, {"ledger_id": ledger_id}).fetchone()

    return result.balance or 0

