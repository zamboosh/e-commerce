"""
E-commerce Data Pipeline

A comprehensive financial data processing pipeline for e-commerce platforms
with fraud detection, analytics, and real-time reporting capabilities.
"""

__version__ = "1.0.0"
__author__ = "Data Engineering Team"
__email__ = "data@ecommerce.com"

from .config.settings import get_settings
from .models import Transaction, Order, Chargeback
from .processors import BaseProcessor
from .analytics import MetricsCalculator

__all__ = [
    "get_settings",
    "Transaction", 
    "Order", 
    "Chargeback",
    "BaseProcessor",
    "MetricsCalculator",
]