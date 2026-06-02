from datetime import datetime
from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import func
from api.routes import collection
from api.schemas.demand import CollectionCreate
from api.models.member import Member, MemberEmployment, EmployeeThriftConfig
from api.models.account import Account, Branch, JournalDetail, JournalEntry, Loan, EMISchedule
from api.models.demand import Collection, CollectionDetail, DemandMaster, DemandDetail  
from sqlalchemy import extract  
from sqlalchemy.orm import joinedload
from datetime import datetime
from decimal import Decimal

def create_collection(db: Session, data: CollectionCreate, user_id: int):

    # 🔥 Duplicate check (unit-wise)
    existing = db.query(Collection).filter(
        Collection.reference_no == data.reference_no,
        Collection.unit_id == data.unit_id
    ).first()
    if existing:
        raise Exception("Collection already exists")

    if not data.items:
        raise Exception("No collection items")

    try:
        collection = Collection(
            collection_date=data.collection_date,
            unit_id=data.unit_id,
            reference_no=data.reference_no,
            status="PENDING"
        )
        db.add(collection)
        db.flush()

        total_amount = Decimal("0.00")
        total_members = 0

        for item in data.items:

            row_total = item.total()

            if row_total <= 0:
                raise Exception(f"Invalid amount for member {item.member_id}")

            # 🔥 DEMAND
            demand = db.query(DemandDetail).filter(
                DemandDetail.id == item.demand_detail_id
            ).first()

            if not demand:
                raise Exception("Demand not found")

            if demand.status == "PAID":
                raise Exception(f"Already paid member {item.member_id}")

            if row_total > demand.balance:
                raise Exception(f"Overpayment not allowed for member {item.member_id}")

            # 🔥 EMI
            if item.schedule_id:
                emi = db.query(EMISchedule).filter(
                    EMISchedule.id == item.schedule_id
                ).first()

                if not emi:
                    raise Exception(f"EMI not found for member {item.member_id}")

                emi_payment = item.principal_amount + item.interest_amount

                if emi_payment > (emi.total_amount - emi.paid_amount):
                    raise Exception(f"EMI overpayment for member {item.member_id}")

            # 🔥 LOAN
            if item.loan_id:
                loan = db.query(Loan).filter(
                    Loan.id == item.loan_id
                ).first()

                if not loan:
                    raise Exception(f"Loan not found for member {item.member_id}")

                if item.principal_amount > loan.outstanding_principal:
                    raise Exception("Principal exceeds outstanding")

            # 🔥 SAVE DETAIL
            detail = CollectionDetail(
                collection_id=collection.id,
                member_id=item.member_id,
                loan_id=item.loan_id,
                demand_detail_id=item.demand_detail_id,
                schedule_id=item.schedule_id,
                thrift_amount=item.thrift_amount,
                principal_amount=item.principal_amount,
                interest_amount=item.interest_amount,
                other_charges=item.other_charges,
                total_amount=row_total
            )
            db.add(detail)

            total_amount += row_total
            total_members += 1

        collection.total_amount = total_amount
        collection.total_members = total_members

        db.commit()

        return {
            "status": "success",
            "collection_id": collection.id,
            "total_amount": float(total_amount),
            "total_members": total_members
        }

    except Exception as e:
        db.rollback()
        raise e
    
def preview_collection(db: Session, data: CollectionCreate):

    total_amount = 0
    total_members = len(data.items)
    valid_members = 0
    invalid_members = 0
    errors = []

    for item in data.items:

        row_total = item.total()

        try:
            # ❌ ZERO CHECK
            if row_total <= 0:
                raise Exception("Invalid amount")

            # 🔥 DEMAND CHECK
            demand = db.query(DemandDetail).filter(
                DemandDetail.id == item.demand_detail_id
            ).first()

            if not demand:
                raise Exception("Demand not found")

            if demand.status == "PAID":
                raise Exception("Already paid")

            if row_total > demand.balance:
                raise Exception("Overpayment")

            # 🔥 EMI CHECK
            if item.schedule_id:
                emi = db.query(EMISchedule).filter(
                    EMISchedule.id == item.schedule_id
                ).first()

                if not emi:
                    raise Exception("EMI not found")

                emi_payment = item.principal_amount + item.interest_amount

                if emi_payment > (emi.total_amount - emi.paid_amount):
                    raise Exception("EMI overpayment")

            # 🔥 LOAN CHECK
            if item.loan_id:
                loan = db.query(Loan).filter(
                    Loan.id == item.loan_id
                ).first()

                if not loan:
                    raise Exception("Loan not found")

                if item.principal_amount > loan.outstanding_principal:
                    raise Exception("Principal exceeds outstanding")

            # ✅ VALID ROW
            total_amount += row_total
            valid_members += 1

        except Exception as e:
            invalid_members += 1
            errors.append({
                "member_id": item.member_id,
                "error": str(e)
            })

    return {
        "total_amount": float(total_amount),
        "total_members": total_members,
        "valid_members": valid_members,
        "invalid_members": invalid_members,
        "errors": errors,
        "can_post": invalid_members == 0
    }

def approve_collection(db: Session, collection_id: int, user_id: int):

    collection = db.query(Collection).options(
        joinedload(Collection.details)
    ).filter(Collection.id == collection_id).first()

    if not collection:
        raise Exception("Collection not found")

    if collection.status == "POSTED":
        raise Exception("Already posted")
    
    if collection.status == "APPROVED":
        raise Exception("Already Approved")
    
    if collection.status == "CANCELLED":
        raise Exception("Already Cancelled")

    collection.status = "APPROVED"
    collection.approved_by = user_id
    collection.approved_at = datetime.utcnow()
    db.commit()
    return {"status": "approved", "collection_id": collection.id}

