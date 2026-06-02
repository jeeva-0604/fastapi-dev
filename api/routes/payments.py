from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from api.core.database import get_db
from api.schemas.transaction import ReceiptCreate, PaymentCreate
from api.crud import receipt as receipt_crud
from api.crud import payment as payment_crud

router = APIRouter()

@router.post("/payment")
def create_payment(data: PaymentCreate, db: Session = Depends(get_db)):
    user_id = 1
    return payment_crud.create_payment(db, data, user_id)