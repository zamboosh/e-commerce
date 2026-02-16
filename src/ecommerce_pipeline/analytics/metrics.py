"""Business metrics calculation engine."""

from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
from decimal import Decimal
import pandas as pd
import numpy as np

from ..processors.base_processor import DataFrameProcessor, ProcessingError
from ..utils.exceptions import AnalyticsError
from ..utils.currency import CurrencyConverter


class BusinessMetrics:
    """Container for business metrics results."""

    def __init__(self):
        self.transaction_metrics: Dict[str, Any] = {}
        self.payment_metrics: Dict[str, Any] = {}
        self.chargeback_metrics: Dict[str, Any] = {}
        self.customer_metrics: Dict[str, Any] = {}
        self.temporal_metrics: Dict[str, Any] = {}
        self.risk_metrics: Dict[str, Any] = {}

    def to_dict(self) -> Dict[str, Any]:
        """Convert metrics to dictionary."""
        return {
            "transaction_metrics": self.transaction_metrics,
            "payment_metrics": self.payment_metrics,
            "chargeback_metrics": self.chargeback_metrics,
            "customer_metrics": self.customer_metrics,
            "temporal_metrics": self.temporal_metrics,
            "risk_metrics": self.risk_metrics,
        }

    def get_summary(self) -> Dict[str, Any]:
        """Get high-level summary of key metrics."""
        return {
            "total_transaction_volume": self.transaction_metrics.get("total_volume", 0),
            "total_transaction_count": self.transaction_metrics.get("total_count", 0),
            "success_rate": self.transaction_metrics.get("success_rate", 0),
            "chargeback_rate": self.chargeback_metrics.get("chargeback_rate", 0),
            "avg_transaction_amount": self.transaction_metrics.get("avg_amount", 0),
            "unique_customers": self.customer_metrics.get("unique_count", 0),
        }


