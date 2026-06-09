from pydantic import BaseModel, Field, UUID4
from decimal import Decimal
from datetime import datetime
from typing import List, Union

class AccountSchema(BaseModel):
    id: int
    user_id: int
    balance: Decimal

    class Config:
        from_attributes = True  # Позволяет Pydantic читать атрибуты объектов SQLAlchemy

class PaymentSchema(BaseModel):
    id: int
    account_id: int
    external_id: Union[str, UUID4]
    amount: Decimal
    created_at: datetime

    class Config:
        from_attributes = True
        
class AccountDetailSchema(AccountSchema):
    payments: List["PaymentSchema"] = []
    
class AccountsResponse(BaseModel):
    total_accounts: int
    accounts: List[AccountSchema]

class PaymentsResponse(BaseModel):
    payments: List[PaymentSchema]

class WebhookRequest(BaseModel):
    transaction_id: UUID4  # Уникальный идентификатор транзакции
    account_id: int = Field(..., gt=0)
    user_id: int = Field(..., gt=0)
    amount: Decimal = Field(..., gt=0) # Сумма должна быть положительной
    signature: str = Field(..., min_length=64, max_length=64) # SHA256 — это 64 символа