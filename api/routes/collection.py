from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from api.core.database import get_db
from api.routes.account import get_user
from api.services import collection_service
from api.schemas.demand import CollectionCreate, CollectionPreviewResponse, DemandCreate, DemandGenerationResponse
from api.models.account import Account
from api.schemas.member import MemberCreate, MemberResponse
from api.crud import member as member_crud
from api.models.member import Notification, SystemConfig
from api.crud.account import log_audit
from api.services.approval_service import approve_member
from api.services import demand_service

router = APIRouter()

@router.post("/create")
def create_collection_api(
    data: CollectionCreate,
    db: Session = Depends(get_db),
    user_id: int = 1
):
    return collection_service.create_collection(db, data, user_id)


@router.post("/preview", response_model=CollectionPreviewResponse)
def preview_collection_api(
    data: CollectionCreate,
    db: Session = Depends(get_db)
):
    return collection_service.preview_collection(db, data)

@router.post("/{collection_id}/approve")
def approve_collection(collection_id: int, db: Session = Depends(get_db)):
    return collection_service.approve_collection(db, collection_id, 1)


@router.post("/{collection_id}/post")
def post_collection(collection_id: int, db: Session = Depends(get_db)):
    return collection_service.post_collection(db, collection_id, 1)

@router.post("/{collection_id}/reverse")
def reverse_collection(collection_id: int, db: Session = Depends(get_db)):
    return collection_service.reverse_collection(db, collection_id, 1)