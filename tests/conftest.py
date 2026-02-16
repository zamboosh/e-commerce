"""Pytest configuration and shared fixtures."""

import pytest
import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path
import tempfile
import shutil
import json
import csv
import sys

# Add src to path
src_path = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(src_path))

from ecommerce_pipeline.models import Transaction, Order, Chargeback
from ecommerce_pipeline.processors import DataLoader, DataValidator, DataTransformer
from ecommerce_pipeline.analytics import MetricsCalculator, FraudDetector


@pytest.fixture(scope="session")
def sample_transactions_data():
    """Sample transaction data for testing."""
    return [
        {
            "transaction_id": "tx_001",
            "order_id": "ord_001", 
            "timestamp": "2024-01-15T14:30:00Z",
            "amount": 150.00,
            "currency": "USD",
            "status": "completed",
            "payment_method": {
                "type": "credit_card",
                "provider": "visa"
            },
            "error_code": None
        },
        {
            "transaction_id": "tx_002",
            "order_id": "ord_002",
            "timestamp": "2024-01-15T15:45:00Z", 
            "amount": 75.50,
            "currency": "USD",
            "status": "failed",
            "payment_method": {
                "type": "debit_card",
                "provider": "mastercard"
            },
            "error_code": "insufficient_funds"
        },
        {
            "transaction_id": "tx_003",
            "order_id": "ord_003",
            "timestamp": "2024-01-16T09:15:00Z",
            "amount": 299.99,
            "currency": "EUR", 
            "status": "completed",
            "payment_method": {
                "type": "wallet",
                "provider": "paypal"
            },
            "error_code": None
        }
    ]


@pytest.fixture(scope="session")
def sample_orders_data():
    """Sample order data for testing."""
    return [
        {
            "order_id": "ord_001",
            "customer_id": "cust_001",
            "timestamp": "2024-01-15T14:30:00Z",
            "total_amount": 150.00,
            "currency": "USD",
            "items": [
                {
                    "product_id": "prod_001",
                    "quantity": 2,
                    "unit_price": 75.00
                }
            ],
            "payment_status": "paid"
        },
        {
            "order_id": "ord_002", 
            "customer_id": "cust_002",
            "timestamp": "2024-01-15T15:45:00Z",
            "total_amount": 75.50,
            "currency": "USD",
            "items": [
                {
                    "product_id": "prod_002",
                    "quantity": 1,
                    "unit_price": 75.50
                }
            ],
            "payment_status": "failed"
        }
    ]


@pytest.fixture(scope="session") 
def sample_chargebacks_data():
    """Sample chargeback data for testing."""
    return [
        {
            "transaction_id": "tx_001",
            "dispute_date": "2024-01-20",
            "amount": 150.00,
            "reason_code": "fraud",
            "status": "pending",
            "resolution_date": None
        },
        {
            "transaction_id": "tx_003",
            "dispute_date": "2024-01-25", 
            "amount": 299.99,
            "reason_code": "consumer_dispute",
            "status": "resolved",
            "resolution_date": "2024-02-10"
        }
    ]


@pytest.fixture
def sample_transactions_df(sample_transactions_data):
    """Sample transactions as pandas DataFrame."""
    return pd.DataFrame(sample_transactions_data)


@pytest.fixture
def sample_orders_df(sample_orders_data):
    """Sample orders as pandas DataFrame."""
    return pd.DataFrame(sample_orders_data)


@pytest.fixture
def sample_chargebacks_df(sample_chargebacks_data):
    """Sample chargebacks as pandas DataFrame.""" 
    return pd.DataFrame(sample_chargebacks_data)


@pytest.fixture
def temp_data_dir():
    """Temporary directory for test data files."""
    temp_dir = tempfile.mkdtemp()
    yield Path(temp_dir)
    shutil.rmtree(temp_dir)


@pytest.fixture
def sample_json_file(temp_data_dir, sample_transactions_data):
    """Sample JSON file with transaction data."""
    file_path = temp_data_dir / "transactions.json"
    with open(file_path, 'w') as f:
        json.dump(sample_transactions_data, f)
    return file_path


