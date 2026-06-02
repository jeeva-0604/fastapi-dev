from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from api.core.database import get_db
from api.schemas.receipt import ReceiptCreate
from api.crud import receipt as receipt_crud

router = APIRouter()


@router.get("/")
def get_receipts(db: Session = Depends(get_db)):
    """Return all receipts with member and account details."""
    return receipt_crud.get_receipts(db)


@router.get("/{receipt_id}")
def get_receipt(receipt_id: int, db: Session = Depends(get_db)):
    """Return a single receipt by ID."""
    receipt = receipt_crud.get_receipt(db, receipt_id)
    if not receipt:
        raise HTTPException(status_code=404, detail=f"Receipt #{receipt_id} not found")
    return receipt


@router.post("/")
def create_receipt(data: ReceiptCreate, db: Session = Depends(get_db)):
    """Create a new receipt with journal and transaction entries."""
    try:
        user_id = 1  # replace with auth user from token
        return receipt_crud.create_receipt(db, data, user_id)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Receipt creation failed: {str(e)}")


@router.put("/{receipt_id}")
def update_receipt(receipt_id: int, data: ReceiptCreate, db: Session = Depends(get_db)):
    """Update an existing receipt, journal entries, and transaction."""
    try:
        user_id = 1  # replace with auth user from token
        return receipt_crud.update_receipt(db, receipt_id, data, user_id)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Receipt update failed: {str(e)}")
