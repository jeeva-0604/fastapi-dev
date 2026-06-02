from sqlalchemy import Column, Integer, String, Date, Numeric, Boolean, ForeignKey, DateTime
from sqlalchemy.sql import func
from api.core.database import Base

class FixedDeposit(Base):
    __tablename__ = "fd"

    id = Column(Integer, primary_key=True, index=True)

    account_id = Column(Integer, ForeignKey("accounts.id"), nullable=False)

    deposit_amount = Column(Numeric(15, 2), nullable=False)
    interest_rate = Column(Numeric(5, 2), nullable=False)
    tenure_months = Column(Integer, nullable=False)

    start_date = Column(Date, nullable=False)
    maturity_date = Column(Date, nullable=False)

    maturity_amount = Column(Numeric(15, 2), default=0)
    interest_amount = Column(Numeric(15, 2), default=0)

    status = Column(String(30), default="PENDING")

    # Ledger Mapping
    fd_ledger_id = Column(Integer, nullable=True)
    interest_ledger_id = Column(Integer, nullable=True)

    approved_by = Column(Integer, nullable=True)
    closed_by = Column(Integer, nullable=True)

    maturity_posted = Column(Boolean, default=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    # For preclosure
    premature_closed = Column(Boolean, default=False)
    premature_closed_date = Column(Date, nullable=True)
    penalty_amount = Column(Numeric(15,2), default=0)
    actual_interest_amount = Column(Numeric(15,2), default=0)