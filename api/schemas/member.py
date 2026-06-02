from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import date 

class ThriftConfigSchema(BaseModel):
    thrift_amount: float
    effective_from: Optional[date] = None
    status: Optional[str] = "ACTIVE"
    model_config = ConfigDict(from_attributes=True)

class MemberBase(BaseModel):
    full_name: str
    phone: Optional[str] = None 
    model_config = ConfigDict(from_attributes=True)

class AddressSchema(BaseModel):
    address1: Optional[str] = None
    address2: Optional[str] = None
    address3: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    pincode: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)


class NomineeSchema(BaseModel):
    nominee: Optional[str] = None
    nominee_address1: Optional[str] = None
    relation_ship: Optional[str] = None
    nominee_age: Optional[int] = None
    model_config = ConfigDict(from_attributes=True)


class BankSchema(BaseModel):
    bank_name: Optional[str] = None
    branch_name: Optional[str] = None
    ifsc_code: Optional[str] = None
    account_no: Optional[str] = None
    neft_approve: Optional[bool] = False
    model_config = ConfigDict(from_attributes=True)

class BranchSchema(BaseModel):
    id: int
    name: str
    model_config = ConfigDict(from_attributes=True)

class EmploymentSchema(BaseModel):
    appointment_date: Optional[date] = None
    confirmation_date: Optional[date] = None
    salary_amount: Optional[float] = None
    designation: Optional[str] = None
    department: Optional[str] = None
    location: Optional[str] = None
    unit: Optional[BranchSchema] = None   # 👈 nested schema
    region: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)

class MemberCreate(BaseModel):
    member_no: str
    member_name: str

    admission_date: Optional[date] = None
    staff_no: Optional[str] = None

    father_spouse_name: Optional[str] = None
    dob: Optional[date] = None
    sex: Optional[str] = None

    phone_no: Optional[str] = None
    mobile: Optional[str] = None
    email: Optional[str] = None

    pan_no: Optional[str] = None
    aadhar_no: Optional[str] = None

    address: Optional[AddressSchema] = None
    nominee: Optional[NomineeSchema] = None
    bank: Optional[BankSchema] = None
    employment: Optional[EmploymentSchema] = None
    thrift_config: Optional[ThriftConfigSchema] = None
    model_config = ConfigDict(from_attributes=True)

class MemberResponse(BaseModel):
    id: int
    member_no: str
    member_name: str

    admission_date: Optional[date] = None
    staff_no: Optional[str] = None

    father_spouse_name: Optional[str] = None
    dob: Optional[date] = None
    sex: Optional[str] = None

    phone_no: Optional[str] = None
    mobile: Optional[str] = None
    email: Optional[str] = None

    pan_no: Optional[str] = None
    aadhar_no: Optional[str] = None
    status: Optional[str] = None

    address: Optional[AddressSchema] = None
    nominee: Optional[NomineeSchema] = None
    bank: Optional[BankSchema] = None
    employment: Optional[EmploymentSchema] = None
    thrift_config: Optional[ThriftConfigSchema] = None

    model_config = ConfigDict(from_attributes=True)

from typing import List, Optional

class UploadError(BaseModel):
    row: int
    member_no: Optional[str]
    error: str
    model_config = ConfigDict(from_attributes=True)

class UploadMemberCountResponse(BaseModel):
    total_records: int
    successful_records: int
    failed_records: int
    errors: List[UploadError] = [] 
    model_config = ConfigDict(from_attributes=True)