
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from api.core.deps import get_current_user
from api.models.account import User
from api.schemas.rd import RDCreate, RDResponse, RDPreCloseResponse
from api.services.rd_service import approve_rd, create_rd
from api.core.database import get_db
from api.services.rd_service import preclose_rd

router = APIRouter()

@router.post("/", response_model=RDResponse)
def create_recurring_deposit(data: RDCreate, db: Session = Depends(get_db)):
    return create_rd(db, data)

@router.post("/approve/{rd_id}")
def approve_recurring_deposit(
    rd_id: int,
    db: Session = Depends(get_db),
    #current_user: User = Depends(get_current_user)
):
    return approve_rd(rd_id, db, 1)

#router = APIRouter(prefix="/rd", tags=["Recurring Deposit"])

@router.post("/{rd_id}/preclose")
def preclose_recurring_deposit(
    rd_id: int,
   # user_id: int,  # you can replace with auth later
    db: Session = Depends(get_db)
):
    return preclose_rd(rd_id, db)

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from api.core.database import get_db
from api.schemas.rd import RDCloseRequest, RDCloseResponse, RDPreviewResponse
from api.services.rd_service import close_rd_account, preview_rd_closure

#router = APIRouter(prefix="/rd", tags=["Recurring Deposit"])

# 🔹 Preview RD Closure
@router.get("/preview/{rd_id}", response_model=RDPreviewResponse)
def preview(rd_id: int, db: Session = Depends(get_db)):
    return preview_rd_closure(db, rd_id)


# 🔹 Final RD Closure
@router.post("/close", response_model=RDCloseResponse)
def close(request: RDCloseRequest, db: Session = Depends(get_db)):
    user_id = 1  # replace with auth user
    return close_rd_account(db, request.rd_id, user_id)
