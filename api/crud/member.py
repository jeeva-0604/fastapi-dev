from sqlalchemy.orm import Session
from api.models.account import Ledger
from api.models.member import EmployeeThriftConfig, Member, MemberAddress, MemberBank, MemberEmployment, MemberNominee
from api.schemas.member import EmploymentSchema, MemberCreate, MemberResponse
import random
from sqlalchemy.orm import joinedload

def generate_member_code():
    return f"M{random.randint(1000,9999)}" 


def create_member(db: Session, data):

    existing = db.query(Member).filter(
        Member.member_no == data.member_no
    ).first()

    if existing:
        raise ValueError("Member number already exists")

    # ✅ Create Ledger FIRST
    ledger = Ledger(
        name=data.member_name,
        code=f"M-{data.member_no}",   # unique code
        group="SUNDRY_DEBTORS"       # or MEMBER_GROUP
    )
    db.add(ledger)
    db.flush()  # get ledger.id

    member = Member(
        member_no=data.member_no,
        member_name=data.member_name,
        ledger_id=ledger.id,
        admission_date=data.admission_date,
        staff_no=data.staff_no,
        father_spouse_name=data.father_spouse_name,
        dob=data.dob,
        sex=data.sex,
        phone_no=data.phone_no,
        mobile=data.mobile,
        email=data.email,
        pan_no=data.pan_no,
        aadhar_no=data.aadhar_no
    )
    db.add(member)
    db.commit()
    db.refresh(member)

    # Address
    if data.address:
        addr = MemberAddress(member_id=member.id, **data.address.dict())
        db.add(addr)

    # Nominee
    if data.nominee:
        nom = MemberNominee(member_id=member.id, **data.nominee.dict())
        db.add(nom)

    # Bank
    if data.bank:
        bank = MemberBank(member_id=member.id, **data.bank.dict())
        db.add(bank)

    # Employment
    if data.employment:
        emp = MemberEmployment(member_id=member.id, **data.employment.dict())
        db.add(emp)

    # ✅ ADD THRIFT CONFIGURATION
    # This ensures the member has a starting thrift amount for Demand Generation
    if hasattr(data, 'thrift_config') and data.thrift_config:
        thrift = EmployeeThriftConfig(
            member_id=member.id,
            thrift_amount=data.thrift_config.thrift_amount,
            effective_from=data.thrift_config.effective_from or member.admission_date,
            status="ACTIVE"
        )
        db.add(thrift)

    db.commit()

    return member


def get_members(db: Session):
    return db.query(Member).order_by(Member.member_no.asc()).all() 

def get_first_member(db: Session):
    member = db.query(Member)\
        .order_by(Member.member_no.asc())\
        .first()

    return MemberResponse.model_validate(member).model_dump()

def get_last_member(db: Session):
    member = db.query(Member)\
        .order_by(Member.member_no.desc())\
        .first()

    return MemberResponse.model_validate(member).model_dump()

def get_next_member(db: Session, member_id: str):
    member = db.query(Member)\
        .filter(Member.member_no > member_id)\
        .order_by(Member.member_no.asc())\
        .first()

    return MemberResponse.model_validate(member).model_dump()

def get_previous_member(db: Session, member_id: str):
    member = db.query(Member)\
        .filter(Member.member_no < member_id)\
        .order_by(Member.member_no.desc())\
        .first()

    return MemberResponse.model_validate(member).model_dump()

def get_members_search(
    db: Session,
    search: str = "",
    page: int = 1,
    size: int = 20
):

    query = db.query(Member).options(
        joinedload(Member.address),
        joinedload(Member.nominee),
        joinedload(Member.bank),
        joinedload(Member.employment).joinedload(MemberEmployment.unit),
        joinedload(Member.thrift_config)
    )

    # ============================================
    # SEARCH FILTER
    # ============================================

    if search:

        query = query.filter(
            Member.member_name.ilike(f"%{search}%") |
            Member.member_no.ilike(f"%{search}%") |
            Member.mobile.ilike(f"%{search}%")
        )

    # ============================================
    # TOTAL COUNT
    # ============================================

    total = query.count()

    # ============================================
    # PAGINATION
    # ============================================

    offset = (page - 1) * size

    members = (
        query
        .order_by(Member.member_no.asc())
        .offset(offset)
        .limit(size)
        .all()
    )

    # ============================================
    # RESPONSE
    # ============================================

    return {
        "page": page,
        "size": size,
        "total": total,
        "total_pages": (
            (total + size - 1) // size
        ),
        "items": [
            MemberResponse.model_validate(m).model_dump()
            for m in members
        ]
    }


def get_member(db: Session, member_id: int):
    return db.query(Member).filter(Member.id == member_id).first()

