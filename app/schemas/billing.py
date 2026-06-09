from pydantic import BaseModel, Field
from decimal import Decimal
from datetime import datetime
from typing import List

class AccountSchema(BaseModel):
    id: int
    user_id: int
    balance: Decimal

    class Config:
        from_attributes = True  # Позволяет Pydantic читать атрибуты объектов SQLAlchemy

class PaymentSchema(BaseModel):
    id: int
    account_id: int
    external_id: str
    amount: Decimal
    created_at: datetime

    class Config:
        from_attributes = True
        
class AccountAdminSchema(AccountSchema):
    payments: List["PaymentSchema"] = []
    
class AccountsResponse(BaseModel):
    total_accounts: int
    accounts: List[AccountSchema]

class PaymentsResponse(BaseModel):
    payments: List[PaymentSchema]