def post_collection(db: Session, collection_id: int, user_id: int):

    collection = db.query(Collection).options(
        joinedload(Collection.details)
    ).filter(Collection.id == collection_id).first()

    if not collection:
        raise Exception("Collection not found")

    if collection.status != "APPROVED":
        raise Exception("Collection must be approved before posting")

    # 🔥 Prevent double posting
    if collection.status == "POSTED":
        raise Exception("Already posted")

    # 🔥 Create Journal Entry
    journal = JournalEntry(
        entry_date=collection.collection_date,
        reference_type="COLLECTION",
        reference_id=collection.id,
        description=f"Collection Ref: {collection.reference_no}",
        created_by=user_id
    )
    db.add(journal)
    db.flush()

    # 🔥 CONFIG (replace later with DB config)
    CASH_LEDGER_ID = 1
    THRIFT_LEDGER_ID = 2
    LOAN_LEDGER_ID = 3
    INTEREST_LEDGER_ID = 4

    # 🔥 Debit Entry
    db.add(JournalDetail(
        journal_id=journal.id,
        ledger_id=CASH_LEDGER_ID,
        debit=collection.total_amount,
        credit=0
    ))

    # 🔥 Loop through details
    for d in collection.details:

        if d.is_posted:
            continue  # already processed

        row_total = d.total_amount

        # 🔍 Fetch related data
        demand = db.query(DemandDetail).get(d.demand_detail_id) if d.demand_detail_id else None
        emi = db.query(EMISchedule).get(d.schedule_id) if d.schedule_id else None
        loan = db.query(Loan).get(d.loan_id) if d.loan_id else None

        # 🔥 Credit Entries
        if d.thrift_amount > 0:
            db.add(JournalDetail(
                journal_id=journal.id,
                ledger_id=THRIFT_LEDGER_ID,
                member_id=d.member_id,
                debit=0,
                credit=d.thrift_amount
            ))

        if d.principal_amount > 0:
            db.add(JournalDetail(
                journal_id=journal.id,
                ledger_id=LOAN_LEDGER_ID,
                member_id=d.member_id,
                debit=0,
                credit=d.principal_amount
            ))

        if d.interest_amount > 0:
            db.add(JournalDetail(
                journal_id=journal.id,
                ledger_id=INTEREST_LEDGER_ID,
                member_id=d.member_id,
                debit=0,
                credit=d.interest_amount
            ))

        # 🔥 UPDATE DEMAND
        if demand:
            demand.paid_amount += row_total
            demand.balance = demand.total_demand - demand.paid_amount
            demand.status = "PAID" if demand.balance <= 0 else "PARTIAL"

        # 🔥 UPDATE EMI
        if emi:
            emi_payment = d.principal_amount + d.interest_amount
            emi.paid_amount += emi_payment
            if emi.paid_amount >= emi.total_amount:
                emi.status = "PAID"

        # 🔥 UPDATE LOAN
        if loan:
            loan.outstanding_principal -= d.principal_amount

        # 🔥 Mark posted
        d.is_posted = True
        d.posted_at = datetime.utcnow()
        d.posted_by = user_id

    # 🔥 Update collection
    collection.status = "POSTED"
    collection.journal_id = journal.id
    collection.posted_by = user_id
    collection.posted_at = datetime.utcnow()

    db.commit()

    return {
        "status": "posted",
        "journal_id": journal.id,
        "collection_id": collection.id
    }

def reverse_collection(db: Session, collection_id: int, user_id: int):

    collection = db.query(Collection).filter(
        Collection.id == collection_id
    ).first()

    if not collection:
        raise Exception("Collection not found")

    if collection.status != "POSTED":
        raise Exception("Only posted collection can be reversed")

    # 🔍 Get original journal
    journal = db.query(JournalEntry).filter(
        JournalEntry.reference_type == "COLLECTION",
        JournalEntry.reference_id == collection.id
    ).first()

    if not journal:
        raise Exception("Journal not found")

    # 🔁 Create reverse journal
    reverse_journal = create_reverse_journal(db, journal, user_id)

    # 🔄 Reverse business impact
    for d in collection.details:

        # Demand rollback
        if d.demand_detail_id:
            demand = db.query(DemandDetail).get(d.demand_detail_id)
            if demand:
                demand.paid_amount -= d.total_amount
                demand.balance = demand.total_demand - demand.paid_amount
                demand.status = "UNPAID" if demand.paid_amount == 0 else "PARTIAL"

        # EMI rollback
        if d.schedule_id:
            emi = db.query(EMISchedule).get(d.schedule_id)
            if emi:
                emi.paid_amount -= (d.principal_amount + d.interest_amount)
                emi.status = "PENDING"

        # Loan rollback
        if d.loan_id:
            loan = db.query(Loan).get(d.loan_id)
            if loan:
                loan.outstanding_principal += d.principal_amount

        d.is_posted = False

    collection.status = "REVERSED"

    db.commit()

    return {
        "status": "reversed",
        "collection_id": collection.id,
        "reverse_journal_id": reverse_journal.id
    }

def create_reverse_journal(db: Session, original_journal: JournalEntry, user_id: int):
    
    reverse_entry = JournalEntry(
        entry_date=datetime.now().date(),
        reference_type="COLLECTION_REVERSAL",
        reference_id=original_journal.reference_id,
        description=f"Reversal of Journal ID {original_journal.id}",
        created_by=user_id
    )
    db.add(reverse_entry)
    db.flush()

    for detail in original_journal.details:
        reverse_detail = JournalDetail(
            journal_id=reverse_entry.id,
            ledger_id=detail.ledger_id,
            member_id=detail.member_id,
            debit=detail.credit,   # 🔁 swap
            credit=detail.debit    # 🔁 swap
        )
        db.add(reverse_detail)

    return reverse_entry