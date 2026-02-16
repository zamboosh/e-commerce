"""Financial reporting and analysis engine."""

from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
from decimal import Decimal
import pandas as pd
import numpy as np
from dataclasses import dataclass

from ..processors.base_processor import DataFrameProcessor, ProcessingError
from ..utils.exceptions import AnalyticsError
from ..utils.currency import MoneyFormatter
from .metrics import BusinessMetrics


@dataclass
class FinancialReport:
    """Container for financial report data."""

    report_type: str
    report_date: datetime
    period_start: datetime
    period_end: datetime
    data: Dict[str, Any]
    metadata: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "report_type": self.report_type,
            "report_date": self.report_date.isoformat(),
            "period_start": self.period_start.isoformat(),
            "period_end": self.period_end.isoformat(),
            "data": self.data,
            "metadata": self.metadata,
        }


class FinancialReporter(DataFrameProcessor):
    """Generate comprehensive financial reports."""

    def __init__(self, base_currency: str = "USD"):
        super().__init__("FinancialReporter")
        self.base_currency = base_currency
        self.formatter = MoneyFormatter()

    def process(
        self, data: Dict[str, pd.DataFrame], report_type: str = "comprehensive"
    ) -> FinancialReport:
        """Generate financial report from multiple data sources."""
        if not data:
            raise AnalyticsError("No data provided for financial reporting")

        # Determine report period
        period_start, period_end = self._determine_report_period(data)

        if report_type == "comprehensive":
            report_data = self._generate_comprehensive_report(
                data, period_start, period_end
            )
        elif report_type == "daily_summary":
            report_data = self._generate_daily_summary(data, period_start, period_end)
        elif report_type == "payment_analysis":
            report_data = self._generate_payment_analysis(
                data, period_start, period_end
            )
        elif report_type == "chargeback_report":
            report_data = self._generate_chargeback_report(
                data, period_start, period_end
            )
        else:
            raise AnalyticsError(f"Unknown report type: {report_type}")

        metadata = {
            "generated_at": datetime.now().isoformat(),
            "base_currency": self.base_currency,
            "data_sources": list(data.keys()),
            "record_counts": {k: len(v) for k, v in data.items()},
        }

        return FinancialReport(
            report_type=report_type,
            report_date=datetime.now(),
            period_start=period_start,
            period_end=period_end,
            data=report_data,
            metadata=metadata,
        )

    def _determine_report_period(
        self, data: Dict[str, pd.DataFrame]
    ) -> Tuple[datetime, datetime]:
        """Determine the reporting period from available data."""
        all_dates = []

        for df in data.values():
            if "timestamp" in df.columns:
                dates = pd.to_datetime(df["timestamp"]).dropna()
                if not dates.empty:
                    all_dates.extend(dates.tolist())

        if not all_dates:
            # Default to last 30 days
            end_date = datetime.now()
            start_date = end_date - timedelta(days=30)
        else:
            start_date = min(all_dates)
            end_date = max(all_dates)

        return start_date, end_date

    def _generate_comprehensive_report(
        self, data: Dict[str, pd.DataFrame], start_date: datetime, end_date: datetime
    ) -> Dict[str, Any]:
        """Generate comprehensive financial report."""
        report = {
            "executive_summary": self._generate_executive_summary(data),
            "transaction_analysis": self._analyze_transactions(
                data.get("transactions", pd.DataFrame())
            ),
            "payment_method_performance": self._analyze_payment_methods(
                data.get("transactions", pd.DataFrame())
            ),
            "chargeback_analysis": self._analyze_chargebacks(
                data.get("chargebacks", pd.DataFrame()),
                data.get("transactions", pd.DataFrame()),
            ),
            "customer_insights": self._analyze_customers(
                data.get(
                    "enriched_transactions", data.get("transactions", pd.DataFrame())
                )
            ),
            "risk_assessment": self._generate_risk_summary(
                data.get("enriched_transactions", pd.DataFrame())
            ),
            "time_series_analysis": self._generate_time_series_analysis(data),
            "financial_kpis": self._calculate_financial_kpis(data),
        }

        return report

    def _generate_executive_summary(
        self, data: Dict[str, pd.DataFrame]
    ) -> Dict[str, Any]:
        """Generate executive summary of key metrics."""
        transactions_df = data.get("transactions", pd.DataFrame())
        chargebacks_df = data.get("chargebacks", pd.DataFrame())

        if transactions_df.empty:
            return {"error": "No transaction data available"}

        # Basic metrics
        total_transactions = len(transactions_df)
        successful_transactions = (
            len(transactions_df[transactions_df["status"] == "completed"])
            if "status" in transactions_df.columns
            else total_transactions
        )

        # Amount calculations
        amount_col = (
            "amount_usd" if "amount_usd" in transactions_df.columns else "amount"
        )
        if amount_col in transactions_df.columns:
            amounts = pd.to_numeric(
                transactions_df[amount_col], errors="coerce"
            ).dropna()
            successful_amounts = (
                pd.to_numeric(
                    transactions_df[transactions_df["status"] == "completed"][
                        amount_col
                    ],
                    errors="coerce",
                ).dropna()
                if "status" in transactions_df.columns
                else amounts
            )

            total_volume = float(amounts.sum())
            successful_volume = float(successful_amounts.sum())
        else:
            total_volume = 0
            successful_volume = 0

        # Success rates
        success_rate = (
            (successful_transactions / total_transactions) * 100
            if total_transactions > 0
            else 0
        )

        # Chargeback metrics
        chargeback_count = len(chargebacks_df)
        chargeback_rate = (
            (chargeback_count / total_transactions) * 100
            if total_transactions > 0
            else 0
        )

        summary = {
            "total_transaction_volume": self.formatter.format_with_currency_code(
                total_volume, self.base_currency
            ),
            "successful_transaction_volume": self.formatter.format_with_currency_code(
                successful_volume, self.base_currency
            ),
            "total_transaction_count": total_transactions,
            "successful_transaction_count": successful_transactions,
            "transaction_success_rate": f"{success_rate:.2f}%",
            "average_transaction_amount": self.formatter.format_with_currency_code(
                total_volume / total_transactions if total_transactions > 0 else 0,
                self.base_currency,
            ),
            "chargeback_count": chargeback_count,
            "chargeback_rate": f"{chargeback_rate:.2f}%",
            "unique_customers": transactions_df["customer_id"].nunique()
            if "customer_id" in transactions_df.columns
            else 0,
        }

        return summary

    def _analyze_transactions(self, transactions_df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze transaction patterns and trends."""
        if transactions_df.empty:
            return {"error": "No transaction data available"}

        analysis = {}

        # Transaction status breakdown
        if "status" in transactions_df.columns:
            status_counts = transactions_df["status"].value_counts()
            analysis["status_breakdown"] = status_counts.to_dict()

        # Amount analysis
        amount_col = (
            "amount_usd" if "amount_usd" in transactions_df.columns else "amount"
        )
        if amount_col in transactions_df.columns:
            amounts = pd.to_numeric(
                transactions_df[amount_col], errors="coerce"
            ).dropna()

            analysis["amount_statistics"] = {
                "mean": float(amounts.mean()),
                "median": float(amounts.median()),
                "std": float(amounts.std()),
                "min": float(amounts.min()),
                "max": float(amounts.max()),
                "percentiles": {
                    "25th": float(amounts.quantile(0.25)),
                    "75th": float(amounts.quantile(0.75)),
                    "90th": float(amounts.quantile(0.9)),
                    "95th": float(amounts.quantile(0.95)),
                },
            }

            # Transaction size distribution
            bins = [0, 50, 200, 1000, 5000, float("inf")]
            labels = ["micro", "small", "medium", "large", "enterprise"]
            transactions_df["amount_category"] = pd.cut(
                amounts, bins=bins, labels=labels, include_lowest=True
            )
            size_distribution = transactions_df["amount_category"].value_counts()
            analysis["size_distribution"] = size_distribution.to_dict()

        return analysis

    def _analyze_payment_methods(self, transactions_df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze payment method performance."""
        if transactions_df.empty or "pm_type" not in transactions_df.columns:
            return {"error": "No payment method data available"}

        # Payment method statistics
        pm_analysis = transactions_df.groupby("pm_type").agg(
            {
                "transaction_id": "count",
                "amount": "sum" if "amount" in transactions_df.columns else "count",
                "status": lambda x: (x == "completed").sum()
                if "status" in transactions_df.columns
                else len(x),
            }
        )

        # Add success rates
        if "status" in transactions_df.columns:
            pm_analysis["success_rate"] = (
                pm_analysis["status"] / pm_analysis["transaction_id"]
            ) * 100

        # Convert to dictionary with better formatting
        pm_dict = {}
        for pm_type in pm_analysis.index:
            pm_data = pm_analysis.loc[pm_type]
            pm_dict[pm_type] = {
                "transaction_count": int(pm_data["transaction_id"]),
                "total_volume": float(pm_data["amount"])
                if "amount" in pm_analysis.columns
                else 0,
                "success_rate": f"{pm_data['success_rate']:.2f}%"
                if "success_rate" in pm_analysis.columns
                else "N/A",
                "market_share": f"{(pm_data['transaction_id'] / len(transactions_df)) * 100:.2f}%",
            }

        return {
            "by_payment_method": pm_dict,
            "most_popular": transactions_df["pm_type"].mode().iloc[0]
            if len(transactions_df["pm_type"].mode()) > 0
            else "Unknown",
            "total_payment_methods": transactions_df["pm_type"].nunique(),
        }

    def _analyze_chargebacks(
        self, chargebacks_df: pd.DataFrame, transactions_df: pd.DataFrame
    ) -> Dict[str, Any]:
        """Analyze chargeback patterns and financial impact."""
        if chargebacks_df.empty:
            return {"message": "No chargeback data available"}

        analysis = {}

        # Basic chargeback metrics
        total_chargebacks = len(chargebacks_df)
        total_transactions = len(transactions_df) if not transactions_df.empty else 1

        analysis["chargeback_overview"] = {
            "total_chargebacks": total_chargebacks,
            "chargeback_rate": f"{(total_chargebacks / total_transactions) * 100:.2f}%",
        }

        # Amount analysis
        if "amount" in chargebacks_df.columns:
            chargeback_amounts = pd.to_numeric(
                chargebacks_df["amount"], errors="coerce"
            ).dropna()

            analysis["financial_impact"] = {
                "total_chargeback_amount": self.formatter.format_with_currency_code(
                    float(chargeback_amounts.sum()), self.base_currency
                ),
                "average_chargeback_amount": self.formatter.format_with_currency_code(
                    float(chargeback_amounts.mean()), self.base_currency
                ),
                "largest_chargeback": self.formatter.format_with_currency_code(
                    float(chargeback_amounts.max()), self.base_currency
                ),
            }

        # Reason code analysis
        if "reason_code" in chargebacks_df.columns:
            reason_counts = chargebacks_df["reason_code"].value_counts()
            analysis["reason_analysis"] = {
                "top_reasons": reason_counts.head().to_dict(),
                "fraud_related": int(
                    chargebacks_df[
                        chargebacks_df["reason_code"].isin(["fraud", "authorization"])
                    ].shape[0]
                )
                if not chargebacks_df.empty
                else 0,
            }

        # Status analysis
        if "status" in chargebacks_df.columns:
            status_counts = chargebacks_df["status"].value_counts()
            analysis["status_breakdown"] = status_counts.to_dict()

        # Resolution time analysis
        if all(
            col in chargebacks_df.columns for col in ["dispute_date", "resolution_date"]
        ):
            resolved_cbs = chargebacks_df.dropna(subset=["resolution_date"]).copy()
            if not resolved_cbs.empty:
                resolved_cbs.loc[:, "resolution_days"] = (
                    pd.to_datetime(resolved_cbs["resolution_date"])
                    - pd.to_datetime(resolved_cbs["dispute_date"])
                ).dt.days

                analysis["resolution_metrics"] = {
                    "average_resolution_days": float(
                        resolved_cbs["resolution_days"].mean()
                    ),
                    "median_resolution_days": float(
                        resolved_cbs["resolution_days"].median()
                    ),
                    "max_resolution_days": int(resolved_cbs["resolution_days"].max()),
                }

        return analysis

    def _analyze_customers(self, transactions_df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze customer behavior and segments."""
        if transactions_df.empty or "customer_id" not in transactions_df.columns:
            return {"error": "No customer data available"}

        # Customer metrics
        customer_stats = transactions_df.groupby("customer_id").agg(
            {
                "amount": ["sum", "count", "mean"]
                if "amount" in transactions_df.columns
                else "count",
                "timestamp": ["min", "max"]
                if "timestamp" in transactions_df.columns
                else "count",
            }
        )

        # Flatten column names
        customer_stats.columns = [
            "_".join(col).strip() if isinstance(col, tuple) else col
            for col in customer_stats.columns
        ]

        analysis = {
            "total_customers": len(customer_stats),
            "customer_lifetime_value": {
                "average": float(customer_stats.iloc[:, 0].mean())
                if len(customer_stats.columns) > 0
                else 0,
                "median": float(customer_stats.iloc[:, 0].median())
                if len(customer_stats.columns) > 0
                else 0,
                "top_10_percent": float(customer_stats.iloc[:, 0].quantile(0.9))
                if len(customer_stats.columns) > 0
                else 0,
            },
        }

        # Customer segmentation if available
        if "customer_segment" in transactions_df.columns:
            segment_distribution = transactions_df.drop_duplicates("customer_id")[
                "customer_segment"
            ].value_counts()
            analysis["customer_segments"] = segment_distribution.to_dict()

        return analysis

    def _generate_risk_summary(self, transactions_df: pd.DataFrame) -> Dict[str, Any]:
        """Generate risk assessment summary."""
        if transactions_df.empty:
            return {"message": "No transaction data for risk assessment"}

        risk_summary = {}

        # Risk score analysis
        if "risk_score" in transactions_df.columns:
            risk_scores = pd.to_numeric(
                transactions_df["risk_score"], errors="coerce"
            ).dropna()

            risk_summary["risk_distribution"] = {
                "low_risk": int((risk_scores < 0.3).sum()),
                "medium_risk": int(((risk_scores >= 0.3) & (risk_scores < 0.7)).sum()),
                "high_risk": int((risk_scores >= 0.7).sum()),
                "average_risk_score": float(risk_scores.mean()),
            }

        # Anomaly detection results
        anomaly_cols = [
            col for col in transactions_df.columns if col.endswith("_anomaly")
        ]
        if anomaly_cols:
            total_anomalies = transactions_df[anomaly_cols].sum().sum()
            risk_summary["anomaly_detection"] = {
                "total_anomalies": int(total_anomalies),
                "anomaly_rate": f"{(total_anomalies / len(transactions_df)) * 100:.2f}%",
            }

        # Failed transaction analysis
        if "status" in transactions_df.columns:
            failed_count = (transactions_df["status"] == "failed").sum()
            risk_summary["transaction_failures"] = {
                "failed_count": int(failed_count),
                "failure_rate": f"{(failed_count / len(transactions_df)) * 100:.2f}%",
            }

        return risk_summary

    def _generate_time_series_analysis(
        self, data: Dict[str, pd.DataFrame]
    ) -> Dict[str, Any]:
        """Generate time series analysis of financial metrics."""
        time_series = {}

        for data_name, df in data.items():
            if df.empty or "timestamp" not in df.columns:
                continue

            df_copy = df.copy()
            df_copy["timestamp"] = pd.to_datetime(df_copy["timestamp"])

            # Daily aggregations
            daily_stats = (
                df_copy.set_index("timestamp")
                .resample("D")
                .agg(
                    {
                        col: "count"
                        if col == "transaction_id"
                        else "sum"
                        if col in ["amount", "amount_usd"]
                        else "count"
                        for col in df_copy.columns
                        if col != "timestamp"
                    }
                )
                .fillna(0)
            )

            if not daily_stats.empty:
                time_series[f"{data_name}_daily"] = {
                    "transaction_count": daily_stats.iloc[:, 0].to_dict()
                    if len(daily_stats.columns) > 0
                    else {},
                    "volume_trend": daily_stats["amount"].to_dict()
                    if "amount" in daily_stats.columns
                    else {},
                }

        return time_series

    def _calculate_financial_kpis(
        self, data: Dict[str, pd.DataFrame]
    ) -> Dict[str, Any]:
        """Calculate key financial performance indicators."""
        transactions_df = data.get("transactions", pd.DataFrame())
        chargebacks_df = data.get("chargebacks", pd.DataFrame())

        if transactions_df.empty:
            return {"error": "No transaction data for KPI calculation"}

        kpis = {}

        # Revenue metrics
        amount_col = (
            "amount_usd" if "amount_usd" in transactions_df.columns else "amount"
        )
        if amount_col in transactions_df.columns:
            amounts = pd.to_numeric(
                transactions_df[amount_col], errors="coerce"
            ).dropna()
            successful_amounts = (
                pd.to_numeric(
                    transactions_df[transactions_df["status"] == "completed"][
                        amount_col
                    ],
                    errors="coerce",
                ).dropna()
                if "status" in transactions_df.columns
                else amounts
            )

            kpis["revenue_metrics"] = {
                "gross_revenue": float(amounts.sum()),
                "net_revenue": float(successful_amounts.sum()),
                "revenue_per_transaction": float(successful_amounts.mean())
                if len(successful_amounts) > 0
                else 0,
            }

        # Operational metrics
        total_transactions = len(transactions_df)
        successful_transactions = (
            len(transactions_df[transactions_df["status"] == "completed"])
            if "status" in transactions_df.columns
            else total_transactions
        )

        kpis["operational_metrics"] = {
            "transaction_success_rate": (successful_transactions / total_transactions)
            * 100
            if total_transactions > 0
            else 0,
            "transactions_per_day": total_transactions
            / max(
                (
                    transactions_df["timestamp"].max()
                    - transactions_df["timestamp"].min()
                ).days,
                1,
            )
            if "timestamp" in transactions_df.columns
            else 0,
        }

        # Risk metrics
        if not chargebacks_df.empty:
            chargeback_count = len(chargebacks_df)
            kpis["risk_metrics"] = {
                "chargeback_rate": (chargeback_count / total_transactions) * 100
                if total_transactions > 0
                else 0,
                "chargeback_ratio": chargeback_count / total_transactions
                if total_transactions > 0
                else 0,
            }

        return kpis

    def _generate_daily_summary(
        self, data: Dict[str, pd.DataFrame], start_date: datetime, end_date: datetime
    ) -> Dict[str, Any]:
        """Generate daily financial summary."""
        transactions_df = data.get("transactions", pd.DataFrame())

        if transactions_df.empty:
            return {"error": "No transaction data available"}

        # Filter for the specific day if end_date is start_date
        if start_date.date() == end_date.date():
            target_date = start_date.date()
            transactions_df = transactions_df[
                pd.to_datetime(transactions_df["timestamp"]).dt.date == target_date
            ]

        summary = {
            "date": start_date.date().isoformat(),
            "transaction_count": len(transactions_df),
            "successful_transactions": len(
                transactions_df[transactions_df["status"] == "completed"]
            )
            if "status" in transactions_df.columns
            else len(transactions_df),
        }

        # Add amount metrics if available
        amount_col = (
            "amount_usd" if "amount_usd" in transactions_df.columns else "amount"
        )
        if amount_col in transactions_df.columns:
            amounts = pd.to_numeric(
                transactions_df[amount_col], errors="coerce"
            ).dropna()
            summary.update(
                {
                    "total_volume": float(amounts.sum()),
                    "average_transaction": float(amounts.mean())
                    if len(amounts) > 0
                    else 0,
                }
            )

        return summary

    def _generate_payment_analysis(
        self, data: Dict[str, pd.DataFrame], start_date: datetime, end_date: datetime
    ) -> Dict[str, Any]:
        """Generate payment method analysis report."""
        return self._analyze_payment_methods(data.get("transactions", pd.DataFrame()))

    def _generate_chargeback_report(
        self, data: Dict[str, pd.DataFrame], start_date: datetime, end_date: datetime
    ) -> Dict[str, Any]:
        """Generate chargeback-focused report."""
        return self._analyze_chargebacks(
            data.get("chargebacks", pd.DataFrame()),
            data.get("transactions", pd.DataFrame()),
        )


class ReportGenerator:
    """High-level report generation orchestrator."""

    def __init__(self, base_currency: str = "USD"):
        self.base_currency = base_currency
        self.financial_reporter = FinancialReporter(base_currency)

    def generate_executive_dashboard(
        self, data: Dict[str, pd.DataFrame]
    ) -> Dict[str, Any]:
        """Generate executive dashboard with key metrics."""
        comprehensive_report = self.financial_reporter.process(data, "comprehensive")

        dashboard = {
            "executive_summary": comprehensive_report.data.get("executive_summary", {}),
            "financial_kpis": comprehensive_report.data.get("financial_kpis", {}),
            "risk_summary": comprehensive_report.data.get("risk_assessment", {}),
            "period": {
                "start": comprehensive_report.period_start.isoformat(),
                "end": comprehensive_report.period_end.isoformat(),
            },
            "generated_at": comprehensive_report.report_date.isoformat(),
        }

        return dashboard

    def generate_operational_report(
        self, data: Dict[str, pd.DataFrame]
    ) -> Dict[str, Any]:
        """Generate operational report for day-to-day management."""
        comprehensive_report = self.financial_reporter.process(data, "comprehensive")

        operational = {
            "transaction_analysis": comprehensive_report.data.get(
                "transaction_analysis", {}
            ),
            "payment_method_performance": comprehensive_report.data.get(
                "payment_method_performance", {}
            ),
            "time_series_analysis": comprehensive_report.data.get(
                "time_series_analysis", {}
            ),
            "customer_insights": comprehensive_report.data.get("customer_insights", {}),
        }

        return operational

    def generate_risk_report(self, data: Dict[str, pd.DataFrame]) -> Dict[str, Any]:
        """Generate risk-focused report."""
        comprehensive_report = self.financial_reporter.process(data, "comprehensive")

        risk_report = {
            "risk_assessment": comprehensive_report.data.get("risk_assessment", {}),
            "chargeback_analysis": comprehensive_report.data.get(
                "chargeback_analysis", {}
            ),
            "transaction_failures": comprehensive_report.data.get(
                "transaction_analysis", {}
            ).get("status_breakdown", {}),
        }

        return risk_report
