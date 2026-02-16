"""Data loading utilities for the Streamlit application."""

import streamlit as st
import pandas as pd
import numpy as np
import json
from pathlib import Path
import sys
from typing import Dict, Optional

# Add src to path for imports
src_path = Path(__file__).parent.parent.parent / "src"
sys.path.insert(0, str(src_path))

try:
    from ecommerce_pipeline.processors import (
        DataLoader,
        MultiFileLoader,
        DataValidator,
        DataTransformer,
        DataEnricher,
    )
    from ecommerce_pipeline.analytics import MetricsCalculator, FraudDetector
    from ecommerce_pipeline.models import Transaction, Order, Chargeback
except ImportError as e:
    st.error(f"Failed to import pipeline modules: {e}")


@st.cache_data
def load_and_process_data(
    use_sample_data: bool = True,
) -> Optional[Dict[str, pd.DataFrame]]:
    """Load and process data for the dashboard."""

    try:
        if use_sample_data:
            # Generate sample data
            data = generate_sample_data()
        else:
            # Load uploaded files (would be implemented based on file uploads)
            data = load_uploaded_files()

        if not data:
            return None

        # Process the data through the pipeline
        processed_data = process_pipeline_data(data)

        return processed_data

    except Exception as e:
        st.error(f"Error loading data: {str(e)}")
        return None


def generate_sample_data() -> Dict[str, pd.DataFrame]:
    """Generate sample data for demonstration."""

    import random
    from datetime import datetime, timedelta
    from faker import Faker
    import numpy as np

    # Try to load from generated sample data first
    sample_dir = Path(__file__).parent.parent.parent / "data" / "sample"

    if sample_dir.exists():
        try:
            # Load transactions
            tx_file = sample_dir / "transactions.json"
            if tx_file.exists():
                with open(tx_file) as f:
                    transactions_data = json.load(f)
                transactions = pd.DataFrame(transactions_data)

                # Flatten nested payment_method
                if "payment_method" in transactions.columns:
                    transactions["pm_type"] = transactions["payment_method"].apply(
                        lambda x: x.get("type") if isinstance(x, dict) else None
                    )
                    transactions["pm_provider"] = transactions["payment_method"].apply(
                        lambda x: x.get("provider") if isinstance(x, dict) else None
                    )
                    transactions = transactions.drop("payment_method", axis=1)

                # Load orders
                orders_file = sample_dir / "orders.json"
                if orders_file.exists():
                    with open(orders_file) as f:
                        orders_data = json.load(f)
                    orders = pd.DataFrame(orders_data)

                # Load chargebacks
                cb_file = sample_dir / "chargebacks.csv"
                if cb_file.exists():
                    chargebacks = pd.read_csv(cb_file)

                return {
                    "transactions": transactions,
                    "orders": orders if "orders" in dir() else pd.DataFrame(),
                    "chargebacks": chargebacks
                    if "chargebacks" in dir()
                    else pd.DataFrame(),
                }
        except Exception as e:
            print(f"Could not load sample data: {e}")

    # Fall back to generating sample data
    fake = Faker()

    # Generate transactions
    transactions = []
    start_date = datetime.now() - timedelta(days=30)

    for i in range(1000):
        transaction_id = f"tx_{fake.uuid4()[:8]}"
        order_id = f"ord_{fake.uuid4()[:8]}"
        customer_id = f"cust_{fake.uuid4()[:8]}"

        # Random timestamp in the last 30 days
        timestamp = fake.date_time_between(
            start_date=start_date, end_date=datetime.now()
        )

        # Random amount (more small transactions, fewer large ones)
        amount = round(random.lognormvariate(4, 1), 2)

        # Random currency (mostly USD)
        currency = random.choices(["USD", "EUR", "GBP"], weights=[0.8, 0.15, 0.05])[0]

        # Random status (mostly successful)
        status = random.choices(
            ["completed", "failed", "pending"], weights=[0.85, 0.12, 0.03]
        )[0]

        # Random payment method
        pm_type = random.choices(
            ["credit_card", "debit_card", "wallet"], weights=[0.6, 0.3, 0.1]
        )[0]
        pm_provider = random.choice(["visa", "mastercard", "paypal", "stripe"])

        # Error code for failed transactions
        error_code = (
            random.choice(
                ["insufficient_funds", "expired_card", "invalid_cvv", "declined"]
            )
            if status == "failed"
            else None
        )

        transactions.append(
            {
                "transaction_id": transaction_id,
                "order_id": order_id,
                "customer_id": customer_id,
                "timestamp": timestamp,
                "amount": amount,
                "currency": currency,
                "status": status,
                "pm_type": pm_type,
                "pm_provider": pm_provider,
                "error_code": error_code,
            }
        )

    # Generate orders
    orders = []
    for tx in transactions:
        if random.random() < 0.9:  # 90% of transactions have order data
            items = []
            item_count = random.randint(1, 5)

            for _ in range(item_count):
                items.append(
                    {
                        "product_id": f"prod_{fake.uuid4()[:8]}",
                        "quantity": random.randint(1, 3),
                        "unit_price": round(random.uniform(10, 200), 2),
                    }
                )

            payment_status = "paid" if tx["status"] == "completed" else "failed"

            orders.append(
                {
                    "order_id": tx["order_id"],
                    "customer_id": tx["customer_id"],
                    "timestamp": tx["timestamp"],
                    "total_amount": tx["amount"],
                    "currency": tx["currency"],
                    "items": items,
                    "payment_status": payment_status,
                }
            )

    # Generate chargebacks (5% of completed transactions)
    chargebacks = []
    completed_transactions = [tx for tx in transactions if tx["status"] == "completed"]

    for tx in random.sample(
        completed_transactions, int(len(completed_transactions) * 0.05)
    ):
        dispute_date = tx["timestamp"] + timedelta(days=random.randint(1, 60))

        reason_code = random.choices(
            [
                "fraud",
                "authorization",
                "processing_error",
                "consumer_dispute",
                "non_receipt",
                "duplicate_processing",
            ],
            weights=[0.3, 0.2, 0.15, 0.15, 0.1, 0.1],
        )[0]

        status = random.choices(
            ["pending", "resolved", "disputed"], weights=[0.4, 0.4, 0.2]
        )[0]

        resolution_date = (
            dispute_date + timedelta(days=random.randint(1, 90))
            if status == "resolved"
            else None
        )

        chargebacks.append(
            {
                "transaction_id": tx["transaction_id"],
                "dispute_date": dispute_date,
                "amount": tx["amount"],
                "reason_code": reason_code,
                "status": status,
                "resolution_date": resolution_date,
            }
        )

    return {
        "transactions": pd.DataFrame(transactions),
        "orders": pd.DataFrame(orders),
        "chargebacks": pd.DataFrame(chargebacks),
    }


