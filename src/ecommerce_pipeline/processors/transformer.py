"""Data transformation processor for e-commerce data."""

from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
from decimal import Decimal
import pandas as pd

from .base_processor import BaseProcessor, DataFrameProcessor, ProcessingError
from ..models import Transaction, Order, Chargeback
from ..utils.currency import CurrencyConverter
from ..utils.datetime_utils import DateTimeProcessor


class DataTransformer(DataFrameProcessor):
    """Transform and normalize e-commerce data."""

    def __init__(self, base_currency: str = "USD"):
        super().__init__("DataTransformer")
        self.base_currency = base_currency
        self.currency_converter = CurrencyConverter(base_currency)
        self.datetime_processor = DateTimeProcessor()

    def process(self, data: pd.DataFrame) -> pd.DataFrame:
        """Transform the input DataFrame."""
        if not isinstance(data, pd.DataFrame):
            raise ProcessingError("Invalid input: expected pandas DataFrame")

        if data is None or data.empty:
            raise ProcessingError("Invalid input data for transformation")

        df = data.copy()

        # Flatten nested dictionaries in columns (like payment_method)
        df = self._flatten_nested_columns(df)

        self.logger.info(
            "Starting data transformation",
            input_shape=df.shape,
            base_currency=self.base_currency,
        )

        # Apply transformations
        df = self._normalize_timestamps(df)
        df = self._normalize_currencies(df)
        df = self._normalize_amounts(df)
        df = self._add_computed_fields(df)
        df = self.clean_dataframe(df)

        self.logger.info(
            "Data transformation completed",
            output_shape=df.shape,
            transformation_rate=f"{len(df) / len(data) * 100:.2f}%",
        )

        return df

    def _flatten_nested_columns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Flatten nested dictionary columns into separate columns."""
        for col in df.columns:
            if df[col].dtype == "object":
                # Check if column contains dictionaries
                sample = df[col].dropna().head(1)
                if not sample.empty and isinstance(sample.iloc[0], dict):
                    # Flatten the dictionary
                    for key in sample.iloc[0].keys():
                        new_col = f"{col}_{key}"
                        df[new_col] = df[col].apply(
                            lambda x: x.get(key) if isinstance(x, dict) else None
                        )
                    # Drop original nested column
                    df = df.drop(columns=[col])
        return df

    def _normalize_timestamps(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normalize timestamp columns."""
        timestamp_columns = ["timestamp", "dispute_date", "resolution_date"]

        for col in timestamp_columns:
            if col in df.columns:
                try:
                    df[col] = pd.to_datetime(df[col], errors="coerce")

                    # Add timezone if missing (assume UTC)
                    if df[col].dt.tz is None:
                        df[col] = df[col].dt.tz_localize("UTC")

                    self.logger.debug(f"Normalized timestamp column: {col}")

                except Exception as e:
                    self.logger.warning(
                        f"Failed to normalize timestamp column: {col}", error=str(e)
                    )

        return df

    def _normalize_currencies(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normalize currency codes and convert amounts."""
        if "currency" not in df.columns:
            return df

        # Standardize currency codes
        df["currency"] = df["currency"].str.upper().str.strip()

        # Add normalized amount in base currency
        if "amount" in df.columns:
            df["amount_usd"] = df.apply(
                lambda row: self.currency_converter.convert_to_base(
                    float(row["amount"]), row["currency"]
                ),
                axis=1,
            )

        return df

    def _normalize_amounts(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normalize monetary amounts."""
        amount_columns = ["amount", "total_amount", "unit_price"]

        for col in amount_columns:
            if col in df.columns:
                # Convert to numeric, handling any string values
                df[col] = pd.to_numeric(df[col], errors="coerce")

                # Round to 2 decimal places for monetary precision
                df[col] = df[col].round(2)

                # Remove negative amounts (likely data errors)
                negative_count = (df[col] < 0).sum()
                if negative_count > 0:
                    self.logger.warning(
                        f"Found {negative_count} negative amounts in {col}, setting to 0"
                    )
                    df[col] = df[col].clip(lower=0)

        return df

    def _add_computed_fields(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add computed fields for analysis."""
        # Add date components for time-based analysis
        if "timestamp" in df.columns:
            df["date"] = df["timestamp"].dt.date
            df["hour"] = df["timestamp"].dt.hour
            df["day_of_week"] = df["timestamp"].dt.dayofweek
            df["month"] = df["timestamp"].dt.month
            df["year"] = df["timestamp"].dt.year

        # Add transaction categorization
        if "amount" in df.columns:
            df["amount_category"] = pd.cut(
                df["amount"],
                bins=[0, 50, 200, 1000, float("inf")],
                labels=["small", "medium", "large", "extra_large"],
                include_lowest=True,
            )

        # Add success indicators
        if "status" in df.columns:
            df["is_successful"] = df["status"] == "completed"

        return df


class TransactionTransformer(DataTransformer):
    """Specialized transformer for transaction data."""

    def process(self, transactions_df: pd.DataFrame) -> pd.DataFrame:
        """Transform transaction data with specific business logic."""
        df = super().process(transactions_df)

        # Add transaction-specific fields
        df = self._add_payment_method_analysis(df)
        df = self._add_fraud_indicators(df)
        df = self._calculate_processing_metrics(df)

        return df

    def _add_payment_method_analysis(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add payment method analysis fields."""
        if "payment_method" in df.columns:
            # Extract payment method details if nested
            payment_method_data = pd.json_normalize(df["payment_method"])
            df = pd.concat([df, payment_method_data.add_prefix("pm_")], axis=1)

        return df

    def _add_fraud_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add fraud risk indicators."""
        # High-value transaction indicator
        df["is_high_value"] = df["amount"] >= 1000

        # Failed transaction indicator
        df["is_failed"] = df["status"] == "failed"

        # Velocity analysis (transactions per customer per hour)
        if "customer_id" in df.columns and "timestamp" in df.columns:
            df["hour_bucket"] = df["timestamp"].dt.floor("H")
            velocity_stats = (
                df.groupby(["customer_id", "hour_bucket"])
                .size()
                .reset_index(name="hourly_tx_count")
            )
            df = df.merge(velocity_stats, on=["customer_id", "hour_bucket"], how="left")
            df["is_high_velocity"] = df["hourly_tx_count"] >= 5

        return df

    def _calculate_processing_metrics(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate processing performance metrics."""
        # Add processing time if available
        if "created_at" in df.columns and "timestamp" in df.columns:
            df["processing_time"] = (
                df["timestamp"] - df["created_at"]
            ).dt.total_seconds()

        return df


class OrderTransformer(DataTransformer):
    """Specialized transformer for order data."""

    def process(self, orders_df: pd.DataFrame) -> pd.DataFrame:
        """Transform order data with specific business logic."""
        df = super().process(orders_df)

        # Add order-specific fields
        df = self._process_order_items(df)
        df = self._calculate_order_metrics(df)

        return df

    def _process_order_items(self, df: pd.DataFrame) -> pd.DataFrame:
        """Process order items data."""
        if "items" in df.columns:
            # Extract item statistics
            df["item_count"] = df["items"].apply(
                lambda x: len(x) if isinstance(x, list) else 0
            )

            # Calculate average item price
            df["avg_item_price"] = df.apply(
                lambda row: row["total_amount"] / row["item_count"]
                if row["item_count"] > 0
                else 0,
                axis=1,
            )

        return df

    def _calculate_order_metrics(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate order-level metrics."""
        # Order size categorization
        if "total_amount" in df.columns:
            df["order_size"] = pd.cut(
                df["total_amount"],
                bins=[0, 100, 500, 2000, float("inf")],
                labels=["small", "medium", "large", "enterprise"],
                include_lowest=True,
            )

        return df


class ChargebackTransformer(DataTransformer):
    """Specialized transformer for chargeback data."""

    def process(self, chargebacks_df: pd.DataFrame) -> pd.DataFrame:
        """Transform chargeback data with specific business logic."""
        df = super().process(chargebacks_df)

        # Add chargeback-specific fields
        df = self._calculate_dispute_metrics(df)
        df = self._add_resolution_analysis(df)

        return df

    def _calculate_dispute_metrics(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate dispute-related metrics."""
        if "dispute_date" in df.columns:
            # Days since dispute
            df["days_since_dispute"] = (
                datetime.now().date() - df["dispute_date"].dt.date
            ).dt.days

            # Age category
            df["dispute_age_category"] = pd.cut(
                df["days_since_dispute"],
                bins=[0, 30, 90, 180, float("inf")],
                labels=["new", "active", "aging", "old"],
                include_lowest=True,
            )

        return df

    def _add_resolution_analysis(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add resolution analysis fields."""
        if "resolution_date" in df.columns and "dispute_date" in df.columns:
            # Calculate resolution time
            df["resolution_days"] = (df["resolution_date"] - df["dispute_date"]).dt.days

            # Resolution efficiency
            df["quick_resolution"] = df["resolution_days"] <= 30

        return df


class DataEnricher(BaseProcessor[Dict[str, pd.DataFrame]]):
    """Enrich data by joining multiple sources."""

    def __init__(self):
        super().__init__("DataEnricher")

    def process(self, data_sources: Dict[str, pd.DataFrame]) -> Dict[str, pd.DataFrame]:
        """Enrich data by joining different sources."""
        enriched_data = {}

        # Enrich transactions with order data
        if "transactions" in data_sources and "orders" in data_sources:
            enriched_data["enriched_transactions"] = (
                self._enrich_transactions_with_orders(
                    data_sources["transactions"], data_sources["orders"]
                )
            )

        # Enrich chargebacks with transaction data
        if "chargebacks" in data_sources and "transactions" in data_sources:
            enriched_data["enriched_chargebacks"] = (
                self._enrich_chargebacks_with_transactions(
                    data_sources["chargebacks"], data_sources["transactions"]
                )
            )

        # Create comprehensive dataset
        if len(enriched_data) >= 2:
            enriched_data["comprehensive"] = self._create_comprehensive_dataset(
                enriched_data
            )

        return enriched_data

    def _enrich_transactions_with_orders(
        self, transactions_df: pd.DataFrame, orders_df: pd.DataFrame
    ) -> pd.DataFrame:
        """Enrich transactions with order information."""
        enriched = transactions_df.merge(
            orders_df.add_prefix("order_"),
            left_on="order_id",
            right_on="order_order_id",
            how="left",
        )

        # Add analysis fields
        enriched["amount_matches_order"] = (
            abs(enriched["amount"] - enriched["order_total_amount"]) <= 0.01
        )

        return enriched

    def _enrich_chargebacks_with_transactions(
        self, chargebacks_df: pd.DataFrame, transactions_df: pd.DataFrame
    ) -> pd.DataFrame:
        """Enrich chargebacks with transaction information."""
        enriched = chargebacks_df.merge(
            transactions_df.add_prefix("tx_"),
            left_on="transaction_id",
            right_on="tx_transaction_id",
            how="left",
        )

        # Add analysis fields
        enriched["chargeback_rate"] = enriched["amount"] / enriched["tx_amount"]

        return enriched

    def _create_comprehensive_dataset(
        self, enriched_sources: Dict[str, pd.DataFrame]
    ) -> pd.DataFrame:
        """Create a comprehensive dataset for analysis."""
        # Start with enriched transactions as the base
        if "enriched_transactions" in enriched_sources:
            base_df = enriched_sources["enriched_transactions"].copy()

            # Add chargeback information
            if "enriched_chargebacks" in enriched_sources:
                chargeback_summary = (
                    enriched_sources["enriched_chargebacks"]
                    .groupby("transaction_id")
                    .agg(
                        {"amount": "sum", "dispute_date": "min", "reason_code": "first"}
                    )
                    .add_prefix("chargeback_")
                )

                base_df = base_df.merge(
                    chargeback_summary,
                    left_on="transaction_id",
                    right_index=True,
                    how="left",
                )

                base_df["has_chargeback"] = base_df["chargeback_amount"].notna()

            return base_df

        return pd.DataFrame()
