from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from api.core.database import get_db
from api.services import approval_service
from api.models.account import Account
from api.schemas.member import MemberCreate, MemberResponse, UploadMemberCountResponse
from api.crud import member as member_crud
from api.models.member import Notification, SystemConfig
from api.crud.account import log_audit
from api.services.approval_service import approve_member
import csv
from io import StringIO
from fastapi import UploadFile, File

router = APIRouter()

# ✅ Create Member
@router.post("/", response_model=MemberResponse)
def create_member(member: MemberCreate, db: Session = Depends(get_db)):
    return member_crud.create_member(db, member)

@router.post("/bulk-upload", response_model=UploadMemberCountResponse)
def bulk_upload_members(
    file: UploadFile = File(...),   # ✅ FIXED
    db: Session = Depends(get_db)
):
    return member_crud.bulk_upload_members(db, file)

@router.post("/{member_id}/approve")
def approve(member_id: int, db: Session = Depends(get_db), user_id: int = 1):
    return approve_member(db, member_id, user_id)

# ✅ Get All Members
@router.get("/", response_model=list[MemberResponse])
def get_members(db: Session = Depends(get_db)):
    return member_crud.get_members(db)

@router.get("/search/", response_model=dict)
def get_members_search(
    search: str = "",
    page: int = 1,
    size: int = 20,
    db: Session = Depends(get_db)
):
    return member_crud.get_members_search(
        db,
        search,
        page,
        size
    )

@router.get("/first")
def get_first_member(db: Session = Depends(get_db)):
    return member_crud.get_first_member(db)

@router.get("/last")
def get_last_member(db: Session = Depends(get_db)):
    return member_crud.get_last_member(db)

@router.get("/{member_no}/next")
def get_next_member(
    member_no: str,
    db: Session = Depends(get_db)
):
    return member_crud.get_next_member(db, member_no)

@router.get("/{member_no}/previous")
def get_previous_member(
    member_no: str,
    db: Session = Depends(get_db)
):
    return member_crud.get_previous_member(db, member_no)

# ✅ Get Single Member
@router.get("/{member_id}", response_model=MemberResponse)
def get_member(member_id: int, db: Session = Depends(get_db)):
    member = member_crud.get_member(db, member_id)
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    return member

@router.put("/{member_id}", response_model=MemberResponse)
def update_member(member_id: int, member: MemberCreate, db: Session = Depends(get_db)):
    updated = member_crud.update_member(db, member_id, member)
    if not updated:
        raise HTTPException(status_code=404, detail="Member not found")
    return updated

@router.get("/get_member_balances/{member_id}")
def get_member_balances(member_id: int, db: Session = Depends(get_db)):
    return approval_service.get_member_balances(db, member_id)

@router.post("/notifications/")
def create_notification(member_id: int, message: str, type: str, db: Session = Depends(get_db)):
    notification = Notification(member_id=member_id, message=message, type=type)
    db.add(notification)
    db.commit()
    db.refresh(notification)

    log_audit(
        db=db,
        user_id=123,
        action="CREATE",
        module="Notification",
        record_id=notification.id,
        new_data={"member_id": member_id, "message": message, "type": type}
    )

    return {"status": "success", "notification_id": notification.id}

@router.put("/notifications/{notification_id}/update-status")
def update_notification_status(notification_id: int, status: str, db: Session = Depends(get_db)):
    notification = db.query(Notification).filter(Notification.id == notification_id).first()
    if not notification:
        raise HTTPException(status_code=404, detail="Notification not found")

    old_data = {"status": notification.status}
    notification.status = status
    db.commit()
    db.refresh(notification)

    log_audit(
        db=db,
        user_id=123,
        action="UPDATE",
        module="Notification",
        record_id=notification.id,
        old_data=old_data,
        new_data={"status": status}
    )

    return {"status": "success", "notification_id": notification.id, "status": status}

@router.get("/notifications/{member_id}")
def get_member_notifications(member_id: int, db: Session = Depends(get_db)):
    notifications = db.query(Notification).filter(Notification.member_id == member_id).all()
    if not notifications:
        raise HTTPException(status_code=404, detail="No notifications found for this member")
    return notifications
 
@router.post("/system-config/")
def create_config(config_key: str, config_value: str, description: str, db: Session = Depends(get_db)):
    existing = db.query(SystemConfig).filter(SystemConfig.config_key == config_key).first()
    if existing:
        raise HTTPException(status_code=400, detail="Config key already exists")

    config = SystemConfig(config_key=config_key, config_value=config_value, description=description)
    db.add(config)
    db.commit()
    db.refresh(config)

    log_audit(
        db=db,
        user_id=123,
        action="CREATE",
        module="SystemConfig",
        record_id=config.id,
        new_data={"config_key": config_key, "config_value": config_value, "description": description}
    )

    return {"status": "success", "config_id": config.id}

@router.put("/system-config/{config_key}")
def update_config(config_key: str, config_value: str, db: Session = Depends(get_db)):
    config = db.query(SystemConfig).filter(SystemConfig.config_key == config_key).first()
    if not config:
        raise HTTPException(status_code=404, detail="Config not found")

    old_data = {"config_value": config.config_value}
    config.config_value = config_value
    db.commit()
    db.refresh(config)

    log_audit(
        db=db,
        user_id=123,
        action="UPDATE",
        module="SystemConfig",
        record_id=config.id,
        old_data=old_data,
        new_data={"config_value": config_value}
    )

    return {"status": "success", "config_key": config_key, "config_value": config_value}

@router.get("/system-config/{config_key}")
def get_config(config_key: str, db: Session = Depends(get_db)):
    config = db.query(SystemConfig).filter(SystemConfig.config_key == config_key).first()
    if not config:
        raise HTTPException(status_code=404, detail="Config not found")
    return config

@router.get("/{member_id}/accounts")
def get_member_accounts(member_id: int, db: Session = Depends(get_db)):

    accounts = (
        db.query(Account)
        .filter(Account.member_id == member_id)
        .join(Account.account_type)
        .all()
    )

    return [
        {
            "id": a.id,
            "account_number": a.account_number,
            "account_type": a.account_type.name,
            "interest_rate": a.account_type.interest_rate,
            "ledger_id": a.ledger_id,
            "status": a.status
        }
        for a in accounts
    ]