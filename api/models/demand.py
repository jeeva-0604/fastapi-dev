from sqlalchemy import Column, Integer, String, Date, Boolean, Numeric, ForeignKey, TIMESTAMP, UniqueConstraint, func
from sqlalchemy.orm import relationship
from api.core.database import Base
from sqlalchemy import Column, Integer, BigInteger, Numeric, String, Date, DateTime, ForeignKey, Boolean, func
from sqlalchemy.orm import relationship
from sqlalchemy.ext.hybrid import hybrid_property 

class CollectionStatus:
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    POSTED = "POSTED"
    CANCELLED = "CANCELLED"

class DemandMaster(Base):
    __tablename__ = "demand_master"

    id = Column(Integer, primary_key=True, autoincrement=True)
    demand_date = Column(Date, nullable=False)  # Represents the Month (e.g., 2024-05-01)
    status = Column(String(20), default="GENERATED")  # GENERATED / LOCKED / CLOSED
    unit_id = Column(Integer)
    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(TIMESTAMP, server_default=func.now())

    # Relationship to the lines
    details = relationship("DemandDetail", back_populates="master_record", cascade="all, delete-orphan")

class DemandDetail(Base):
    __tablename__ = "demand_details"

    id = Column(Integer, primary_key=True, autoincrement=True)
    demand_id = Column(Integer, ForeignKey("demand_master.id"), nullable=False)
    member_id = Column(Integer, ForeignKey("members.id"), nullable=False)
    
    # 1. Loan Specifics (Links to emi_schedule)
    loan_id = Column(Integer, ForeignKey("loans.id"), nullable=True)
    schedule_id = Column(Integer, ForeignKey("emi_schedule.id"), nullable=True)
    principal = Column(Numeric(14, 2), default=0)
    interest = Column(Numeric(14, 2), default=0)
    penalty = Column(Numeric(14, 2), default=0)
    
    # 2. Subscriptions (The "Missing" Columns)
    thrift_amount = Column(Numeric(12, 2), default=0)    # Regular Savings
    insurance_amount = Column(Numeric(12, 2), default=0) # DBF / Group Insurance
    share_amount = Column(Numeric(12, 2), default=0)     # Share Capital Installment
    
    # 3. Totals
    total_demand = Column(Numeric(14, 2), default=0) # Sum of all above
    paid_amount = Column(Numeric(14, 2), default=0)
    balance = Column(Numeric(14, 2), default=0)      # total_demand - paid_amount
    
    # 4. Metadata
    status = Column(String(20), default="UNPAID") # UNPAID / PARTIAL / PAID
    is_arrears = Column(Boolean, default=False)    # Was this brought forward?
    arrears_from_id = Column(Integer, ForeignKey("demand_details.id"))
    master_record = relationship("DemandMaster", back_populates="details")
    member = relationship("Member", back_populates="demand_details")
    collection_details = relationship("CollectionDetail")
    emi_schedule = relationship("EMISchedule")
    loan = relationship("Loan")
    __table_args__ = (
        UniqueConstraint("demand_id", "member_id", "loan_id", name="uq_member_loan_demand"),
    )

class Collection(Base):
    __tablename__ = "collections"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    collection_date = Column(Date, nullable=False, server_default=func.current_date())
    unit_id = Column(Integer, nullable=False) # L&T Unit (e.g., Factory, HQ)
    
    # Track the source (e.g., "Salary Scroll April 2026")
    reference_no = Column(String(50), unique=True, index=True)
    
    total_amount = Column(Numeric(14, 2), default=0.00)
    total_members = Column(Integer, default=0)
    payment_mode = Column(String(20))
    status = Column(String(20), default="PENDING")
    journal_id = Column(Integer, ForeignKey("journal_entries.id"))    
    is_posted = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())
    posted_at = Column(DateTime)
    posted_by = Column(Integer)
    approved_by = Column(Integer)
    approved_at = Column(DateTime)
    is_reversed = Column(Boolean, default=False)
    reversed_at = Column(DateTime)
    reversed_by = Column(Integer)
    reversal_journal_id = Column(Integer, ForeignKey("journal_entries.id"))
    __table_args__ = (
        UniqueConstraint("unit_id", "reference_no", name="uq_unit_reference"),
    )

    # Relationships
    details = relationship("CollectionDetail", back_populates="parent", cascade="all, delete-orphan")
    journal = relationship(
        "JournalEntry",
        foreign_keys=[journal_id]
    )

    reversal_journal = relationship(
        "JournalEntry",
        foreign_keys=[reversal_journal_id]
    )

class CollectionDetail(Base):
    __tablename__ = "collection_details"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    collection_id = Column(BigInteger, ForeignKey("collections.id", ondelete="CASCADE"), nullable=False)
    
    member_id = Column(Integer, ForeignKey("members.id"), nullable=False)
    loan_id = Column(Integer, ForeignKey("loans.id"), nullable=True) # Optional if only paying thrift
    demand_detail_id = Column(Integer, ForeignKey("demand_details.id"))
    schedule_id = Column(Integer, ForeignKey("emi_schedule.id"))
    # Financial Components
    thrift_amount = Column(Numeric(14, 2), default=0.00)
    principal_amount = Column(Numeric(14, 2), default=0.00)
    interest_amount = Column(Numeric(14, 2), default=0.00)
    other_charges = Column(Numeric(14, 2), default=0.00)
    total_amount = Column(Numeric(14, 2), default=0.00)
    # Flag to ensure we don't post to ledger twice
    is_posted = Column(Boolean, default=False)
    created_at = Column(DateTime, server_default=func.now())
    posted_at = Column(DateTime)
    posted_by = Column(Integer)

    # Relationships
    parent = relationship("Collection", back_populates="details")
    member = relationship("Member") # Assuming you have a Member model
    loan = relationship("Loan")     # Assuming you have a Loan model
    demand_detail = relationship("DemandDetail")
    emi_schedule = relationship("EMISchedule")

    @hybrid_property
    def row_total(self):
        return self.thrift_amount + self.principal_amount + self.interest_amount + self.other_charges