@pytest.fixture
def sample_csv_file(temp_data_dir, sample_chargebacks_data):
    """Sample CSV file with chargeback data."""
    file_path = temp_data_dir / "chargebacks.csv"
    
    fieldnames = ['transaction_id', 'dispute_date', 'amount', 'reason_code', 'status', 'resolution_date']
    with open(file_path, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(sample_chargebacks_data)
    
    return file_path


@pytest.fixture
def data_loader():
    """Data loader instance."""
    return DataLoader


@pytest.fixture
def data_validator():
    """Data validator instance."""
    return DataValidator


@pytest.fixture 
def data_transformer():
    """Data transformer instance."""
    return DataTransformer()


@pytest.fixture
def metrics_calculator():
    """Metrics calculator instance."""
    return MetricsCalculator()


@pytest.fixture
def fraud_detector():
    """Fraud detector instance."""
    return FraudDetector()


@pytest.fixture
def invalid_transaction_data():
    """Invalid transaction data for testing validation."""
    return [
        {
            "transaction_id": "",  # Invalid - empty
            "order_id": "ord_001",
            "timestamp": "invalid-date",  # Invalid timestamp
            "amount": -100.00,  # Invalid - negative
            "currency": "INVALID",  # Invalid currency
            "status": "invalid_status",  # Invalid status
            "payment_method": {
                "type": "invalid_type",  # Invalid payment method
                "provider": "visa"
            },
            "error_code": None
        }
    ]


@pytest.fixture
def large_dataset():
    """Large dataset for performance testing."""
    import random
    from faker import Faker
    
    fake = Faker()
    transactions = []
    
    for i in range(1000):
        transaction = {
            "transaction_id": f"tx_{i:06d}",
            "order_id": f"ord_{i:06d}",
            "timestamp": fake.date_time_between(start_date='-30d', end_date='now').isoformat(),
            "amount": round(random.uniform(10, 1000), 2),
            "currency": random.choice(["USD", "EUR", "GBP"]),
            "status": random.choice(["completed", "failed", "pending"]),
            "payment_method": {
                "type": random.choice(["credit_card", "debit_card", "wallet"]),
                "provider": random.choice(["visa", "mastercard", "paypal"])
            },
            "error_code": random.choice([None, "declined", "insufficient_funds"])
        }
        transactions.append(transaction)
    
    return pd.DataFrame(transactions)


@pytest.fixture
def mock_enriched_data(sample_transactions_df):
    """Mock enriched transaction data with risk scores."""
    df = sample_transactions_df.copy()
    
    # Add risk scoring columns
    df['risk_score'] = [0.2, 0.8, 0.3]  # Low, high, low risk
    df['risk_category'] = ['low', 'high', 'low']
    df['amount_anomaly'] = [False, True, False]
    df['time_anomaly'] = [False, False, True]
    df['has_anomaly'] = [False, True, True]
    
    # Add customer data
    df['customer_id'] = ['cust_001', 'cust_002', 'cust_003']
    
    return df


@pytest.fixture(autouse=True)
def setup_logging():
    """Setup logging for tests."""
    import logging
    logging.basicConfig(level=logging.DEBUG)


class MockS3Client:
    """Mock S3 client for testing."""
    
    def __init__(self):
        self.objects = {}
    
    def put_object(self, Bucket, Key, Body):
        self.objects[f"{Bucket}/{Key}"] = Body
    
    def get_object(self, Bucket, Key):
        return {'Body': self.objects[f"{Bucket}/{Key}"]}


class MockRDSClient:
    """Mock RDS client for testing."""
    
    def __init__(self):
        self.data = {}
    
    def execute_query(self, query, params=None):
        return []


@pytest.fixture
def mock_s3_client():
    """Mock S3 client."""
    return MockS3Client()


@pytest.fixture
def mock_rds_client():
    """Mock RDS client."""
    return MockRDSClient()


# Pytest markers for test categorization
pytest_plugins = []

def pytest_configure(config):
    """Configure pytest markers."""
    config.addinivalue_line("markers", "unit: Unit tests")
    config.addinivalue_line("markers", "integration: Integration tests") 
    config.addinivalue_line("markers", "slow: Slow tests")
    config.addinivalue_line("markers", "performance: Performance tests")