import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from api.core.database import get_db
from api.schemas.receipt import ReceiptCreate, ReceiptResponse
from api.crud import receipt as receipt_crud

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/", response_model=list[ReceiptResponse])
def get_receipts(db: Session = Depends(get_db)):
    """Return all receipts with member and account details."""
    return receipt_crud.get_receipts(db)


@router.get("/{receipt_id}", response_model=ReceiptResponse)
def get_receipt(receipt_id: int, db: Session = Depends(get_db)):
    """Return a single receipt by ID."""
    receipt = receipt_crud.get_receipt(db, receipt_id)
    if not receipt:
        raise HTTPException(status_code=404, detail=f"Receipt #{receipt_id} not found")
    return receipt


@router.post("/", response_model=ReceiptResponse)
def create_receipt(data: ReceiptCreate, db: Session = Depends(get_db)):
    """Create a new receipt with journal and transaction entries."""
    try:
        user_id = 1  # TODO: replace with current_user.id once auth is wired
        return receipt_crud.create_receipt(db, data, user_id)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception:
        logger.exception("Receipt creation failed")
        raise HTTPException(status_code=500, detail="Receipt creation failed due to an internal error")


@router.put("/{receipt_id}", response_model=ReceiptResponse)
def update_receipt(receipt_id: int, data: ReceiptCreate, db: Session = Depends(get_db)):
    """Update an existing receipt, journal entries, and transaction."""
    try:
        user_id = 1  # TODO: replace with current_user.id once auth is wired
        return receipt_crud.update_receipt(db, receipt_id, data, user_id)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception:
        logger.exception("Receipt update failed")
        raise HTTPException(status_code=500, detail="Receipt update failed due to an internal error")
