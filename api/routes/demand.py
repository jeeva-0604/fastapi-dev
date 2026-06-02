from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from api.core.database import get_db
from api.schemas.demand import DemandCreate, DemandGenerationResponse
from api.models.account import Account
from api.schemas.member import MemberCreate, MemberResponse
from api.crud import member as member_crud
from api.models.member import Notification, SystemConfig
from api.crud.account import log_audit
from api.services.approval_service import approve_member
from api.services import demand_service

router = APIRouter()

# ✅ Create Demand
@router.post("/generate", response_model=DemandGenerationResponse)
def create_demand(demand: DemandCreate, db: Session = Depends(get_db)):
    return demand_service.generate_monthly_demand(db, demand.target_date, demand.user_id, demand.unit_id)
 
@router.get("/pending")
def get_pending_demand(unit_id: int, db: Session = Depends(get_db)):
    return demand_service.get_pending_demand_for_collection(db, unit_id)


@router.get("/{unit}/units")
def get_demand_unit_report(unit: Optional[str] = None, db: Session = Depends(get_db)):
    return demand_service.get_demand_unit_report(db, unit)
    
@router.get("/{demand}/details")
def get_demand_report(demand: Optional[int] = None, db: Session = Depends(get_db)):
    return demand_service.get_demand_report(db, demand)

@router.get("/member/{member_id}/full-demand-breakup")
def full_demand(member_id: int, db: Session = Depends(get_db)):
    return demand_service.get_member_full_demand_breakup(db, member_id)