# routers/member_import_router.py

from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from datetime import datetime
import pandas as pd
import io

from api.core.database import get_db
from api.models.member import OldMemberImport
from api.models.member import (
    Member,
    MemberAddress,
    MemberNominee,
    MemberBank,
    MemberEmployment,
    EmployeeThriftConfig,
)

router = APIRouter(
    prefix="/member-import",
    tags=["Member Import"]
) 


# =========================================================
# EXCEL → RAW IMPORT TABLE
# =========================================================

@router.post("/upload-xlsx")
async def upload_member_excel(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):

    try:

        if not file.filename.endswith(".xlsx"):
            raise HTTPException(
                status_code=400,
                detail="Only .xlsx files allowed"
            )

        contents = await file.read()

        df = pd.read_excel(
            io.BytesIO(contents),
            dtype=str
        )

        df = df.fillna("")

        inserted = 0

        for _, row in df.iterrows():

            existing = db.query(OldMemberImport).filter(
                OldMemberImport.ADMN_NO == row.get("ADMN_NO")
            ).first()

            if existing:
                continue

            obj = OldMemberImport(

                ADMN_NO=row.get("ADMN_NO"),
                FNAME=row.get("FNAME"),

                PDO_UNIT=row.get("PDO_UNIT"),
                PDO_REGN=row.get("PDO_REGN"),

                DOB=row.get("DOB"),
                ADMN_DT=row.get("ADMN_DT"),
                WDATE=row.get("WDATE"),

                THRIFT=row.get("THRIFT") or 0,
                DRAS=row.get("DRAS") or 0,

                DOJ=row.get("DOJ"),

                DEM_REC=row.get("DEM_REC"),

                NNAME=row.get("NNAME"),
                RELATION=row.get("RELATION"),
                NAGE=row.get("NAGE") or 0,

                SAL=row.get("SAL") or 0,

                ADD1=row.get("ADD1"),
                ADD2=row.get("ADD2"),
                ADD3=row.get("ADD3"),

                PHONE=row.get("PHONE"),
                MAIL=row.get("MAIL"),

                DESIG=row.get("DESIG"),
                DEPT=row.get("DEPT"),

                PADMN_NO=row.get("PADMN_NO"),

                Sex=row.get("Sex"),

                RetiredOffice=row.get("RetiredOffice"),
                Ret_Date=row.get("Ret_Date"),
                Ret_AdmnNo=row.get("Ret_AdmnNo"),

                share=row.get("share") or 0,

                td=row.get("td") or 0,
                ol=row.get("ol") or 0,
                cl=row.get("cl") or 0,
                tl=row.get("tl") or 0,
                el=row.get("el") or 0,
                ml=row.get("ml") or 0,

                RD=row.get("RD") or 0,

                Close_Dt=row.get("Close_Dt"),
                WDate1=row.get("WDate1"),

                Demand=row.get("Demand"),

                PSIX=row.get("PSIX"),
                OLD_PDO=row.get("OLD_PDO"),

                PDOCNG_DT=row.get("PDOCNG_DT"),

                accno=row.get("accno"),

                CL_DT=row.get("CL_DT"),

                BANK=row.get("BANK"),
                BRANCH=row.get("BRANCH"),

                GIC=row.get("GIC"),

                NAME=row.get("NAME"),

                MOBILE=row.get("MOBILE"),

                PSNO=row.get("PSNO"),

                CLRMK=row.get("CLRMK"),

                ADDR4=row.get("ADDR4"),

                NADD1=row.get("NADD1"),
                NADD=row.get("NADD"),

                CONFDATE=row.get("CONFDATE"),

                DEMREASON=row.get("DEMREASON"),

                TCFBAL=row.get("TCFBAL") or 0,

                PANNO=row.get("PANNO"),

                BANKNM=row.get("BANKNM"),
                BRNAME=row.get("BRNAME"),

                ACNO=row.get("ACNO"),

                IFSCODE=row.get("IFSCODE"),

                LOCATION=row.get("LOCATION"),

                GISNO=row.get("GISNO"),
            )

            db.add(obj)
            inserted += 1

        db.commit()

        return {
            "message": "Excel imported successfully",
            "rows_inserted": inserted
        }

    except Exception as e:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )
 

