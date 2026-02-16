"""Order data models with validation."""

from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import List, Optional

from pydantic import Field, field_validator, model_validator

from .base import (
    BaseModel,
    validate_currency,
    validate_amount,
    validate_timestamp,
    validate_id_format,
)


class PaymentStatus(str, Enum):
    """Valid payment statuses for orders."""

    PAID = "paid"
    FAILED = "failed"
    REFUNDED = "refunded"
    PENDING = "pending"


class OrderItem(BaseModel):
    """Individual order item."""

    product_id: str = Field(..., description="Product identifier")
    quantity: int = Field(..., gt=0, description="Item quantity")
    unit_price: Decimal = Field(..., description="Price per unit")

    @property
    def total_price(self) -> Decimal:
        """Total price for this item."""
        return self.unit_price * Decimal(str(self.quantity))

    @field_validator("product_id")
    @classmethod
    def validate_product_id(cls, v: str) -> str:
        """Validate product ID format."""
        return validate_id_format(v, "Product ID")

    @field_validator("unit_price")
    @classmethod
    def validate_unit_price(cls, v: float) -> Decimal:
        """Validate unit price."""
        return validate_amount(v)


class Order(BaseModel):
    """Order data model with comprehensive validation."""

    order_id: str = Field(..., description="Unique order identifier")
    customer_id: str = Field(..., description="Customer identifier")
    timestamp: datetime = Field(..., description="Order timestamp")
    total_amount: Decimal = Field(..., description="Total order amount")
    currency: str = Field(..., min_length=3, max_length=3, description="Currency code")
    items: List[OrderItem] = Field(..., min_length=1, description="Order items")
    payment_status: PaymentStatus = Field(..., description="Payment status")

    # Optional fields
    discount_amount: Optional[Decimal] = Field(
        default=None, description="Applied discount"
    )
    tax_amount: Optional[Decimal] = Field(default=None, description="Tax amount")
    shipping_cost: Optional[Decimal] = Field(default=None, description="Shipping cost")

    @property
    def items_total(self) -> Decimal:
        """Sum of all items."""
        if not self.items:
            return Decimal("0")
        total = Decimal("0")
        for item in self.items:
            total += item.total_price
        return total

    @property
    def item_count(self) -> int:
        """Total number of items."""
        if not self.items:
            return 0
        return sum(item.quantity for item in self.items)

    @field_validator("order_id")
    @classmethod
    def validate_order_id(cls, v: str) -> str:
        """Validate order ID format."""
        return validate_id_format(v, "Order ID")

    @field_validator("customer_id")
    @classmethod
    def validate_customer_id(cls, v: str) -> str:
        """Validate customer ID format."""
        return validate_id_format(v, "Customer ID")

    @field_validator("timestamp")
    @classmethod
    def validate_order_timestamp(cls, v: datetime) -> datetime:
        """Validate order timestamp."""
        validated_timestamp = validate_timestamp(v)

        # Check if timestamp is in the future
        now = datetime.now(validated_timestamp.tzinfo)
        if validated_timestamp > now:
            raise ValueError("Order timestamp cannot be in the future")

        return validated_timestamp

    @field_validator("total_amount")
    @classmethod
    def validate_total_amount(cls, v: float) -> Decimal:
        """Validate total amount."""
        return validate_amount(v)

    @field_validator("currency")
    @classmethod
    def validate_order_currency(cls, v: str) -> str:
        """Validate currency code."""
        return validate_currency(v)

    @field_validator("discount_amount")
    @classmethod
    def validate_discount_amount(cls, v: Optional[float]) -> Optional[Decimal]:
        """Validate discount amount."""
        if v is None:
            return None
        return validate_amount(v)

    @field_validator("tax_amount")
    @classmethod
    def validate_tax_amount(cls, v: Optional[float]) -> Optional[Decimal]:
        """Validate tax amount."""
        if v is None:
            return None
        return validate_amount(v)

    @field_validator("shipping_cost")
    @classmethod
    def validate_shipping_cost(cls, v: Optional[float]) -> Optional[Decimal]:
        """Validate shipping cost."""
        if v is None:
            return None
        return validate_amount(v)

    def get_average_item_price(self) -> Decimal:
        """Get average price per item."""
        if not self.items:
            return Decimal("0")

        total_items = sum(item.quantity for item in self.items)
        if total_items == 0:
            return Decimal("0")

        return self.items_total / Decimal(str(total_items))

    def is_large_order(self, threshold: int = 10) -> bool:
        """Check if order has many items."""
        return self.item_count >= threshold

    def get_payment_risk_indicators(self) -> dict:
        """Get risk indicators for payment processing."""
        return {
            "is_large_order": self.is_large_order(),
            "is_high_value": float(self.total_amount) >= 1000.0,
            "item_count": self.item_count,
            "payment_status": self.payment_status.value,
            "has_discount": self.discount_amount is not None
            and self.discount_amount > 0,
            "average_item_price": float(self.get_average_item_price()),
        }
