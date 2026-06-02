from datetime import date

from sqlalchemy import TIMESTAMP, Column, Integer, String, Date, Boolean, Numeric, ForeignKey, Text, UniqueConstraint, func
from api.core.database import Base 
from sqlalchemy.orm import relationship
from sqlalchemy.ext.hybrid import hybrid_property
from datetime import date

class Member(Base):
    __tablename__ = "members"

    id = Column(Integer, primary_key=True, index=True)
    member_no = Column(String, unique=True)
    member_name = Column(String)
    admission_date = Column(Date)
    staff_no = Column(String)

    father_spouse_name = Column(String)
    dob = Column(Date)
    sex = Column(String)

    phone_no = Column(String)
    mobile = Column(String)
    email = Column(String)

    pan_no = Column(String)
    aadhar_no = Column(String)

    previous_member_no = Column(String)
    account_closing_on = Column(Date)
    ledger_id = Column(Integer, ForeignKey("ledgers.id"))
    ledger = relationship("Ledger")
    status = Column(String, default="PENDING")  # PENDING / APPROVED / REJECTED
    
    # ✅ ADD ALL RELATIONSHIPS
    address = relationship("MemberAddress", back_populates="member", uselist=False)
    nominee = relationship("MemberNominee", back_populates="member", uselist=False)
    bank = relationship("MemberBank", back_populates="member", uselist=False)
    employment = relationship("MemberEmployment", back_populates="member", uselist=False)
    thrift_config = relationship("EmployeeThriftConfig", back_populates="member", uselist=False)

    notifications = relationship("Notification", back_populates="member")
    loans = relationship("Loan", back_populates="member")
    demand_details = relationship("DemandDetail", back_populates="member")
    member_ledgers = relationship("MemberLedger", back_populates="member")

    # Inside your Member class:
    @hybrid_property
    def membership_months(self):
        if not self.admission_date:
            return 0
        today = date.today() 
        return (today.year - self.admission_date.year) * 12 + (today.month - self.admission_date.month)
    
class MemberAddress(Base):
    __tablename__ = "member_address"

    id = Column(Integer, primary_key=True)
    member_id = Column(Integer, ForeignKey("members.id"))

    address1 = Column(String)
    address2 = Column(String)
    address3 = Column(String)
    city = Column(String)
    state = Column(String)
    pincode = Column(String)
    member = relationship("Member", back_populates="address")

class MemberNominee(Base):
    __tablename__ = "member_nominee"

    id = Column(Integer, primary_key=True)
    member_id = Column(Integer, ForeignKey("members.id"))

    nominee = Column(String)
    nominee_address1 = Column(String)
    relation_ship = Column(String)
    nominee_age = Column(Integer)

    member = relationship("Member", back_populates="nominee")


class MemberBank(Base):
    __tablename__ = "member_bank"

    id = Column(Integer, primary_key=True)
    member_id = Column(Integer, ForeignKey("members.id"))

    bank_name = Column(String)
    branch_name = Column(String)
    ifsc_code = Column(String)
    account_no = Column(String)
    neft_approve = Column(Boolean, default=False)
    member = relationship("Member", back_populates="bank")


class MemberEmployment(Base):
    __tablename__ = "member_employment"

    id = Column(Integer, primary_key=True)
    member_id = Column(Integer, ForeignKey("members.id"))
    email = Column(String)
    appointment_date = Column(Date)
    confirmation_date = Column(Date)
    salary_amount = Column(Numeric(12,2))

    designation = Column(String)
    department = Column(String)
    location = Column(String)
    region = Column(String)

    unit_id = Column(Integer, ForeignKey("branches.id"))
    unit = relationship("Branch")

    member = relationship("Member", back_populates="employment")

    @hybrid_property
    def service_years(self):
        if not self.appointment_date:
            return 0.0
        
        today = date.today()        
        total_months = (today.year - self.appointment_date.year) * 12 + (today.month - self.appointment_date.month)        
        if today.day < self.appointment_date.day:
            total_months -= 1
            
        return round(total_months / 12.0, 1)

class EmployeeThriftConfig(Base):
    __tablename__ = "member_thrift_config"

    id = Column(Integer, primary_key=True)
    member_id = Column(Integer, ForeignKey("members.id"))    
    thrift_amount = Column(Numeric(12, 2), nullable=False)
    effective_from = Column(Date, nullable=False)
    status = Column(String, default="ACTIVE")
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
    member = relationship("Member", back_populates="thrift_config")
 

class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, autoincrement=True)
    member_id = Column(Integer, ForeignKey("members.id"), nullable=False)
    message = Column(Text, nullable=False)
    type = Column(String(20), nullable=False)   # ALERT / REMINDER / INFO
    status = Column(String(20), default="PENDING")
    created_at = Column(TIMESTAMP, server_default=func.now())

    member = relationship("Member", back_populates="notifications")
 

class SystemConfig(Base):
    __tablename__ = "system_config"

    id = Column(Integer, primary_key=True, autoincrement=True)
    config_key = Column(String(100), nullable=False, unique=True)
    config_value = Column(Text, nullable=False)
    description = Column(Text)
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        UniqueConstraint("config_key", name="system_config_config_key_key"),
    )
 

class OldMemberImport(Base):
    __tablename__ = "old_member_import"

    id = Column(Integer, primary_key=True)

    ADMN_NO = Column(String)
    FNAME = Column(String)

    PDO_UNIT = Column(String)
    PDO_REGN = Column(String)

    DOB = Column(String)
    ADMN_DT = Column(String)
    WDATE = Column(String)

    THRIFT = Column(Numeric(12,2))
    DRAS = Column(Numeric(12,2))

    DOJ = Column(String)

    DEM_REC = Column(String)

    NNAME = Column(String)
    RELATION = Column(String)
    NAGE = Column(Numeric(12,2))
    SAL = Column(Numeric(12,2))

    ADD1 = Column(Text)
    ADD2 = Column(Text)
    ADD3 = Column(Text)

    PHONE = Column(String)
    MAIL = Column(String)

    DESIG = Column(String)
    DEPT = Column(String)

    PADMN_NO = Column(String)

    Sex = Column(String)

    RetiredOffice = Column(String)
    Ret_Date = Column(String)
    Ret_AdmnNo = Column(String)

    share = Column(Numeric(12,2))

    td = Column(Numeric(12,2))
    ol = Column(Numeric(12,2))
    cl = Column(Numeric(12,2))
    tl = Column(Numeric(12,2))
    el = Column(Numeric(12,2))
    ml = Column(Numeric(12,2))

    RD = Column(Numeric(12,2))

    Close_Dt = Column(String)
    WDate1 = Column(String)

    Demand = Column(String)

    PSIX = Column(String)
    OLD_PDO = Column(String)

    PDOCNG_DT = Column(String)

    accno = Column(String)

    CL_DT = Column(String)

    BANK = Column(String)
    BRANCH = Column(String)

    GIC = Column(String)

    NAME = Column(String)

    MOBILE = Column(String)

    PSNO = Column(String)

    CLRMK = Column(String)

    ADDR4 = Column(Text)

    NADD1 = Column(Text)
    NADD = Column(Text)

    CONFDATE = Column(String)

    DEMREASON = Column(String)

    TCFBAL = Column(Numeric(12,2))

    PANNO = Column(String)

    BANKNM = Column(String)
    BRNAME = Column(String)

    ACNO = Column(String)

    IFSCODE = Column(String)

    LOCATION = Column(String)

    GISNO = Column(String)