class MetricsCalculator(DataFrameProcessor):
    """Calculate comprehensive business metrics from e-commerce data."""

    def __init__(self, base_currency: str = "USD"):
        super().__init__("MetricsCalculator")
        self.base_currency = base_currency
        self.currency_converter = CurrencyConverter(base_currency)

    def process(self, data: Dict[str, pd.DataFrame]) -> BusinessMetrics:
        """Calculate metrics from multiple data sources."""
        if not data:
            raise AnalyticsError("No data provided for metrics calculation")

        metrics = BusinessMetrics()

        try:
            # Transaction metrics
            if "transactions" in data or "enriched_transactions" in data:
                tx_data = data.get("enriched_transactions", data.get("transactions"))
                metrics.transaction_metrics = self._calculate_transaction_metrics(
                    tx_data
                )

            # Payment method metrics
            if "transactions" in data:
                metrics.payment_metrics = self._calculate_payment_metrics(
                    data["transactions"]
                )

            # Chargeback metrics
            if "chargebacks" in data and "transactions" in data:
                metrics.chargeback_metrics = self._calculate_chargeback_metrics(
                    data["chargebacks"], data["transactions"]
                )

            # Customer metrics
            if "enriched_transactions" in data or (
                "transactions" in data and "orders" in data
            ):
                customer_data = data.get(
                    "enriched_transactions", data.get("transactions")
                )
                metrics.customer_metrics = self._calculate_customer_metrics(
                    customer_data
                )

            # Temporal metrics
            for dataset_name, dataset in data.items():
                if "timestamp" in dataset.columns:
                    metrics.temporal_metrics[dataset_name] = (
                        self._calculate_temporal_metrics(dataset)
                    )
                    break  # Use first dataset with timestamps

            # Risk metrics
            if "enriched_transactions" in data:
                metrics.risk_metrics = self._calculate_risk_metrics(
                    data["enriched_transactions"]
                )

            self.logger.info(
                "Business metrics calculation completed",
                metrics_summary=metrics.get_summary(),
            )
            return metrics

        except Exception as e:
            raise AnalyticsError(
                f"Failed to calculate business metrics: {e}",
                details={"data_keys": list(data.keys())},
            )

    def _calculate_transaction_metrics(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Calculate transaction-level metrics."""
        if df.empty:
            return {}

        # Basic volume and count metrics
        total_count = len(df)
        successful_txs = (
            df[df["status"] == "completed"] if "status" in df.columns else df
        )
        failed_txs = (
            df[df["status"] == "failed"] if "status" in df.columns else pd.DataFrame()
        )

        # Amount calculations
        amount_col = "amount_usd" if "amount_usd" in df.columns else "amount"

        metrics = {
            "total_count": total_count,
            "successful_count": len(successful_txs),
            "failed_count": len(failed_txs),
            "success_rate": len(successful_txs) / total_count * 100
            if total_count > 0
            else 0,
            "failure_rate": len(failed_txs) / total_count * 100
            if total_count > 0
            else 0,
        }

        if amount_col in df.columns:
            amounts = pd.to_numeric(df[amount_col], errors="coerce").dropna()

            # Currency conversion if needed
            if "currency" in df.columns and self.base_currency:
                for idx, row in df.iterrows():
                    currency = row.get("currency", "USD")
                    if currency and currency != self.base_currency:
                        amount = row.get(amount_col)
                        if amount is not None:
                            converted = self.currency_converter.convert_to_base(
                                float(amount), currency
                            )
                            df.at[idx, amount_col] = float(converted)

                # Refresh amounts after conversion
                amounts = pd.to_numeric(df[amount_col], errors="coerce").dropna()

            successful_amounts = (
                pd.to_numeric(successful_txs[amount_col], errors="coerce").dropna()
                if len(successful_txs) > 0
                else pd.Series([])
            )

            metrics.update(
                {
                    "total_volume": float(amounts.sum()),
                    "successful_volume": float(successful_amounts.sum())
                    if len(successful_amounts) > 0
                    else 0,
                    "avg_amount": float(amounts.mean()) if len(amounts) > 0 else 0,
                    "median_amount": float(amounts.median()) if len(amounts) > 0 else 0,
                    "min_amount": float(amounts.min()) if len(amounts) > 0 else 0,
                    "max_amount": float(amounts.max()) if len(amounts) > 0 else 0,
                    "amount_std": float(amounts.std()) if len(amounts) > 0 else 0,
                }
            )

            # Percentiles
            if len(amounts) > 0:
                percentiles = amounts.quantile([0.25, 0.5, 0.75, 0.9, 0.95, 0.99])
                metrics.update(
                    {
                        "p25_amount": float(percentiles[0.25]),
                        "p50_amount": float(percentiles[0.5]),
                        "p75_amount": float(percentiles[0.75]),
                        "p90_amount": float(percentiles[0.9]),
                        "p95_amount": float(percentiles[0.95]),
                        "p99_amount": float(percentiles[0.99]),
                    }
                )

        # Transaction size distribution
        if "amount_category" in df.columns:
            size_dist = df["amount_category"].value_counts(normalize=True) * 100
            metrics["size_distribution"] = size_dist.to_dict()

        return metrics

    def _calculate_payment_metrics(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Calculate payment method performance metrics."""
        if df.empty or "pm_type" not in df.columns:
            return {}

        payment_stats = df.groupby("pm_type").agg(
            {
                "transaction_id": "count",
                "amount": ["sum", "mean"] if "amount" in df.columns else "count",
                "status": lambda x: (x == "completed").sum()
                if "status" in df.columns
                else len(x),
            }
        )

        # Flatten column names
        payment_stats.columns = [
            "_".join(col).strip() if isinstance(col, tuple) else col
            for col in payment_stats.columns
        ]

        # Calculate success rates
        if "status_<lambda>" in payment_stats.columns:
            payment_stats["success_rate"] = (
                payment_stats["status_<lambda>"]
                / payment_stats["transaction_id_count"]
                * 100
            ).round(2)

        metrics = {
            "by_payment_method": payment_stats.to_dict("index"),
            "most_popular_method": df["pm_type"].mode().iloc[0]
            if len(df["pm_type"].mode()) > 0
            else None,
        }

        # Add provider analysis if available
        if "pm_provider" in df.columns:
            provider_stats = df.groupby(["pm_type", "pm_provider"]).agg(
                {
                    "transaction_id": "count",
                    "status": lambda x: (x == "completed").sum()
                    if "status" in df.columns
                    else len(x),
                }
            )

            if "status" in provider_stats.columns:
                provider_stats["success_rate"] = (
                    provider_stats["status"] / provider_stats["transaction_id"] * 100
                ).round(2)

            metrics["by_provider"] = provider_stats.to_dict("index")

        return metrics

    def _calculate_chargeback_metrics(
        self, chargebacks_df: pd.DataFrame, transactions_df: pd.DataFrame
    ) -> Dict[str, Any]:
        """Calculate chargeback-related metrics."""
        if chargebacks_df.empty or transactions_df.empty:
            return {}

        # Basic chargeback metrics
        total_chargebacks = len(chargebacks_df)
        total_transactions = len(transactions_df)

        metrics = {
            "total_chargebacks": total_chargebacks,
            "chargeback_rate": (total_chargebacks / total_transactions * 100)
            if total_transactions > 0
            else 0,
        }

        # Amount-based metrics
        if "amount" in chargebacks_df.columns:
            chargeback_amounts = pd.to_numeric(
                chargebacks_df["amount"], errors="coerce"
            ).dropna()
            metrics.update(
                {
                    "total_chargeback_amount": float(chargeback_amounts.sum()),
                    "avg_chargeback_amount": float(chargeback_amounts.mean())
                    if len(chargeback_amounts) > 0
                    else 0,
                }
            )

        # Reason code analysis
        if "reason_code" in chargebacks_df.columns:
            reason_dist = chargebacks_df["reason_code"].value_counts()
            metrics["chargeback_reasons"] = reason_dist.to_dict()
            metrics["top_reason"] = (
                reason_dist.index[0] if len(reason_dist) > 0 else None
            )

        # Status analysis
        if "status" in chargebacks_df.columns:
            status_dist = chargebacks_df["status"].value_counts()
            metrics["chargeback_status_distribution"] = status_dist.to_dict()

        # Resolution time analysis
        if all(
            col in chargebacks_df.columns for col in ["dispute_date", "resolution_date"]
        ):
            resolved_chargebacks = chargebacks_df.dropna(
                subset=["resolution_date"]
            ).copy()
            if not resolved_chargebacks.empty:
                resolved_chargebacks.loc[:, "resolution_days"] = (
                    pd.to_datetime(resolved_chargebacks["resolution_date"])
                    - pd.to_datetime(resolved_chargebacks["dispute_date"])
                ).dt.days

                metrics["avg_resolution_days"] = float(
                    resolved_chargebacks["resolution_days"].mean()
                )
                metrics["median_resolution_days"] = float(
                    resolved_chargebacks["resolution_days"].median()
                )

        return metrics

    def _calculate_customer_metrics(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Calculate customer behavior metrics."""
        if df.empty or "customer_id" not in df.columns:
            return {}

        unique_customers = df["customer_id"].nunique()
        total_transactions = len(df)

        metrics = {
            "unique_count": unique_customers,
            "avg_transactions_per_customer": total_transactions / unique_customers
            if unique_customers > 0
            else 0,
        }

        # Customer spending analysis
        if "amount" in df.columns:
            customer_spending = df.groupby("customer_id")["amount"].agg(
                ["sum", "count", "mean"]
            )

            metrics.update(
                {
                    "avg_customer_lifetime_value": float(
                        customer_spending["sum"].mean()
                    ),
                    "median_customer_lifetime_value": float(
                        customer_spending["sum"].median()
                    ),
                    "avg_customer_transaction_frequency": float(
                        customer_spending["count"].mean()
                    ),
                    "customer_spend_distribution": {
                        "p25": float(customer_spending["sum"].quantile(0.25)),
                        "p50": float(customer_spending["sum"].quantile(0.5)),
                        "p75": float(customer_spending["sum"].quantile(0.75)),
                        "p90": float(customer_spending["sum"].quantile(0.9)),
                    },
                }
            )

        # Customer segmentation if available
        if "customer_segment" in df.columns:
            segment_dist = df.drop_duplicates("customer_id")[
                "customer_segment"
            ].value_counts()
            metrics["customer_segments"] = segment_dist.to_dict()

        return metrics

    def _calculate_temporal_metrics(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Calculate time-based metrics."""
        if df.empty or "timestamp" not in df.columns:
            return {}

        df = df.copy()
        df["timestamp"] = pd.to_datetime(df["timestamp"])

        # Daily metrics
        daily_stats = (
            df.set_index("timestamp")
            .resample("D")
            .agg(
                {
                    "transaction_id": "count"
                    if "transaction_id" in df.columns
                    else df.columns[0],
                    "amount": "sum" if "amount" in df.columns else "count",
                }
            )
        )

        metrics = {
            "date_range": {
                "start": df["timestamp"].min().isoformat(),
                "end": df["timestamp"].max().isoformat(),
                "days": (df["timestamp"].max() - df["timestamp"].min()).days,
            },
            "daily_avg_transactions": float(daily_stats.iloc[:, 0].mean())
            if len(daily_stats) > 0
            else 0,
            "peak_day_transactions": int(daily_stats.iloc[:, 0].max())
            if len(daily_stats) > 0
            else 0,
        }

        if "amount" in df.columns:
            metrics["daily_avg_volume"] = (
                float(daily_stats["amount"].mean()) if len(daily_stats) > 0 else 0
            )
            metrics["peak_day_volume"] = (
                float(daily_stats["amount"].max()) if len(daily_stats) > 0 else 0
            )

        # Hourly patterns
        df["hour"] = df["timestamp"].dt.hour
        hourly_dist = df["hour"].value_counts().sort_index()
        metrics["hourly_distribution"] = hourly_dist.to_dict()
        metrics["peak_hour"] = hourly_dist.idxmax() if len(hourly_dist) > 0 else None

        # Day of week patterns
        df["day_of_week"] = df["timestamp"].dt.day_name()
        dow_dist = df["day_of_week"].value_counts()
        metrics["day_of_week_distribution"] = dow_dist.to_dict()
        metrics["peak_day_of_week"] = dow_dist.idxmax() if len(dow_dist) > 0 else None

        return metrics

    def _calculate_risk_metrics(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Calculate risk-related metrics."""
        if df.empty:
            return {}

        metrics = {}

        # Risk score distribution
        if "risk_score" in df.columns:
            risk_scores = pd.to_numeric(df["risk_score"], errors="coerce").dropna()
            metrics.update(
                {
                    "avg_risk_score": float(risk_scores.mean())
                    if len(risk_scores) > 0
                    else 0,
                    "high_risk_transactions": int((risk_scores >= 0.7).sum())
                    if len(risk_scores) > 0
                    else 0,
                    "risk_score_distribution": {
                        "low": int((risk_scores < 0.3).sum()),
                        "medium": int((risk_scores >= 0.3) & (risk_scores < 0.7)).sum(),
                        "high": int((risk_scores >= 0.7).sum()),
                    }
                    if len(risk_scores) > 0
                    else {"low": 0, "medium": 0, "high": 0},
                }
            )

        # Anomaly detection results
        anomaly_cols = [col for col in df.columns if col.endswith("_anomaly")]
        if anomaly_cols:
            anomaly_counts = df[anomaly_cols].sum()
            metrics["anomaly_detection"] = {
                "total_anomalies": int(df["has_anomaly"].sum())
                if "has_anomaly" in df.columns
                else 0,
                "anomaly_breakdown": anomaly_counts.to_dict(),
                "anomaly_rate": float(df["has_anomaly"].mean() * 100)
                if "has_anomaly" in df.columns
                else 0,
            }

        # Failed transaction analysis
        if "status" in df.columns:
            failed_txs = df[df["status"] == "failed"]
            metrics["failure_analysis"] = {
                "failure_rate": float(len(failed_txs) / len(df) * 100),
                "total_failed": len(failed_txs),
            }

            if "error_code" in failed_txs.columns and not failed_txs.empty:
                error_dist = failed_txs["error_code"].value_counts()
                metrics["failure_analysis"]["top_error_codes"] = (
                    error_dist.head().to_dict()
                )

        return metrics