def load_uploaded_files() -> Optional[Dict[str, pd.DataFrame]]:
    """Load data from uploaded files."""
    # This would be implemented to handle actual file uploads
    # For now, return None to use sample data
    return None


def process_pipeline_data(data: Dict[str, pd.DataFrame]) -> Dict[str, pd.DataFrame]:
    """Process raw data through the analytics pipeline."""

    # First, convert raw data to ensure no Period/Interval types
    data = convert_to_serializable(data)
    processed_data = data.copy()

    try:
        # Data transformation
        transformer = DataTransformer()

        if "transactions" in data:
            processed_data["transactions"] = transformer.process(data["transactions"])

        # Data enrichment
        enricher = DataEnricher()

        if "transactions" in processed_data:
            enriched_transactions = enricher.process(processed_data["transactions"])
            processed_data["enriched_transactions"] = enriched_transactions

        # Add risk scoring
        if "enriched_transactions" in processed_data:
            risk_data = add_risk_scoring(processed_data["enriched_transactions"])
            processed_data["enriched_transactions"] = risk_data

        # Convert non-serializable types to strings
        processed_data = convert_to_serializable(processed_data)

        return processed_data

    except Exception as e:
        st.warning(f"Pipeline processing failed: {e}. Using raw data.")
        return data


def convert_to_serializable(data: Dict[str, pd.DataFrame]) -> Dict[str, pd.DataFrame]:
    """Convert pandas types that aren't JSON serializable."""
    import warnings

    warnings.filterwarnings("ignore")

    for key, df in data.items():
        for col in df.columns:
            try:
                col_dtype = str(df[col].dtype)
                # Convert period objects to strings
                if "period" in col_dtype:
                    df[col] = df[col].astype(str)
                # Convert categorical to strings
                elif df[col].dtype.name == "category":
                    df[col] = df[col].astype(str)
                # Convert timedelta to seconds
                elif df[col].dtype.name == "timedelta64[ns]":
                    df[col] = df[col].dt.total_seconds()
                # Convert interval to strings
                elif "interval" in df[col].dtype.name:
                    df[col] = df[col].astype(str)
                # Convert any remaining object types that might have periods/intervals
                elif df[col].dtype == "object":
                    df[col] = df[col].apply(lambda x: str(x) if x is not None else x)
            except:
                pass
        data[key] = df
    return data


