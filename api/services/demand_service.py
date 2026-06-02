from datetime import datetime
from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import func
from api.models.member import Member, MemberEmployment, EmployeeThriftConfig
from api.models.account import Account, Branch, Loan, EMISchedule
from api.models.demand import DemandMaster, DemandDetail  
from sqlalchemy import extract  
from sqlalchemy.orm import joinedload 
from sqlalchemy import or_ 
from typing import Dict

def generate_monthly_demand(db: Session, target_date: datetime, user_id: int, unit_id: int):

    active_members = db.query(Member).options(
        joinedload(Member.employment)
    ).join(MemberEmployment).filter(
        Member.status == "APPROVED",
        MemberEmployment.unit_id == unit_id
    ).all()

    if not active_members:
        return {
            "status": "FAILED", 
            "demand_id": 0,
            "total_members": 0
        }

    demand_master = DemandMaster(
        demand_date=target_date,
        created_by=user_id,
        status="GENERATED",
        unit_id=unit_id
    )
    db.add(demand_master)
    db.flush()

    for member in active_members:

        # THRIFT
        thrift_val = 0
        thrift_record = db.query(EmployeeThriftConfig).filter(
            EmployeeThriftConfig.member_id == member.id,
            EmployeeThriftConfig.status == "ACTIVE"
        ).first()

        if thrift_record:
            thrift_val = thrift_record.thrift_amount

        # EMI
        active_emi = db.query(EMISchedule).join(Loan).filter(
            Loan.member_id == member.id,
            extract('month', EMISchedule.due_date) == target_date.month,
            extract('year', EMISchedule.due_date) == target_date.year,
            EMISchedule.status == "UNPAID"
        ).first()

        principal = active_emi.principal if active_emi else 0
        interest = active_emi.interest if active_emi else 0
        penalty = getattr(active_emi, "penalty", 0)
        loan_total = (principal + interest + penalty)

        # FUTURE COMPONENTS
        share_val = 0
        insurance_val = 0

        total_due = loan_total + thrift_val + share_val + insurance_val

        detail = DemandDetail(
            demand_id=demand_master.id,
            member_id=member.id,

            loan_id=active_emi.loan_id if active_emi else None,
            schedule_id=active_emi.id if active_emi else None,

            principal=principal,
            interest=interest,
            penalty=penalty,

            thrift_amount=thrift_val,
            share_amount=share_val,
            insurance_amount=insurance_val,

            total_demand=total_due,
            balance=total_due,
            paid_amount=0,
            status="UNPAID"
        )

        db.add(detail)

    db.commit()

    return {
        "status": "SUCCESS",
        "demand_id": demand_master.id,
        "total_members": len(active_members)
    }


def get_pending_demand_for_collection(db: Session, unit_id: int):
    print(f"Fetching pending demand for unit_id: {unit_id}")
    data = db.query(DemandDetail).options(
        joinedload(DemandDetail.member),
        joinedload(DemandDetail.emi_schedule),
        joinedload(DemandDetail.loan)
    ).join(DemandMaster).filter(

        DemandMaster.unit_id == unit_id,
        DemandMaster.status == "GENERATED",

        DemandDetail.balance > 0,
        DemandDetail.status.in_(["UNPAID", "PARTIAL"])

    ).all()

    result = []

    for d in data:
        result.append({
            "member_id": d.member_id,
            "member_name": d.member.member_name,

            "demand_detail_id": d.id,

            "loan_id": d.loan_id,
            "schedule_id": d.schedule_id,

            "thrift_amount": float(d.thrift_amount or 0),
            "principal": float(d.principal or 0),
            "interest": float(d.interest or 0),
            "penalty": float(d.penalty or 0),

            "total_demand": float(d.total_demand),
            "paid_amount": float(d.paid_amount),
            "balance": float(d.balance),

            "status": d.status
        })

    return result

def get_demand_unit_report(db: Session, unit_name: Optional[str] = None):
    # 1. Start the query with necessary joins
    query = db.query(DemandDetail).join(Member).join(MemberEmployment)
    
    # 2. Only filter if unit_name is provided AND it is not "All" or "all_units"
    if unit_name and unit_name not in ["All", "all_units"]:
        query = query.join(MemberEmployment.unit).filter(Branch.name == unit_name)

    results = []
    # 3. Use .all() on the filtered query
    for detail in query.all():
        results.append({
            "member_no": detail.member.member_no,
            "member_name": detail.member.member_name,
            "loan_emi": float(detail.principal + detail.interest),
            "thrift_amount": float(detail.thrift_amount),
            "total_demand": float(detail.total_demand),
            "status": detail.status,
            "id": detail.id
        })
    return results


def get_demand_report(db: Session, demand: Optional[int] = None):
    query = db.query(DemandDetail).join(Member).join(Account)

    if demand is not None:
        query = query.filter(DemandDetail.demand_id == demand)

    report_data = []
    for detail in query.all():
        report_data.append({
            "member_name": detail.member.name,
            "unit_number": detail.member.account.unit_number,
            "total_demand": detail.total_demand,
            "paid_amount": detail.paid_amount,
            "balance": detail.balance,
            "status": detail.status
        })

    return report_data

def get_member_full_demand_breakup(db: Session, member_id: int) -> Dict:

    demands = db.query(DemandDetail).options(
        joinedload(DemandDetail.master_record),
        joinedload(DemandDetail.emi_schedule),
        joinedload(DemandDetail.loan)
    ).filter(
        DemandDetail.member_id == member_id,
        DemandDetail.balance > 0,
        DemandDetail.status.in_(["UNPAID", "PARTIAL"])
    ).all()

    if not demands:
        return {
            "member_id": member_id,
            "total_due": 0,
            "current": [],
            "arrears": []
        }

    current = []
    arrears = []

    total_due = 0

    for d in demands:

        row = {
            "demand_detail_id": d.id,
            "demand_date": d.master_record.demand_date,

            "loan_id": d.loan_id,
            "schedule_id": d.schedule_id,

            "principal": float(d.principal or 0),
            "interest": float(d.interest or 0),
            "penalty": float(d.penalty or 0),

            "thrift_amount": float(d.thrift_amount or 0),
            "share_amount": float(d.share_amount or 0),
            "insurance_amount": float(d.insurance_amount or 0),

            "total_demand": float(d.total_demand),
            "paid_amount": float(d.paid_amount),
            "balance": float(d.balance),

            "status": d.status
        }

        total_due += d.balance
 
        if d.is_arrears:
            arrears.append(row)
        else:
            current.append(row)

    return {
        "member_id": member_id,
        "total_due": float(total_due),
        "current": current,
        "arrears": arrears
    }