from datetime import datetime
from decimal import Decimal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserLogin(UserCreate):
    pass


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    email: EmailStr
    role: str
    is_active: bool
    created_at: datetime


class WalletCreate(BaseModel):
    currency: str = Field(default="KZT", min_length=3, max_length=3)
    @field_validator("currency")
    @classmethod
    def uppercase_currency(cls, value: str) -> str:
        return value.upper()


class WalletOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    owner_id: UUID
    currency: str
    balance: Decimal
    version: int
    is_frozen: bool
    created_at: datetime


class BalanceOut(BaseModel):
    wallet_id: UUID
    currency: str
    balance: Decimal


class TransferCreate(BaseModel):
    sender_wallet_id: UUID
    receiver_wallet_id: UUID
    amount: Decimal = Field(gt=Decimal("0.00"), max_digits=20, decimal_places=2)
    currency: str = Field(default="KZT", min_length=3, max_length=3)
    description: str | None = Field(default=None, max_length=500)
    @field_validator("currency")
    @classmethod
    def uppercase_currency(cls, value: str) -> str:
        return value.upper()


class TransferOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    sender_wallet_id: UUID
    receiver_wallet_id: UUID
    amount: Decimal
    currency: str
    status: str
    description: str | None
    created_at: datetime


class LedgerEntryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    transfer_id: UUID
    account_id: UUID
    direction: str
    amount: Decimal
    currency: str
    created_at: datetime


class Page(BaseModel):
    items: list
    limit: int
    offset: int
    total: int


class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    actor_user_id: UUID | None
    action: str
    entity_type: str
    entity_id: UUID | None
    details: str | None
    created_at: datetime
