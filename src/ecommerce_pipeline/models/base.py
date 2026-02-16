"""Base models and validators for the e-commerce data pipeline."""

from datetime import datetime
from typing import Any, Dict, Optional
from decimal import Decimal, ROUND_HALF_UP

from pydantic import BaseModel as PydanticBaseModel, Field, validator
from pydantic.config import ConfigDict

from ..config.settings import get_settings


class BaseModel(PydanticBaseModel):
    """Base model with common configuration and utilities."""
    
    model_config = ConfigDict(
        str_strip_whitespace=True,
        validate_assignment=True,
        use_enum_values=True,
        extra="forbid",
        frozen=False,
    )
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert model to dictionary."""
        return self.model_dump()
    
    def to_json(self) -> str:
        """Convert model to JSON string."""
        return self.model_dump_json()
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BaseModel":
        """Create model from dictionary."""
        return cls(**data)


def validate_currency(currency: str) -> str:
    """Validate currency code against supported currencies."""
    settings = get_settings()
    currency = currency.upper().strip()
    
    if currency not in settings.supported_currencies:
        raise ValueError(
            f"Currency '{currency}' not supported. "
            f"Supported currencies: {sorted(settings.supported_currencies)}"
        )
    return currency


def validate_amount(amount: float) -> Decimal:
    """Validate and normalize monetary amounts."""
    if amount < 0:
        raise ValueError("Amount cannot be negative")
    
    settings = get_settings()
    if amount > settings.max_transaction_amount:
        raise ValueError(
            f"Amount {amount} exceeds maximum allowed amount "
            f"{settings.max_transaction_amount}"
        )
    
    # Convert to Decimal for precise monetary calculations
    decimal_amount = Decimal(str(amount)).quantize(
        Decimal('0.01'), 
        rounding=ROUND_HALF_UP
    )
    return decimal_amount


def validate_timestamp(timestamp: Any) -> datetime:
    """Validate and parse timestamp."""
    if isinstance(timestamp, str):
        try:
            # Try ISO format first
            return datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
        except ValueError:
            try:
                # Try other common formats
                from dateutil import parser
                return parser.parse(timestamp)
            except Exception as e:
                raise ValueError(f"Invalid timestamp format: {timestamp}") from e
    
    if isinstance(timestamp, datetime):
        return timestamp
    
    raise ValueError(f"Invalid timestamp type: {type(timestamp)}")


def validate_id_format(value: str, field_name: str = "ID") -> str:
    """Validate ID format (non-empty string)."""
    if not value or not value.strip():
        raise ValueError(f"{field_name} cannot be empty")
    
    value = value.strip()
    if len(value) < 3:
        raise ValueError(f"{field_name} must be at least 3 characters long")
    
    return value