def add_risk_scoring(df: pd.DataFrame) -> pd.DataFrame:
    """Add basic risk scoring to transaction data."""

    df_scored = df.copy()

    # Simple risk scoring based on available data
    risk_score = pd.Series(0.0, index=df.index)

    # Amount-based risk
    if "amount" in df.columns:
        amounts = pd.to_numeric(df["amount"], errors="coerce").fillna(0)
        high_amount_threshold = amounts.quantile(0.95)
        risk_score += (amounts > high_amount_threshold).astype(float) * 0.3

    # Time-based risk
    if "timestamp" in df.columns:
        df_scored["timestamp"] = pd.to_datetime(df_scored["timestamp"], errors="coerce")
        df_scored["hour"] = df_scored["timestamp"].dt.hour

        # Higher risk for unusual hours
        unusual_hours = (df_scored["hour"] < 6) | (df_scored["hour"] > 22)
        risk_score += unusual_hours.astype(float) * 0.2

    # Status-based risk
    if "status" in df.columns:
        failed_tx = df["status"] == "failed"
        risk_score += failed_tx.astype(float) * 0.4

    # Payment method risk
    if "pm_type" in df.columns:
        wallet_risk = df["pm_type"] == "wallet"
        risk_score += wallet_risk.astype(float) * 0.1

    # Normalize risk score
    df_scored["risk_score"] = np.clip(risk_score, 0, 1)

    # Risk categories
    df_scored["risk_category"] = pd.cut(
        df_scored["risk_score"],
        bins=[0, 0.3, 0.7, 1.0],
        labels=["low", "medium", "high"],
        include_lowest=True,
    )

    # Add some anomaly flags
    df_scored["amount_anomaly"] = False
    df_scored["time_anomaly"] = False
    df_scored["has_anomaly"] = False

    if "amount" in df.columns:
        amounts = pd.to_numeric(df["amount"], errors="coerce").fillna(0)
        Q1 = amounts.quantile(0.25)
        Q3 = amounts.quantile(0.75)
        IQR = Q3 - Q1
        lower_bound = Q1 - 1.5 * IQR
        upper_bound = Q3 + 1.5 * IQR

        df_scored["amount_anomaly"] = (amounts < lower_bound) | (amounts > upper_bound)

    if "hour" in df_scored.columns:
        df_scored["time_anomaly"] = df_scored["hour"].between(2, 5)

    df_scored["has_anomaly"] = df_scored["amount_anomaly"] | df_scored["time_anomaly"]

    return df_scored


def validate_data_structure(data: Dict[str, pd.DataFrame]) -> bool:
    """Validate that the loaded data has the expected structure."""

    required_columns = {
        "transactions": ["transaction_id", "timestamp", "amount", "status"],
        "orders": ["order_id", "customer_id", "total_amount"],
        "chargebacks": ["transaction_id", "dispute_date", "amount"],
    }

    for data_type, columns in required_columns.items():
        if data_type in data:
            df = data[data_type]
            missing_columns = set(columns) - set(df.columns)
            if missing_columns:
                st.warning(f"Missing columns in {data_type}: {missing_columns}")
                return False

    return True


def get_data_summary(data: Dict[str, pd.DataFrame]) -> Dict[str, Dict[str, any]]:
    """Get summary information about the loaded data."""

    summary = {}

    for name, df in data.items():
        summary[name] = {
            "record_count": len(df),
            "columns": list(df.columns),
            "date_range": None,
            "memory_usage": df.memory_usage(deep=True).sum(),
        }

        # Add date range if timestamp column exists
        if "timestamp" in df.columns:
            dates = pd.to_datetime(df["timestamp"], errors="coerce").dropna()
            if not dates.empty:
                summary[name]["date_range"] = {
                    "start": dates.min(),
                    "end": dates.max(),
                    "days": (dates.max() - dates.min()).days,
                }

    return summary
