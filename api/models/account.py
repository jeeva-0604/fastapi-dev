from sqlalchemy import JSON, TIMESTAMP, BigInteger, Boolean, CheckConstraint, Column, DateTime, Float, Integer, Numeric, String, ForeignKey, Date, Text, UniqueConstraint, func
from sqlalchemy.orm import relationship
from api.core.database import Base
 

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(150), nullable=False)
    email = Column(String(150), unique=True, nullable=False)
    phone = Column(String(15))
    password_hash = Column(Text, nullable=False)
    role_id = Column(Integer, ForeignKey("roles.id"))
    is_active = Column(Boolean, default=True)
    created_at = Column(TIMESTAMP, server_default=func.now())
    branch_id = Column(Integer, ForeignKey("branches.id"))

    role = relationship("Role", back_populates="users")
    branch = relationship("Branch")


class Account(Base):
    __tablename__ = "accounts"

    id = Column(Integer, primary_key=True, index=True)
    account_number = Column(String, unique=True, index=True) 
    member_id = Column(Integer, ForeignKey("members.id"))
    branch_id = Column(Integer, ForeignKey("branches.id"))  # ✅ ADD THIS
    ledger_id = Column(Integer, ForeignKey("ledgers.id"))
    account_type_id = Column(Integer, ForeignKey("account_types.id"))
    opened_date = Column(Date)
    status = Column(String(20), default="ACTIVE")
    balance = Column(Numeric(14,2), default=0)
    member = relationship("Member") 
    branch = relationship("Branch", back_populates="accounts")  # ✅ ADD THIS
    account_type = relationship("AccountType") 
    ledger = relationship("Ledger")
    loan_payments = relationship("LoanPayment", back_populates="account")
    loan_disbursements_from = relationship(
        "LoanDisbursement",
        foreign_keys="[LoanDisbursement.bank_account_id]"
    )

    loan_disbursements_to = relationship(
        "LoanDisbursement",
        foreign_keys="[LoanDisbursement.loan_account_id]"
    )

class AccountType(Base):
    __tablename__ = "account_types"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50))
    interest_rate = Column(Numeric(5, 2))
    min_balance = Column(Numeric(12, 2))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    ledger_id = Column(Integer, ForeignKey("ledgers.id"))
    tenure_months = Column(Integer)  # for fixed deposits, recurring deposits
    compounding_type = Column(String(20))  # DAILY, MONTHLY, QUARTERLY, ANNUALLY
    penalty_rate = Column(Numeric(5, 2))  # for overdue accounts
    is_active = Column(Boolean, default=True)
    premature_penalty = Column(Numeric(5, 2))  # for fixed deposits withdrawn before maturity
    ledger = relationship("Ledger")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(Integer)
    action = Column(String(50))
    module = Column(String(50))
    record_id = Column(Integer)
    ip_address = Column(String(50))
    user_agent = Column(Text)
    old_data = Column(JSON)
    new_data = Column(JSON)
    created_at = Column(TIMESTAMP, server_default=func.now())
 

class Branch(Base):
    __tablename__ = "branches"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(150), nullable=False)
    unit_number = Column(String(50))
    building_name = Column(String(150))
    address = Column(Text)
    created_at = Column(TIMESTAMP, server_default=func.now())
    accounts = relationship("Account", back_populates="branch")

class DailyAccountBalance(Base):
    __tablename__ = "daily_account_balance"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    account_id = Column(Integer, nullable=False)
    balance_date = Column(Date, nullable=False)
    closing_balance = Column(Numeric(14, 2), nullable=False)
    created_at = Column(TIMESTAMP, server_default=func.now())

    __table_args__ = (
        UniqueConstraint("account_id", "balance_date", name="daily_account_balance_account_id_balance_date_key"),
    )
 
class DailyClosing(Base):
    __tablename__ = "daily_closing"

    id = Column(Integer, primary_key=True, autoincrement=True)
    closing_date = Column(Date, nullable=False, unique=True)
    total_deposit = Column(Numeric(14, 2), default=0)
    total_withdrawal = Column(Numeric(14, 2), default=0)
    total_loan_disbursed = Column(Numeric(14, 2), default=0)
    total_loan_collected = Column(Numeric(14, 2), default=0)
    cash_in_hand = Column(Numeric(14, 2), default=0)
    bank_balance = Column(Numeric(14, 2), default=0)
    created_at = Column(TIMESTAMP, server_default=func.now())

    __table_args__ = (
        UniqueConstraint("closing_date", name="daily_closing_closing_date_key"),
    ) 