def parse_date(value):

    if not value:
        return None

    value = str(value).strip()

    if value == "":
        return None

    formats = [
        "%d-%b-%y",
        "%d-%b-%Y",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d",
        "%d/%m/%Y",
        "%dd/%mmm/%Y",
    ]

    for fmt in formats:
        try:
            return datetime.strptime(value, fmt).date()
        except:
            pass

    return None


# =========================================================
# SAFE FLOAT
# =========================================================

def safe_float(value):

    try:
        if value is None:
            return 0

        value = str(value).strip()

        if value == "":
            return 0

        return float(value)

    except:
        return 0


# =========================================================
# MEMBER MIGRATION
# =========================================================

@router.post("/migrate-members")
def migrate_members(
    db: Session = Depends(get_db)
):

    try:

        old_members = db.query(OldMemberImport).all()

        inserted = 0
        updated = 0

        for old in old_members:

            # =====================================================
            # MEMBER CHECK
            # =====================================================

            existing_member = db.query(Member).filter(
                Member.member_no == old.ADMN_NO
            ).first()

            is_update = existing_member is not None

            # =====================================================
            # GENDER
            # =====================================================

            gender = None

            if old.Sex:

                if old.Sex.upper() == "M":
                    gender = "MALE"

                elif old.Sex.upper() == "F":
                    gender = "FEMALE"

            # =====================================================
            # STATUS
            # =====================================================

            status = "APPROVED"

            if old.CLRMK:

                remarks = old.CLRMK.upper()

                if "EXPIRED" in remarks:
                    status = "EXPIRED"

                elif "RESIGNED" in remarks:
                    status = "RESIGNED"

                elif "CLOSED" in remarks:
                    status = "CLOSED"

            # =====================================================
            # MEMBER UPSERT
            # =====================================================

            if is_update:
                member = existing_member
            else:
                member = Member()

            member.member_no = old.ADMN_NO
            member.member_name = old.NAME
            member.admission_date = parse_date(old.ADMN_DT)

            member.staff_no = old.PSNO

            member.father_spouse_name = old.FNAME

            member.dob = parse_date(old.DOB)

            member.sex = gender

            member.phone_no = old.PHONE
            member.mobile = old.MOBILE

            member.email = old.ADDR4

            member.pan_no = old.PANNO

            member.previous_member_no = old.PADMN_NO

            member.account_closing_on = parse_date(old.Close_Dt)

            member.status = status

            if not is_update:
                db.add(member)
                db.flush()

            # =====================================================
            # ADDRESS UPSERT
            # =====================================================

            address = db.query(MemberAddress).filter(
                MemberAddress.member_id == member.id
            ).first()

            if not address:

                address = MemberAddress(
                    member_id=member.id
                )

            address.address1 = old.ADD1
            address.address2 = old.ADD2
            address.address3 = old.ADD3

            address.city = ""
            address.state = ""
            address.pincode = ""

            db.add(address)

            # =====================================================
            # NOMINEE UPSERT
            # =====================================================

            nominee = db.query(MemberNominee).filter(
                MemberNominee.member_id == member.id
            ).first()

            if not nominee:

                nominee = MemberNominee(
                    member_id=member.id
                )

            nominee.nominee = old.NNAME

            nominee.nominee_address1 = old.NADD1

            nominee.relation_ship = old.RELATION

            nominee.nominee_age = int(
                safe_float(old.NAGE)
            )

            db.add(nominee)

            # =====================================================
            # BANK UPSERT
            # =====================================================

            bank = db.query(MemberBank).filter(
                MemberBank.member_id == member.id
            ).first()

            if not bank:

                bank = MemberBank(
                    member_id=member.id
                )

            bank.bank_name = old.BANKNM
            bank.branch_name = old.BRNAME

            bank.ifsc_code = old.IFSCODE

            bank.account_no = old.ACNO

            bank.neft_approve = True

            db.add(bank)

            # =====================================================
            # EMPLOYMENT UPSERT
            # =====================================================

            employment = db.query(MemberEmployment).filter(
                MemberEmployment.member_id == member.id
            ).first()

            if not employment:

                employment = MemberEmployment(
                    member_id=member.id
                )

            employment.email = old.MAIL

            employment.appointment_date = parse_date(old.DOJ)

            employment.confirmation_date = parse_date(old.CONFDATE)

            employment.salary_amount = safe_float(old.SAL)

            employment.designation = old.DESIG

            employment.department = old.DEPT

            employment.location = old.LOCATION

            employment.region = old.PDO_REGN
            #employment.unit = int(old.PDO_UNIT) if old.PDO_UNIT else None
            employment.unit_id = int(old.PDO_UNIT) if old.PDO_UNIT else None

            db.add(employment)
            print("Employment added/updated for member:", member.member_no)

            # =====================================================
            # THRIFT UPSERT
            # =====================================================

            thrift_amount = safe_float(old.THRIFT)

            thrift = db.query(EmployeeThriftConfig).filter(
                EmployeeThriftConfig.member_id == member.id
            ).first()

            if thrift_amount > 0:

                effective_date = (
                    parse_date(old.ADMN_DT)
                    or parse_date(old.DOJ)
                    or parse_date(old.CONFDATE)
                    or datetime.today().date()
                )

                if not thrift:

                    thrift = EmployeeThriftConfig(
                        member_id=member.id
                    )

                thrift.thrift_amount = thrift_amount

                thrift.effective_from = effective_date

                thrift.status = "ACTIVE"

                db.add(thrift)

            # =====================================================
            # COUNTERS
            # =====================================================

            if is_update:
                updated += 1
            else:
                inserted += 1

        # =====================================================
        # COMMIT
        # =====================================================

        db.commit()

        return {
            "message": "Migration completed successfully",
            "inserted_members": inserted,
            "updated_members": updated,
            "total_processed": inserted + updated
        }

    except SQLAlchemyError as e:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

    except Exception as e:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )


