"""Currency conversion and handling utilities."""

from typing import Dict, Optional
from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime, timedelta
import json

from ..config.logging_config import LoggingMixin


class CurrencyConverter(LoggingMixin):
    """Currency converter with exchange rate management."""
    
    def __init__(self, base_currency: str = "USD"):
        self.base_currency = base_currency.upper()
        self.exchange_rates = self._load_exchange_rates()
        self.last_updated = datetime.now()
        
    def _load_exchange_rates(self) -> Dict[str, float]:
        """Load exchange rates. In production, this would fetch from an API."""
        # Static rates for demonstration (in production, fetch from API)
        return {
            "USD": 1.0,      # Base currency
            "EUR": 0.85,     # 1 USD = 0.85 EUR
            "GBP": 0.73,     # 1 USD = 0.73 GBP
            "JPY": 110.0,    # 1 USD = 110 JPY
            "CAD": 1.25,     # 1 USD = 1.25 CAD
            "AUD": 1.35,     # 1 USD = 1.35 AUD
            "CHF": 0.92,     # 1 USD = 0.92 CHF
            "CNY": 6.45,     # 1 USD = 6.45 CNY
        }
    
    def convert_to_base(self, amount: float, from_currency: str) -> Decimal:
        """Convert amount from given currency to base currency."""
        from_currency = from_currency.upper()
        
        if from_currency == self.base_currency:
            return Decimal(str(amount)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        
        if from_currency not in self.exchange_rates:
            self.logger.warning(
                f"Exchange rate not found for {from_currency}, using 1:1 conversion"
            )
            return Decimal(str(amount)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        
        # Convert to USD (base currency)
        rate = self.exchange_rates[from_currency]
        usd_amount = amount / rate
        
        return Decimal(str(usd_amount)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    
    def convert_from_base(self, amount: float, to_currency: str) -> Decimal:
        """Convert amount from base currency to target currency."""
        to_currency = to_currency.upper()
        
        if to_currency == self.base_currency:
            return Decimal(str(amount)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        
        if to_currency not in self.exchange_rates:
            self.logger.warning(
                f"Exchange rate not found for {to_currency}, using 1:1 conversion"
            )
            return Decimal(str(amount)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        
        # Convert from USD to target currency
        rate = self.exchange_rates[to_currency]
        target_amount = amount * rate
        
        return Decimal(str(target_amount)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    
    def convert(self, amount: float, from_currency: str, to_currency: str) -> Decimal:
        """Convert amount between any two currencies."""
        from_currency = from_currency.upper()
        to_currency = to_currency.upper()
        
        if from_currency == to_currency:
            return Decimal(str(amount)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
        
        # Convert to base currency first, then to target currency
        base_amount = float(self.convert_to_base(amount, from_currency))
        return self.convert_from_base(base_amount, to_currency)
    
    def get_rate(self, from_currency: str, to_currency: str) -> float:
        """Get exchange rate between two currencies."""
        from_currency = from_currency.upper()
        to_currency = to_currency.upper()
        
        if from_currency == to_currency:
            return 1.0
        
        if from_currency not in self.exchange_rates or to_currency not in self.exchange_rates:
            return 1.0
        
        # Rate = (1 / from_rate) * to_rate
        from_rate = self.exchange_rates[from_currency]
        to_rate = self.exchange_rates[to_currency]
        
        return to_rate / from_rate
    
    def is_supported_currency(self, currency: str) -> bool:
        """Check if currency is supported."""
        return currency.upper() in self.exchange_rates
    
    def get_supported_currencies(self) -> list:
        """Get list of supported currencies."""
        return list(self.exchange_rates.keys())
    
    def needs_update(self, max_age_hours: int = 24) -> bool:
        """Check if exchange rates need updating."""
        age = datetime.now() - self.last_updated
        return age > timedelta(hours=max_age_hours)
    
    def update_rates(self, new_rates: Dict[str, float]) -> None:
        """Update exchange rates."""
        self.exchange_rates.update(new_rates)
        self.last_updated = datetime.now()
        
        self.logger.info(
            "Exchange rates updated",
            updated_currencies=list(new_rates.keys()),
            timestamp=self.last_updated
        )


class CurrencyValidator:
    """Validator for currency-related operations."""
    
    @staticmethod
    def validate_currency_code(code: str) -> bool:
        """Validate currency code format (ISO 4217)."""
        if not isinstance(code, str):
            return False
        
        code = code.strip().upper()
        
        # Must be exactly 3 characters
        if len(code) != 3:
            return False
        
        # Must be all letters
        if not code.isalpha():
            return False
        
        return True
    
    @staticmethod
    def normalize_currency_code(code: str) -> str:
        """Normalize currency code to standard format."""
        if not isinstance(code, str):
            raise ValueError("Currency code must be a string")
        
        normalized = code.strip().upper()
        
        if not CurrencyValidator.validate_currency_code(normalized):
            raise ValueError(f"Invalid currency code format: {code}")
        
        return normalized
    
    @staticmethod
    def validate_amount(amount: float, currency: str) -> bool:
        """Validate amount for given currency."""
        if not isinstance(amount, (int, float, Decimal)):
            return False
        
        if amount < 0:
            return False
        
        # Some currencies don't have subunits (e.g., JPY)
        no_subunit_currencies = {'JPY', 'KRW', 'VND', 'CLP'}
        
        if currency.upper() in no_subunit_currencies:
            # Should be whole numbers
            return float(amount).is_integer()
        
        return True


class MoneyFormatter:
    """Format monetary amounts for display."""
    
    CURRENCY_SYMBOLS = {
        "USD": "$",
        "EUR": "€", 
        "GBP": "£",
        "JPY": "¥",
        "CAD": "C$",
        "AUD": "A$",
        "CHF": "CHF",
        "CNY": "¥",
    }
    
    DECIMAL_PLACES = {
        "JPY": 0,
        "KRW": 0,
        "VND": 0,
        "CLP": 0,
    }
    
    @classmethod
    def format_amount(cls, amount: float, currency: str, show_symbol: bool = True) -> str:
        """Format amount with appropriate currency symbol and decimal places."""
        currency = currency.upper()
        decimal_places = cls.DECIMAL_PLACES.get(currency, 2)
        
        formatted_amount = f"{amount:,.{decimal_places}f}"
        
        if show_symbol:
            symbol = cls.CURRENCY_SYMBOLS.get(currency, currency)
            if currency in ["USD", "CAD", "AUD"]:
                return f"{symbol}{formatted_amount}"
            elif currency in ["EUR", "GBP"]:
                return f"{symbol}{formatted_amount}"
            else:
                return f"{formatted_amount} {symbol}"
        
        return formatted_amount
    
    @classmethod
    def format_with_currency_code(cls, amount: float, currency: str) -> str:
        """Format amount with currency code."""
        currency = currency.upper()
        decimal_places = cls.DECIMAL_PLACES.get(currency, 2)
        formatted_amount = f"{amount:,.{decimal_places}f}"
        
        return f"{formatted_amount} {currency}"