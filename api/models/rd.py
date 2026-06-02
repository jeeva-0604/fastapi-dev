from xmlrpc.client import Boolean

from sqlalchemy import BigInteger, CheckConstraint, Column, Integer, ForeignKey, Numeric, String, DateTime, Column, Integer, Numeric, String, Date, TIMESTAMP, Text, UniqueConstraint,Boolean, func
from datetime import datetime
from sqlalchemy.orm import relationship
from api.core.database import Base

class RecurringDeposit(Base):
    __tablename__ = "rd"

    id = Column(Integer, primary_key=True, autoincrement=True)

    account_id = Column(Integer, ForeignKey("accounts.id"), nullable=False)

    monthly_amount = Column(Numeric(12, 2), nullable=False)
    interest_rate = Column(Numeric(5, 2), nullable=False)
    tenure_months = Column(Integer, nullable=False)

    total_installments_paid = Column(Integer, default=0)  # ✅ IMPORTANT
    maturity_amount = Column(Numeric(14, 2))              # ✅ IMPORTANT

    start_date = Column(Date, nullable=False)
    maturity_date = Column(Date, nullable=False)

    status = Column(String(20), default="PENDING")  # ACTIVE / CLOSED / DEFAULTED

    preclosure_date = Column(Date, nullable=True)
    preclosure_amount = Column(Numeric(14,2), default=0)
    penalty_amount = Column(Numeric(14,2), default=0)

    closed_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(TIMESTAMP, server_default=func.now())

    rd_ledger_id = Column(Integer, ForeignKey("ledgers.id"))  # RD Liability
    interest_ledger_id = Column(Integer, ForeignKey("ledgers.id"))

    maturity_posted = Column(Boolean, default=False)
    maturity_posted_at = Column(DateTime)
    maturity_posted_by = Column(Integer)

    account = relationship("Account")
    installments = relationship(
        "RecurringDepositInstallment",
        back_populates="rd",
        cascade="all, delete-orphan"
    )

class RecurringDepositInstallment(Base):
    __tablename__ = "rd_installments"

    id = Column(Integer, primary_key=True, autoincrement=True)

    rd_id = Column(Integer, ForeignKey("rd.id"), nullable=False)

    installment_no = Column(Integer, nullable=False)
    due_date = Column(Date, nullable=False)

    amount = Column(Numeric(12, 2), nullable=False)
    paid_amount = Column(Numeric(12, 2), default=0)

    status = Column(String(20), default="PENDING")  # PENDING / PAID / OVERDUE

    paid_date = Column(Date)

    created_at = Column(TIMESTAMP, server_default=func.now())

    rd = relationship("RecurringDeposit", back_populates="installments")