class EMISchedule(Base):
    __tablename__ = "emi_schedule"

    id = Column(Integer, primary_key=True, autoincrement=True)
    loan_id = Column(Integer, ForeignKey("loans.id"), nullable=False)
    installment_no = Column(Integer, nullable=False)
    due_date = Column(Date, nullable=False)
    principal = Column(Numeric(12, 2), default=0)
    interest = Column(Numeric(12, 2), default=0)
    total_amount = Column(Numeric(12, 2), default=0)
    paid_amount = Column(Numeric(12, 2), default=0)
    penalty = Column(Numeric(12, 2), default=0)
    status = Column(String(20), default="PENDING")
    days_overdue = Column(Integer, default=0)
    penalty_amount = Column(Numeric(12, 2), default=0)
    created_at = Column(TIMESTAMP, server_default=func.now())
    days = Column(Integer)  # ✅ ADD THIS
    outstanding = Column(Float)   # ✅ ADD THIS

    loan = relationship("Loan", back_populates="emi_schedules")

class InterestConfig(Base):
    __tablename__ = "interest_config"

    id = Column(Integer, primary_key=True, autoincrement=True)
    product_type = Column(String(50), nullable=False)
    min_amount = Column(Numeric(12, 2), nullable=False)
    max_amount = Column(Numeric(12, 2), nullable=False)
    interest_rate = Column(Numeric(5, 2), nullable=False)
    penalty_rate = Column(Numeric(5, 2), default=0)
    effective_from = Column(Date, nullable=False)
    status = Column(String(20), default="ACTIVE")
    created_at = Column(TIMESTAMP, server_default=func.now())
 

class InterestPosting(Base):
    __tablename__ = "interest_postings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    account_id = Column(Integer, nullable=False)
    journal_id = Column(Integer, ForeignKey("journal_entries.id"))
    interest_amount = Column(Numeric(12, 2), nullable=False)
    posting_date = Column(Date, nullable=False)
    created_at = Column(TIMESTAMP, server_default=func.now())    
 

class JournalDetail(Base):
    __tablename__ = "journal_details"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    journal_id = Column(BigInteger, ForeignKey("journal_entries.id", ondelete="CASCADE"), nullable=False)
    ledger_id = Column(Integer, ForeignKey("ledgers.id"), nullable=False)
    member_id = Column(Integer, ForeignKey("members.id"))
    debit = Column(Numeric(14, 2), default=0)
    credit = Column(Numeric(14, 2), default=0)
    created_at = Column(TIMESTAMP, server_default=func.now())

    __table_args__ = (
        CheckConstraint("debit >= 0", name="journal_details_debit_check"),
        CheckConstraint("credit >= 0", name="journal_details_credit_check"),
    )

    journal = relationship("JournalEntry", back_populates="details")
    ledger = relationship("Ledger", back_populates="journal_details")
    member = relationship("Member")
 

class JournalEntry(Base):
    __tablename__ = "journal_entries"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    entry_date = Column(Date, nullable=False)
    reference_type = Column(String(50))
    reference_id = Column(Integer)
    voucher_id = Column(Integer, ForeignKey("vouchers.id"))
    description = Column(Text)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(TIMESTAMP, server_default=func.now())

    # Relationships
    details = relationship("JournalDetail", back_populates="journal", cascade="all, delete-orphan")
    user = relationship("User")  # assuming you have a User model
    voucher = relationship("Voucher", back_populates="journal_entries") 


class Ledger(Base):
    __tablename__ = "ledgers"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(150), nullable=False)
    code = Column(String(20), unique=True)
    parent_id = Column(Integer, ForeignKey("ledgers.id"))
    group_type = Column(String(20))      # ASSET, LIABILITY, EQUITY, INCOME, EXPENSE
    account_type = Column(String(20))    # ASSET, LIABILITY, EQUITY, INCOME, EXPENSE
    category = Column(String(30), nullable=True)    # BANK / MEMBER / LOAN / FD / RD
    entity_id = Column(Integer, nullable=True)
    branch_id = Column(Integer, nullable=True)
    nature = Column(String(10))    # DEBIT / CREDIT
    is_group = Column(Boolean, default=False)
    allow_transaction = Column(Boolean, default=True)
    level = Column(Integer)
    schedule_code = Column(String(5), nullable=True)
    opening_balance = Column(Numeric(15, 2), default=0)
    opening_balance_type = Column(String(5))    # DR / CR
    is_system = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    remarks = Column(Text, nullable=True)
    created_at = Column(TIMESTAMP, server_default=func.now())

    parent = relationship("Ledger", remote_side=[id])
    journal_details = relationship("JournalDetail", back_populates="ledger")
    member_ledgers = relationship("MemberLedger", back_populates="ledger")
    

class MemberLedger(Base):
    __tablename__ = "member_ledgers"

    id = Column(Integer, primary_key=True)
    member_id = Column(Integer, ForeignKey("members.id"))
    ledger_id = Column(Integer, ForeignKey("ledgers.id"))
    created_at = Column(TIMESTAMP, server_default=func.now())
    member = relationship("Member", back_populates="member_ledgers")
    ledger = relationship("Ledger", back_populates="member_ledgers")
 