def update_member(db, member_id, data):

    # Convert Pydantic → dict
    if not isinstance(data, dict):
        data = data.dict(exclude_unset=True)

    member = db.query(Member).filter(Member.id == member_id).first()

    if not member:
        return None

    # -------- MAIN --------
    main_fields = [
        "member_no", "member_name", "mobile", "email",
        "pan_no", "aadhar_no", "staff_no",
        "father_spouse_name", "phone_no", "sex",
        "dob", "admission_date"
    ]

    for field in main_fields:
        if field in data:
            setattr(member, field, data[field])

    # -------- ADDRESS --------
    if "address" in data:
        if member.address:
            for key, val in data["address"].items():
                setattr(member.address, key, val)
        else:
            member.address = MemberAddress(member_id=member.id, **data["address"])

    # -------- NOMINEE --------
    if "nominee" in data:
        if member.nominee:
            for key, val in data["nominee"].items():
                setattr(member.nominee, key, val)
        else:
            member.nominee = MemberNominee(member_id=member.id, **data["nominee"])

    # -------- BANK --------
    if "bank" in data:
        if member.bank:
            for key, val in data["bank"].items():
                setattr(member.bank, key, val)
        else:
            member.bank = MemberBank(member_id=member.id, **data["bank"])

    # -------- EMPLOYMENT --------
    if "employment" in data:
        if member.employment:
            for key, val in data["employment"].items():
                setattr(member.employment, key, val)
        else:
            member.employment = MemberEmployment(member_id=member.id, **data["employment"])

    # ✅ -------- THRIFT CONFIG (Change Subscription Logic) --------
    if "thrift_config" in data:
        new_val = data["thrift_config"].get("thrift_amount")
        
        # If the member already has a config, handle the transition
        if member.thrift_config:
            # Check if the amount is actually changing
            if member.thrift_config.thrift_amount != new_val:
                # Option A: Update existing (Simple)
                member.thrift_config.thrift_amount = new_val
                member.thrift_config.effective_from = data["thrift_config"].get("effective_from", member.thrift_config.effective_from)
                
                # Option B: Audit Trail (Better for Society)
                # Mark old as INACTIVE and create a new record
                # member.thrift_config.status = "INACTIVE"
                # db.add(EmployeeThriftConfig(member_id=member.id, thrift_amount=new_val, status="ACTIVE", ...))
        else:
            # Create first-time config if it didn't exist
            member.thrift_config = EmployeeThriftConfig(
                member_id=member.id, 
                **data["thrift_config"], 
                status="ACTIVE"
            )

    db.commit()
    db.refresh(member)

    return member


import csv
from io import StringIO
import chardet
import pandas as pd

def bulk_upload_members(db, file):
    raw_data = file.file.read()
    result = chardet.detect(raw_data)
    encoding = result['encoding'] or 'utf-8'

    # reset pointer
    file.file.seek(0)

    df = pd.read_csv(file.file, encoding=encoding, on_bad_lines="skip")

    created, errors = [], []

    for i, row in df.iterrows():
        try:
            data = {
                "member_no": row["member_no"],
                "member_name": row["member_name"],
                "mobile": row["mobile"],
                "email": row["email"],
                "pan_no": row["pan_no"],
                "aadhar_no": row["aadhar_no"],
                "staff_no": row["staff_no"],
                "father_spouse_name": row["father_spouse_name"],
                "phone_no": row["phone_no"],
                "sex": row["sex"],
                "dob": row["dob"],
                "admission_date": row["admission_date"],

                "address": {
                    "address1": row["address1"],
                    "address2": row["address2"],
                    "address3": row["address3"],
                    "city": row["city"],
                    "state": row["state"],
                    "pincode": row["pincode"],
                },

                "nominee": {
                    "nominee": row["nominee"],
                    "relation_ship": row["relation_ship"],
                    "nominee_address1": row["nominee_address1"],
                    "nominee_age": int(row["nominee_age"]) if row["nominee_age"] else None
                },

                "bank": {
                    "bank_name": row["bank_name"],
                    "branch_name": row["branch_name"],
                    "account_no": row["account_no"],
                    "ifsc_code": row["ifsc_code"],
                    "neft_approve": row["neft_approve"].lower() == "true"
                },

                "employment": {
                    "salary_amount": float(row["salary_amount"] or 0),
                    "designation": row["designation"],
                    "appointment_date": row["appointment_date"],
                    "confirmation_date": row["confirmation_date"],
                    "department": row["department"],
                    "location": row["location"],
                    "unit": row["unit"],
                    "region": row["region"],
                },

                "thrift_config": {
                    "thrift_amount": float(row["thrift_amount"] or 0),
                    "effective_from": row["admission_date"],
                }
            }

            member_obj = MemberCreate(**data)

            create_member(db, member_obj)

            created.append(row["member_no"])

        except Exception as e:
            errors.append({
                "row": i,
                "member_no": row.get("member_no"),
                "error": str(e)
            })

    return {
        "total_records": len(created) + len(errors),
        "successful_records": len(created),
        "failed_records": len(errors),
        "errors": errors
    }