@router.post("/migrate/step1-members")
def migrate_step1_members(db: Session = Depends(get_db)):
    try:
        old_members = db.query(OldMemberImport).all()
        inserted, updated, batch = 0, 0, 0

        for old in old_members:
            member = db.query(Member).filter(Member.member_no == old.ADMN_NO).first()
            is_update = member is not None
            if not is_update: member = Member()

            # Map Basic Fields
            member.member_no = old.ADMN_NO
            member.member_name = old.NAME
            member.admission_date = parse_date(old.ADMN_DT)
            member.staff_no = old.PSNO
            member.father_spouse_name = old.FNAME
            member.dob = parse_date(old.DOB)
            member.sex = "MALE" if old.Sex and old.Sex.upper() == "M" else "FEMALE" if old.Sex and old.Sex.upper() == "F" else None
            member.phone_no, member.mobile, member.email = old.PHONE, old.MOBILE, old.ADDR4
            member.pan_no, member.previous_member_no = old.PANNO, old.PADMN_NO
            member.account_closing_on = parse_date(old.Close_Dt)
            
            # Status Mapping
            member.status = "APPROVED"
            if old.CLRMK:
                rmk = old.CLRMK.upper()
                member.status = "EXPIRED" if "EXPIRED" in rmk else "RESIGNED" if "RESIGNED" in rmk else "CLOSED" if "CLOSED" in rmk else "APPROVED"

            if not is_update: db.add(member)
            
            if is_update: updated += 1
            else: inserted += 1

            batch += 1
            if batch >= 200:
                db.commit()
                batch = 0

        db.commit()
        return {"status": "Members Migrated", "inserted": inserted, "updated": updated}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    
@router.post("/migrate/step2-addresses")
def migrate_step2_addresses(db: Session = Depends(get_db)):
    try:
        old_data = db.query(OldMemberImport).all()
        processed, batch = 0, 0

        for old in old_data:
            # 1. Look up the newly created live member id using the ADMN_NO index
            member = db.query(Member).filter(Member.member_no == old.ADMN_NO).first()
            if not member: continue  # Skip dirty records without an identity shell

            address = db.query(MemberAddress).filter(MemberAddress.member_id == member.id).first()
            if not address: address = MemberAddress(member_id=member.id)

            address.address1, address.address2, address.address3 = old.ADD1, old.ADD2, old.ADD3
            address.city, address.state, address.pincode = "", "", ""
            
            db.add(address)
            processed += 1
            batch += 1
            if batch >= 200:
                db.commit()
                batch = 0

        db.commit()
        return {"status": "Addresses Completed", "total_records": processed}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    
