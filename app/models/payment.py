import uuid
from decimal import Decimal
from datetime import datetime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy import String, ForeignKey, Numeric, DateTime, func, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.user import Base, User

class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[int] = mapped_column(primary_key=True)
    external_id: Mapped[int] = mapped_column(Integer, unique=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    balance: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0.00)
    
    # Связи
    user: Mapped["User"] = relationship()
    payments: Mapped[list["Payment"]] = relationship(back_populates="account")

class Payment(Base):
    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(primary_key=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id"), nullable=False)
    # Уникальный ID платежа из внешней системы (например, Stripe или Tinkoff)
    external_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), unique=True, index=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    
    # Связи
    account: Mapped["Account"] = relationship(back_populates="payments")