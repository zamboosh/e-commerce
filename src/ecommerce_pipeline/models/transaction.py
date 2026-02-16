"""Transaction data models with validation."""

from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional

from pydantic import Field, field_validator, model_validator

from .base import (
    BaseModel,
    validate_currency,
    validate_amount,
    validate_timestamp,
    validate_id_format,
)


class TransactionStatus(str, Enum):
    """Valid transaction statuses."""

    COMPLETED = "completed"
    FAILED = "failed"
    PENDING = "pending"


class PaymentMethodType(str, Enum):
    """Payment method types."""

    CREDIT_CARD = "credit_card"
    DEBIT_CARD = "debit_card"
    WALLET = "wallet"


class PaymentMethod(BaseModel):
    """Payment method information."""

    type: PaymentMethodType = Field(..., description="Payment method type")
    provider: str = Field(..., min_length=1, description="Payment provider name")

    @field_validator("provider")
    @classmethod
    def validate_provider(cls, v: str) -> str:
        """Validate payment provider name."""
        return validate_id_format(v, "Payment provider")


class Transaction(BaseModel):
    """Transaction data model with comprehensive validation."""

    transaction_id: str = Field(..., description="Unique transaction identifier")
    order_id: str = Field(..., description="Associated order identifier")
    timestamp: datetime = Field(..., description="Transaction timestamp")
    amount: Decimal = Field(..., description="Transaction amount")
    currency: str = Field(..., min_length=3, max_length=3, description="Currency code")
    status: TransactionStatus = Field(..., description="Transaction status")
    payment_method: PaymentMethod = Field(..., description="Payment method details")
    error_code: Optional[str] = Field(default=None, description="Error code if failed")

    # Optional field
    processing_fee: Optional[Decimal] = Field(
        default=None, description="Processing fee"
    )

    @property
    def is_successful(self) -> bool:
        """Whether transaction succeeded."""
        return self.status == TransactionStatus.COMPLETED

    @field_validator("transaction_id")
    @classmethod
    def validate_transaction_id(cls, v: str) -> str:
        """Validate transaction ID format."""
        return validate_id_format(v, "Transaction ID")

    @field_validator("order_id")
    @classmethod
    def validate_order_id(cls, v: str) -> str:
        """Validate order ID format."""
        return validate_id_format(v, "Order ID")

    @field_validator("timestamp")
    @classmethod
    def validate_transaction_timestamp(cls, v: datetime) -> datetime:
        """Validate transaction timestamp."""
        validated_timestamp = validate_timestamp(v)

        # Check if timestamp is in the future (with some tolerance)
        now = datetime.now(validated_timestamp.tzinfo)
        if validated_timestamp > now:
            raise ValueError("Transaction timestamp cannot be in the future")

        return validated_timestamp

    @field_validator("amount")
    @classmethod
    def validate_transaction_amount(cls, v: float) -> Decimal:
        """Validate transaction amount."""
        return validate_amount(v)

    @field_validator("currency")
    @classmethod
    def validate_transaction_currency(cls, v: str) -> str:
        """Validate currency code."""
        return validate_currency(v)

    @model_validator(mode="after")
    def validate_error_code(self) -> "Transaction":
        """Validate error code consistency with status."""
        if self.status == TransactionStatus.FAILED and not self.error_code:
            raise ValueError("Failed transactions must have an error code")

        if self.status == TransactionStatus.COMPLETED and self.error_code:
            raise ValueError("Successful transactions cannot have error codes")

        return self

    def calculate_net_amount(self) -> Decimal:
        """Calculate net amount after processing fees."""
        if self.processing_fee:
            return self.amount - self.processing_fee
        return self.amount

    def is_high_value(self, threshold: float = 10000.0) -> bool:
        """Check if transaction is high value."""
        return float(self.amount) >= threshold

    def get_risk_indicators(self) -> dict:
        """Get risk indicators for fraud detection."""
        return {
            "is_failed": self.status == TransactionStatus.FAILED,
            "is_high_value": self.is_high_value(),
            "payment_method": self.payment_method.type,
            "has_error": self.error_code is not None,
            "amount": float(self.amount),
        }
