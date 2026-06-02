from sqlalchemy import BigInteger, CheckConstraint, Column, Integer, ForeignKey, Numeric, String, DateTime, Column, Integer, Numeric, String, Date, TIMESTAMP, Text, UniqueConstraint, func
from datetime import datetime
from sqlalchemy.orm import relationship
from api.core.database import Base


from sqlalchemy import Column, Integer, String, Date, Numeric, ForeignKey, Text, TIMESTAMP, func
from sqlalchemy.orm import relationship
from api.core.database import Base


class Receipt(Base):
    __tablename__ = "receipts"

    id = Column(Integer, primary_key=True, autoincrement=True)

    receipt_no = Column(String(50), unique=True, index=True)

    receipt_date = Column(Date, nullable=False)

    member_id = Column(Integer, ForeignKey("members.id"), nullable=False)
    account_id = Column(Integer, ForeignKey("accounts.id"))

    amount = Column(Numeric(14, 2), nullable=False)

    payment_mode = Column(String(20))  # CASH / BANK / ONLINE
    reference_no = Column(String(100))
    narration = Column(Text)

    journal_id = Column(Integer, ForeignKey("journal_entries.id"))

    status = Column(String(20), default="POSTED")   # POSTED / CANCELLED / LOCKED

    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(TIMESTAMP, server_default=func.now())

    updated_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    updated_at = Column(TIMESTAMP, nullable=True, onupdate=func.now())

    # ✅ RELATIONSHIPS
    member = relationship("Member")
    account = relationship("Account")
    journal = relationship("JournalEntry")
    user = relationship("User", foreign_keys=[created_by])

    __table_args__ = (
        UniqueConstraint("receipt_no", name="uq_receipt_no"),
    )

class Payment(Base):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True)
    payment_no = Column(String, unique=True, index=True)

    payment_date = Column(Date, nullable=False)

    amount = Column(Numeric(14,2), nullable=False)

    payment_mode = Column(String(20))  # CASH / BANK / UPI

    account_id = Column(Integer, ForeignKey("accounts.id"))  # ✅ FROM ACCOUNT

    expense_ledger_id = Column(Integer, ForeignKey("ledgers.id"))  # ✅ TO LEDGER

    member_id = Column(Integer, ForeignKey("members.id"), nullable=True)  # optional

    pay_to = Column(String(200))  # vendor/member name

    reference_no = Column(String(100))
    narration = Column(Text)

    journal_id = Column(Integer, ForeignKey("journal_entries.id"))

    status = Column(String(20), default="POSTED")

    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(TIMESTAMP, server_default=func.now())

    # relationships
    account = relationship("Account")
    ledger = relationship("Ledger")
    member = relationship("Member")
    journal = relationship("JournalEntry")
  

class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    account_id = Column(Integer, ForeignKey("accounts.id"), nullable=False)
    txn_type = Column(String(10), nullable=False)  # DEBIT / CREDIT
    amount = Column(Numeric(14, 2), nullable=False)
    reference_type = Column(String(50))
    reference_id = Column(BigInteger)
    txn_date = Column(DateTime, server_default=func.now())
    remarks = Column(Text)
    transaction_type = Column(String(20))  # e.g., CASH, BANK, ONLINE
    created_at = Column(TIMESTAMP, server_default=func.now())

    __table_args__ = (
        CheckConstraint("txn_type IN ('DEBIT','CREDIT')", name="transactions_txn_type_check"),
        CheckConstraint("amount > 0", name="transactions_amount_check"),
    )

    account = relationship("Account")

class Voucher(Base):
    __tablename__ = "vouchers"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    voucher_no = Column(String, unique=True)
    voucher_type = Column(String)  # RECEIPT / PAYMENT
    voucher_date = Column(Date)
    amount = Column(Numeric(14,2))
    narration = Column(Text)
    created_by = Column(Integer)
    created_at = Column(TIMESTAMP, server_default=func.now())
    journal_entries = relationship("JournalEntry", back_populates="voucher")