@router.post("/migrate/step3-banks")
def migrate_step3_banks(db: Session = Depends(get_db)):
    try:
        old_data = db.query(OldMemberImport).all()
        processed, batch = 0, 0

        for old in old_data:
            member = db.query(Member).filter(Member.member_no == old.ADMN_NO).first()
            if not member: continue

            bank = db.query(MemberBank).filter(MemberBank.member_id == member.id).first()
            if not bank: bank = MemberBank(member_id=member.id)

            bank.bank_name, bank.branch_name = old.BANKNM, old.BRNAME
            bank.ifsc_code, bank.account_no, bank.neft_approve = old.IFSCODE, old.ACNO, True

            db.add(bank)
            processed += 1
            batch += 1
            if batch >= 200:
                db.commit()
                batch = 0

        db.commit()
        return {"status": "Bank Data Completed", "total_records": processed}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    
@router.post("/migrate/step4-employment")
def migrate_step4_employment(db: Session = Depends(get_db)):
    try:
        old_data = db.query(OldMemberImport).all()
        processed, batch = 0, 0

        for old in old_data:
            member = db.query(Member).filter(Member.member_no == old.ADMN_NO).first()
            if not member: continue

            employment = db.query(MemberEmployment).filter(MemberEmployment.member_id == member.id).first()
            if not employment: employment = MemberEmployment(member_id=member.id)

            employment.email = old.ADDR4
            employment.appointment_date = parse_date(old.DOJ)
            employment.confirmation_date = parse_date(old.CONFDATE)
            employment.salary_amount = safe_float(old.SAL)
            employment.designation, employment.department, employment.location, employment.region = old.DESIG, old.DEPT, old.LOCATION, old.PDO_REGN
            
            # Clean validation safety check for matching integer foreign keys
            employment.unit_id = int(old.PDO_UNIT) if old.PDO_UNIT and str(old.PDO_UNIT).isdigit() else None

            db.add(employment)
            processed += 1
            batch += 1
            if batch >= 200:
                db.commit()
                batch = 0

        db.commit()
        return {"status": "Employment Tracking Completed", "total_records": processed}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    
@router.post("/migrate/step5-nominees")
def migrate_step5_nominees(db: Session = Depends(get_db)):
    try:
        old_data = db.query(OldMemberImport).all()
        processed, batch = 0, 0

        for old in old_data:
            # Look up live member id using ADMN_NO index
            member = db.query(Member).filter(Member.member_no == old.ADMN_NO).first()
            if not member: 
                continue  # Skip records that don't match an existing member shell

            nominee = db.query(MemberNominee).filter(MemberNominee.member_id == member.id).first()
            if not nominee: 
                nominee = MemberNominee(member_id=member.id)

            nominee.nominee = old.NNAME
            nominee.nominee_address1 = old.NADD1
            nominee.relation_ship = old.RELATION
            
            # Safe parsing for integer age values
            nominee.nominee_age = int(safe_float(old.NAGE)) if old.NAGE else 0

            db.add(nominee)
            processed += 1
            batch += 1
            if batch >= 200:
                db.commit()
                batch = 0

        db.commit()
        return {"status": "Nominees Completed", "total_records": processed}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    
@router.post("/migrate/step6-thrift")
def migrate_step6_thrift(db: Session = Depends(get_db)):
    try:
        old_data = db.query(OldMemberImport).all()
        processed, batch = 0, 0

        for old in old_data:
            thrift_amount = safe_float(old.THRIFT)
            if thrift_amount <= 0:
                continue # Skip configuration setup if monthly thrift amount is zero

            member = db.query(Member).filter(Member.member_no == old.ADMN_NO).first()
            if not member: 
                continue

            thrift = db.query(EmployeeThriftConfig).filter(EmployeeThriftConfig.member_id == member.id).first()
            if not thrift: 
                thrift = EmployeeThriftConfig(member_id=member.id)

            # Date fallback cascade logic matching your initial requirements
            effective_date = (
                parse_date(old.ADMN_DT)
                or parse_date(old.DOJ)
                or parse_date(old.CONFDATE)
                or datetime.today().date()
            )

            thrift.thrift_amount = thrift_amount
            thrift.effective_from = effective_date
            thrift.status = "ACTIVE"

            db.add(thrift)
            processed += 1
            batch += 1
            if batch >= 200:
                db.commit()
                batch = 0

        db.commit()
        return {"status": "Thrift Recovery Configurations Active", "total_records": processed}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))