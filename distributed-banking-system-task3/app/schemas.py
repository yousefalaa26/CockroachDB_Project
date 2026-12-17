
from decimal import Decimal
from pydantic import BaseModel, Field, EmailStr, ConfigDict


class UserCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    phone: str | None = None


class AccountCreate(BaseModel):
    user_id: str
    account_number: str = Field(min_length=5, max_length=30)
    currency: str = Field(default="EGP", pattern=r"^[A-Z]{3}$")
    opening_balance: Decimal = Field(default=Decimal("0.0000"), ge=0)


class TransferRequest(BaseModel):
    user_id: str
    from_account_id: str
    to_account_id: str
    amount: Decimal = Field(gt=0, max_digits=19, decimal_places=4)
    currency: str = Field(default="EGP", pattern=r"^[A-Z]{3}$")
    description: str | None = None
    idempotency_key: str = Field(min_length=1, max_length=255)


class TransferResponse(BaseModel):
    transaction_id: str
    from_account_id: str
    to_account_id: str
    amount: Decimal
    currency: str
    status: str

class MoneyOperation(BaseModel):
    account_id: str
    amount: Decimal = Field(
        gt=0,
        max_digits=19,
        decimal_places=4
    )
