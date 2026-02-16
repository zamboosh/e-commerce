"""Chargeback data models with validation."""

from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional

from pydantic import Field, field_validator, model_validator

from .base import BaseModel, validate_amount, validate_timestamp, validate_id_format


class ChargebackStatus(str, Enum):
    """Valid chargeback statuses."""

    PENDING = "pending"
    ACCEPTED = "accepted"
    DISPUTED = "disputed"
    RESOLVED = "resolved"
    EXPIRED = "expired"


class DisputeReason(str, Enum):
    """Standard dispute reason codes."""

    FRAUD = "fraud"
    AUTHORIZATION = "authorization"
    PROCESSING_ERROR = "processing_error"
    CONSUMER_DISPUTE = "consumer_dispute"
    NON_RECEIPT = "non_receipt"
    DUPLICATE_PROCESSING = "duplicate_processing"
    CREDIT_NOT_PROCESSED = "credit_not_processed"
    CANCELLED_RECURRING = "cancelled_recurring"
    PRODUCT_NOT_RECEIVED = "product_not_received"
    PRODUCT_UNACCEPTABLE = "product_unacceptable"
    OTHER = "other"


class Chargeback(BaseModel):
    """Chargeback data model with comprehensive validation."""

    transaction_id: str = Field(..., description="Associated transaction ID")
    dispute_date: datetime = Field(..., description="Date dispute was filed")
    amount: Decimal = Field(..., description="Disputed amount")
    reason_code: DisputeReason = Field(..., description="Dispute reason code")
    status: ChargebackStatus = Field(..., description="Current chargeback status")
    resolution_date: Optional[datetime] = Field(
        default=None, description="Resolution date if resolved"
    )

    # Additional tracking fields
    chargeback_id: Optional[str] = Field(
        default=None, description="Unique chargeback identifier"
    )
    merchant_response_due: Optional[datetime] = Field(
        default=None, description="Deadline for merchant response"
    )
    evidence_submitted: bool = Field(
        default=False, description="Whether evidence was submitted"
    )

    @property
    def is_resolved(self) -> bool:
        """Whether chargeback is resolved."""
        return self.status in [ChargebackStatus.RESOLVED, ChargebackStatus.EXPIRED]

    @property
    def days_to_resolution(self) -> Optional[int]:
        """Days from dispute to resolution."""
        if not self.dispute_date or not self.resolution_date:
            return None
        delta = self.resolution_date - self.dispute_date
        return delta.days

    @field_validator("transaction_id")
    @classmethod
    def validate_transaction_id(cls, v: str) -> str:
        """Validate transaction ID format."""
        return validate_id_format(v, "Transaction ID")

    @field_validator("chargeback_id")
    @classmethod
    def validate_chargeback_id(cls, v: Optional[str]) -> Optional[str]:
        """Validate chargeback ID format."""
        if v is None:
            return None
        return validate_id_format(v, "Chargeback ID")

    @field_validator("dispute_date")
    @classmethod
    def validate_dispute_date(cls, v: datetime) -> datetime:
        """Validate dispute date."""
        validated_date = validate_timestamp(v)

        # Check if dispute date is in the future
        now = datetime.now(validated_date.tzinfo)
        if validated_date > now:
            raise ValueError("Dispute date cannot be in the future")

        return validated_date

    @field_validator("amount")
    @classmethod
    def validate_chargeback_amount(cls, v: float) -> Decimal:
        """Validate chargeback amount."""
        return validate_amount(v)

    @field_validator("resolution_date")
    @classmethod
    def validate_resolution_date(cls, v: Optional[datetime]) -> Optional[datetime]:
        """Validate resolution date."""
        if v is None:
            return None

        validated_date = validate_timestamp(v)

        # Check if resolution date is in the future
        now = datetime.now(validated_date.tzinfo)
        if validated_date > now:
            raise ValueError("Resolution date cannot be in the future")

        return validated_date

    @field_validator("merchant_response_due")
    @classmethod
    def validate_response_due_date(cls, v: Optional[datetime]) -> Optional[datetime]:
        """Validate merchant response due date."""
        if v is None:
            return None

        validated_date = validate_timestamp(v)
        return validated_date

    @model_validator(mode="after")
    def validate_status_consistency(self) -> "Chargeback":
        """Validate status consistency with other fields."""
        # Check resolution_date vs dispute_date FIRST
        if self.resolution_date and self.dispute_date:
            if self.resolution_date < self.dispute_date:
                raise ValueError("Resolution date cannot be before dispute date")

        # Check merchant_response_due vs dispute_date
        if self.merchant_response_due and self.dispute_date:
            if self.merchant_response_due < self.dispute_date:
                raise ValueError("Response due date cannot be before dispute date")

        # Then check status consistency
        if self.status == ChargebackStatus.RESOLVED and not self.resolution_date:
            raise ValueError(f"Status '{self.status}' requires a resolution date")

        if (
            self.status in [ChargebackStatus.PENDING, ChargebackStatus.DISPUTED]
            and self.resolution_date
        ):
            raise ValueError(
                f"Status '{self.status}' should not have a resolution date"
            )

        return self

    def is_expired(self, days_limit: int = 180) -> bool:
        """Check if chargeback has expired based on age."""
        if self.resolution_date:
            return False

        now = datetime.now(self.dispute_date.tzinfo)
        age_days = (now - self.dispute_date).days
        return age_days > days_limit

    def is_overdue_response(self) -> bool:
        """Check if merchant response is overdue."""
        if not self.merchant_response_due or self.evidence_submitted:
            return False

        now = datetime.now(self.merchant_response_due.tzinfo)
        return now > self.merchant_response_due

    def get_risk_indicators(self) -> dict:
        """Get risk indicators for chargeback analysis."""
        return {
            "reason_code": self.reason_code,
            "is_fraud_related": self.reason_code
            in [DisputeReason.FRAUD, DisputeReason.AUTHORIZATION],
            "amount": float(self.amount),
            "is_high_value": float(self.amount) >= 500.0,
            "days_open": (
                datetime.now(self.dispute_date.tzinfo) - self.dispute_date
            ).days,
            "is_resolved": self.is_resolved,
            "evidence_submitted": self.evidence_submitted,
            "is_overdue": self.is_overdue_response(),
        }

    def calculate_financial_impact(
        self, chargeback_fee: Decimal = Decimal("25.00")
    ) -> dict:
        """Calculate total financial impact of the chargeback."""
        total_impact = self.amount + chargeback_fee

        return {
            "disputed_amount": self.amount,
            "chargeback_fee": chargeback_fee,
            "total_impact": total_impact,
            "is_major_impact": total_impact >= Decimal("1000.00"),
        }
