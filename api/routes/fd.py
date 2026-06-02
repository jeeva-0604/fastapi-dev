from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from api.core.database import get_db
from api.core.deps import get_current_user
from api.models.account import User
from api.schemas.fd import FDCreate, FDResponse
from api.services.fd_service import create_fd, approve_fd, close_fd, fetch_fd, preclose_fd

router = APIRouter()

@router.post("/", response_model=FDResponse)
def create_fd_api(data: FDCreate, db: Session = Depends(get_db)):
    return create_fd(db, data)

@router.post("/{fd_id}/approve")
def approve_fd_api(fd_id: int, db: Session = Depends(get_db)):
    return approve_fd(db, fd_id, user_id=1)

@router.post("/{fd_id}/close")
def close_fd_api(fd_id: int, db: Session = Depends(get_db)):
    return close_fd(db, fd_id, user_id=1)

@router.post("/{fd_id}/preclose")
def preclose_fd_api(
    fd_id: int,
    db: Session = Depends(get_db)
):
    return preclose_fd(
        db=db,
        fd_id=fd_id,
        user_id=1
    )

@router.get("/fd/{fd_id}")
def get_fd(fd_id: int, db: Session = Depends(get_db)):
    return fetch_fd(db, fd_id)