class LoanPayment(Base):
    __tablename__ = "loan_payments"

    id = Column(Integer, primary_key=True)

    loan_id = Column(Integer, ForeignKey("loans.id"), nullable=False)

    payment_date = Column(Date, nullable=False)

    amount = Column(Numeric(12,2), nullable=False)

    principal_amount = Column(Numeric(12,2))
    interest_amount = Column(Numeric(12,2))
    penalty_amount = Column(Numeric(12,2), default=0)

    payment_mode = Column(String(20))
    reference_no = Column(String(100))

    account_id = Column(Integer, ForeignKey("accounts.id"))  # ✅ IMPORTANT

    journal_id = Column(Integer, ForeignKey("journal_entries.id"))

    status = Column(String(20), default="POSTED")

    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(TIMESTAMP, server_default=func.now())

    loan = relationship("Loan", back_populates="payments")
    account = relationship("Account", back_populates="loan_payments")
    journal = relationship("JournalEntry")

class LoanDisbursement(Base):
    __tablename__ = "loan_disbursements"

    id = Column(Integer, primary_key=True)
    disbursement_no = Column(String, unique=True)

    loan_id = Column(Integer, ForeignKey("loans.id"), nullable=False)

    loan_account_id = Column(Integer, ForeignKey("accounts.id"))
    bank_account_id = Column(Integer, ForeignKey("accounts.id"))

    disbursement_date = Column(Date)

    gross_amount = Column(Numeric(14,2))
    share_deduction = Column(Numeric(14,2), default=0)
    old_loan_adjustment = Column(Numeric(14,2), default=0)
    net_amount = Column(Numeric(14,2))

    payment_mode = Column(String(20))

    journal_id = Column(Integer, ForeignKey("journal_entries.id"))
    status = Column(String(20), default="POSTED")
    created_by = Column(Integer)
    created_at = Column(TIMESTAMP, server_default=func.now())
    loan = relationship("Loan", back_populates="disbursements")
    loan_account = relationship("Account", foreign_keys=[loan_account_id])
    bank_account = relationship("Account", foreign_keys=[bank_account_id])
    journal = relationship("JournalEntry")
    UniqueConstraint("loan_id", "disbursement_no")
 

class LoanType(Base):
    __tablename__ = "loan_types"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(50), nullable=False)
    interest_rate = Column(Numeric(5, 2), nullable=False)
    max_amount = Column(Numeric(14, 2), nullable=False)
    tenure_months = Column(Integer, nullable=False)
    created_at = Column(TIMESTAMP, server_default=func.now())

    loans = relationship("Loan", back_populates="loan_type") 

class LoanPolicy(Base):
    __tablename__ = "loan_policy"

    id = Column(Integer, primary_key=True, index=True)

    min_service_years = Column(Float, nullable=False)
    max_service_years = Column(Float, nullable=False)

    min_membership_months = Column(Integer, nullable=False)

    max_amount = Column(Float, nullable=False)
    max_tenure = Column(Integer, nullable=False)
 

class Loan(Base):
    __tablename__ = "loans"

    id = Column(Integer, primary_key=True, autoincrement=True)
    member_id = Column(Integer, ForeignKey("members.id"), nullable=False)
    loan_type_id = Column(Integer, ForeignKey("loan_types.id"), nullable=False)
    ledger_id = Column(Integer, ForeignKey("ledgers.id"))
    principal_amount = Column(Numeric(14, 2), nullable=False)
    interest_rate = Column(Numeric(5, 2), nullable=False)
    tenure_months = Column(Integer, nullable=False)
    emi_amount = Column(Numeric(12, 2))
    outstanding_principal = Column(Numeric(14,2), default=0)
    outstanding_interest = Column(Numeric(14,2), default=0)
    start_date = Column(Date)
    end_date = Column(Date)
    status = Column(String(20), default="PENDING")
    created_at = Column(TIMESTAMP, server_default=func.now()) 

    loan_type = relationship("LoanType", back_populates="loans")
    member = relationship("Member", back_populates="loans")
    ledger = relationship("Ledger")
    emi_schedules = relationship("EMISchedule", back_populates="loan", cascade="all, delete-orphan")
    payments = relationship("LoanPayment", back_populates="loan", cascade="all, delete-orphan")
    disbursements = relationship(
        "LoanDisbursement",
        back_populates="loan",
        cascade="all, delete-orphan"
    )

class LoanGuarantor(Base):
    __tablename__ = "loan_guarantors"

    id = Column(Integer, primary_key=True)
    loan_id = Column(Integer, ForeignKey("loans.id"))
    guarantor_member_id = Column(Integer, ForeignKey("members.id"))

    created_at = Column(TIMESTAMP, server_default=func.now())
 

class Role(Base):
    __tablename__ = "roles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    role_name = Column(String(50), nullable=False, unique=True)
    description = Column(Text)
    created_at = Column(TIMESTAMP, server_default=func.now())

    users = relationship("User", back_populates="role")
