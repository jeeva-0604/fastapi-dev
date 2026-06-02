# from sqlalchemy.orm import Session
# from api.models.transaction import Receipt, Transaction
# from api.models.member import Member
# from api.models.account import Ledger
# from api.crud.journal import create_journal


# CASH_LEDGER_CODE = "CASH"
# BANK_LEDGER_CODE = "BANK"


# def create_receipt(db: Session, data, user_id: int):

#     member = db.query(Member).filter(Member.id == data.member_id).first()

#     if not member or not member.ledger_id:
#         raise Exception("Member ledger not found")

#     member_ledger_id = member.ledger_id

#     # =====================
#     # 1. CREATE RECEIPT
#     # =====================
#     receipt = Receipt(
#         receipt_date=data.receipt_date,
#         member_id=data.member_id,
#         account_id=data.account_id,
#         amount=data.amount,
#         payment_mode=data.payment_mode,
#         reference_no=data.reference_no,
#         narration=data.narration,
#         created_by=user_id
#     )
#     db.add(receipt)
#     db.flush()

#     # =====================
#     # 2. GET LEDGERS
#     # =====================
#     cash_ledger = db.query(Ledger).filter(Ledger.code == CASH_LEDGER_CODE).first()
#     bank_ledger = db.query(Ledger).filter(Ledger.code == BANK_LEDGER_CODE).first()

#     cash_bank_ledger_id = cash_ledger.id if data.payment_mode == "CASH" else bank_ledger.id

#     # =====================
#     # 3. JOURNAL ENTRY
#     # =====================
#     journal = create_journal(
#         db=db,
#         date=data.receipt_date,
#         description=f"Receipt #{receipt.id}",
#         user_id=user_id,
#         reference_type="RECEIPT",
#         reference_id=receipt.id,
#         entries=[
#             {"ledger_id": cash_bank_ledger_id, "debit": data.amount},
#             {"ledger_id": member_ledger_id, "credit": data.amount},
#         ]
#     )

#     receipt.journal_id = journal.id

#     # =====================
#     # 4. TRANSACTION TABLE
#     # =====================
#     if data.account_id:
#         txn = Transaction(
#             account_id=data.account_id,
#             txn_type="CREDIT",
#             amount=data.amount,
#             reference_type="RECEIPT",
#             reference_id=receipt.id,
#             remarks=data.narration
#         )
#         db.add(txn)

#     db.commit()
#     db.refresh(receipt)

#     return receipt
