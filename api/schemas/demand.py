from datetime import datetime

from pydantic import BaseModel


class DemandCreate(BaseModel):
    unit_id: int
    target_date: datetime
    user_id: int

from pydantic import BaseModel

class DemandGenerationResponse(BaseModel):
    status: str
    demand_id: int
    total_members: int

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import date
from decimal import Decimal

class CollectionDetailSchema(BaseModel):
    member_id: int
    demand_detail_id: int  # 🔥 REQUIRED
    loan_id: Optional[int] = None
    schedule_id: Optional[int] = None

    thrift_amount: Decimal = Field(default=Decimal("0.00"))
    principal_amount: Decimal = Field(default=Decimal("0.00"))
    interest_amount: Decimal = Field(default=Decimal("0.00"))
    other_charges: Decimal = Field(default=Decimal("0.00"))

    def total(self):
        return (
            self.thrift_amount +
            self.principal_amount +
            self.interest_amount +
            self.other_charges
        )

class CollectionCreate(BaseModel):
    collection_date: date
    unit_id: int
    reference_no: str
    items: List[CollectionDetailSchema]

    def total_amount(self):
        return sum(item.total() for item in self.items)
    
from pydantic import BaseModel
from typing import List

class PreviewError(BaseModel):
    member_id: int
    error: str

class CollectionPreviewResponse(BaseModel):
    total_amount: float
    total_members: int
    valid_members: int
    invalid_members: int
    errors: List[PreviewError]
    can_post: bool