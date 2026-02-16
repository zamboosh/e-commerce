"""Financial reports page with comprehensive financial analysis."""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from typing import Dict
import json
from datetime import datetime, timedelta


def render(data: Dict[str, pd.DataFrame]):
    """Render the financial reports page."""
    st.header("📈 Financial Reports")

    transactions_df = data.get("transactions", pd.DataFrame())
    chargebacks_df = data.get("chargebacks", pd.DataFrame())
    enriched_df = data.get("enriched_transactions", transactions_df)

    if transactions_df.empty:
        st.warning("No transaction data available for financial reports.")
        return

    # Report type selection
    report_type = st.selectbox(
        "Select Report Type",
        [
            "Executive Summary",
            "Revenue Analysis",
            "Performance Metrics",
            "Risk Assessment",
            "Operational Report",
        ],
    )

    # Date range filter
    if "timestamp" in transactions_df.columns:
        with st.sidebar:
            st.subheader("📅 Report Period")

            dates = pd.to_datetime(transactions_df["timestamp"])
            min_date = dates.min().date()
            max_date = dates.max().date()

            date_range = st.date_input(
                "Select Date Range",
                value=(min_date, max_date),
                min_value=min_date,
                max_value=max_date,
            )

            if len(date_range) == 2:
                start_date, end_date = date_range
                mask = (dates.dt.date >= start_date) & (dates.dt.date <= end_date)
                transactions_df = transactions_df[mask]
                enriched_df = (
                    enriched_df[mask] if not enriched_df.empty else enriched_df
                )

    # Render selected report
    if report_type == "Executive Summary":
        render_executive_summary(transactions_df, chargebacks_df)
    elif report_type == "Revenue Analysis":
        render_revenue_analysis(transactions_df)
    elif report_type == "Performance Metrics":
        render_performance_metrics(transactions_df, chargebacks_df)
    elif report_type == "Risk Assessment":
        render_risk_assessment(enriched_df, chargebacks_df)
    elif report_type == "Operational Report":
        render_operational_report(transactions_df, chargebacks_df)


def render_executive_summary(
    transactions_df: pd.DataFrame, chargebacks_df: pd.DataFrame
):
    """Render executive summary report."""

    st.subheader("🎯 Executive Summary")

    # Key financial metrics
    col1, col2, col3, col4 = st.columns(4)

    # Calculate metrics
    total_transactions = len(transactions_df)
    total_volume = (
        transactions_df["amount"].sum() if "amount" in transactions_df.columns else 0
    )
    successful_transactions = (
        len(transactions_df[transactions_df["status"] == "completed"])
        if "status" in transactions_df.columns
        else total_transactions
    )
    success_rate = (
        (successful_transactions / total_transactions * 100)
        if total_transactions > 0
        else 0
    )

    avg_transaction = total_volume / total_transactions if total_transactions > 0 else 0
    unique_customers = (
        transactions_df["customer_id"].nunique()
        if "customer_id" in transactions_df.columns
        else 0
    )

    chargeback_count = len(chargebacks_df)
    chargeback_rate = (
        (chargeback_count / total_transactions * 100) if total_transactions > 0 else 0
    )
    chargeback_amount = (
        chargebacks_df["amount"].sum() if "amount" in chargebacks_df.columns else 0
    )

    with col1:
        st.metric("Total Revenue", f"${total_volume:,.2f}")
        st.metric("Transaction Count", f"{total_transactions:,}")

    with col2:
        st.metric("Success Rate", f"{success_rate:.1f}%")
        st.metric("Avg Transaction", f"${avg_transaction:.2f}")

    with col3:
        st.metric("Unique Customers", f"{unique_customers:,}")
        st.metric(
            "Revenue per Customer",
            f"${total_volume / unique_customers:.2f}"
            if unique_customers > 0
            else "$0.00",
        )

    with col4:
        st.metric("Chargeback Rate", f"{chargeback_rate:.2f}%")
        st.metric("Chargeback Impact", f"${chargeback_amount:,.2f}")

    # Performance indicators
    st.subheader("📊 Performance Indicators")

    col1, col2 = st.columns(2)

    with col1:
        # Revenue trend
        if (
            "timestamp" in transactions_df.columns
            and "amount" in transactions_df.columns
        ):
            df = transactions_df.copy()
            df["timestamp"] = pd.to_datetime(df["timestamp"])
            df["date"] = df["timestamp"].dt.date

            daily_revenue = df.groupby("date")["amount"].sum()

            fig = px.line(
                x=daily_revenue.index,
                y=daily_revenue.values,
                title="Daily Revenue Trend",
                labels={"x": "Date", "y": "Revenue ($)"},
            )
            st.plotly_chart(fig, use_container_width=True)

    with col2:
        # Success rate trend
        if (
            "timestamp" in transactions_df.columns
            and "status" in transactions_df.columns
        ):
            df = transactions_df.copy()
            df["timestamp"] = pd.to_datetime(df["timestamp"])
            df["date"] = df["timestamp"].dt.date

            daily_success = df.groupby("date").agg(
                {"status": [lambda x: len(x), lambda x: (x == "completed").sum()]}
            )
            daily_success.columns = ["total", "successful"]
            daily_success["success_rate"] = (
                daily_success["successful"] / daily_success["total"] * 100
            ).fillna(0)

            fig = px.line(
                x=daily_success.index,
                y=daily_success["success_rate"],
                title="Daily Success Rate Trend",
                labels={"x": "Date", "y": "Success Rate (%)"},
            )
            fig.update_layout(yaxis=dict(range=[0, 100]))
            st.plotly_chart(fig, use_container_width=True)

    # Executive insights
    st.subheader("💡 Executive Insights")

    insights = []

    # Performance insights
    if success_rate >= 95:
        insights.append(
            "✅ **Excellent Success Rate**: Transaction processing is performing well"
        )
    elif success_rate >= 90:
        insights.append(
            "⚠️ **Good Success Rate**: Minor optimization opportunities exist"
        )
    else:
        insights.append(
            "🔴 **Low Success Rate**: Immediate attention required for payment processing"
        )

    # Chargeback insights
    if chargeback_rate <= 0.5:
        insights.append("✅ **Low Chargeback Rate**: Excellent fraud management")
    elif chargeback_rate <= 1.0:
        insights.append(
            "⚠️ **Moderate Chargeback Rate**: Monitor closely to prevent escalation"
        )
    else:
        insights.append(
            "🔴 **High Chargeback Rate**: Risk of payment processor penalties"
        )

    # Revenue insights
    if "timestamp" in transactions_df.columns:
        df = transactions_df.copy()
        df["timestamp"] = pd.to_datetime(df["timestamp"])

        # Compare recent period to previous
        mid_point = df["timestamp"].quantile(0.5)
        recent_revenue = (
            df[df["timestamp"] >= mid_point]["amount"].sum()
            if "amount" in df.columns
            else 0
        )
        previous_revenue = (
            df[df["timestamp"] < mid_point]["amount"].sum()
            if "amount" in df.columns
            else 0
        )

        if previous_revenue > 0:
            growth_rate = ((recent_revenue - previous_revenue) / previous_revenue) * 100
            if growth_rate > 10:
                insights.append(
                    f"📈 **Strong Growth**: Revenue increased by {growth_rate:.1f}% in recent period"
                )
            elif growth_rate > 0:
                insights.append(
                    f"📊 **Positive Growth**: Revenue increased by {growth_rate:.1f}%"
                )
            else:
                insights.append(
                    f"📉 **Revenue Decline**: Revenue decreased by {abs(growth_rate):.1f}%"
                )

    for insight in insights:
        st.markdown(insight)


def render_revenue_analysis(transactions_df: pd.DataFrame):
    """Render detailed revenue analysis."""

    st.subheader("💰 Revenue Analysis")

    if "amount" not in transactions_df.columns:
        st.warning("Amount data not available for revenue analysis.")
        return

    amounts = pd.to_numeric(transactions_df["amount"], errors="coerce").dropna()

    # Revenue breakdown
    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric("Total Revenue", f"${amounts.sum():,.2f}")
        st.metric("Average Transaction", f"${amounts.mean():.2f}")
        st.metric("Median Transaction", f"${amounts.median():.2f}")

    with col2:
        # Revenue by status
        if "status" in transactions_df.columns:
            revenue_by_status = transactions_df.groupby("status")["amount"].sum()
            successful_revenue = revenue_by_status.get("completed", 0)

            st.metric("Successful Revenue", f"${successful_revenue:,.2f}")
            st.metric(
                "Failed Transactions",
                f"{len(transactions_df[transactions_df['status'] == 'failed']):,}",
            )

        st.metric("Revenue Std Dev", f"${amounts.std():.2f}")

    with col3:
        # Revenue concentration
        top_10_percent = amounts.quantile(0.9)
        top_10_revenue = amounts[amounts >= top_10_percent].sum()
        concentration = (top_10_revenue / amounts.sum()) * 100

        st.metric("Top 10% Contribution", f"{concentration:.1f}%")
        st.metric("High Value Threshold", f"${top_10_percent:.2f}")
        st.metric("Max Transaction", f"${amounts.max():,.2f}")

    # Revenue distribution analysis
    col1, col2 = st.columns(2)

    with col1:
        # Revenue distribution histogram
        fig = px.histogram(
            x=amounts,
            nbins=30,
            title="Revenue Distribution",
            labels={"x": "Transaction Amount ($)", "y": "Frequency"},
        )
        fig.add_vline(
            x=amounts.mean(),
            line_dash="dash",
            line_color="red",
            annotation_text=f"Mean: ${amounts.mean():.2f}",
        )
        fig.add_vline(
            x=amounts.median(),
            line_dash="dash",
            line_color="green",
            annotation_text=f"Median: ${amounts.median():.2f}",
        )
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        # Cumulative revenue distribution
        sorted_amounts = amounts.sort_values(ascending=False)
        cumulative_pct = (sorted_amounts.cumsum() / sorted_amounts.sum()) * 100
        transaction_pct = (
            np.arange(1, len(sorted_amounts) + 1) / len(sorted_amounts)
        ) * 100

        fig = px.line(
            x=transaction_pct,
            y=cumulative_pct,
            title="Cumulative Revenue Distribution (Pareto)",
            labels={"x": "Transactions (%)", "y": "Cumulative Revenue (%)"},
        )
        fig.add_shape(type="line", x0=20, y0=0, x1=20, y1=100, line=dict(dash="dash"))
        fig.add_shape(type="line", x0=0, y0=80, x1=100, y1=80, line=dict(dash="dash"))
        st.plotly_chart(fig, use_container_width=True)

    # Revenue by segments
    if "pm_type" in transactions_df.columns:
        st.subheader("💳 Revenue by Payment Method")

        pm_revenue = (
            transactions_df.groupby("pm_type")
            .agg({"amount": ["sum", "mean", "count"]})
            .round(2)
        )
        pm_revenue.columns = ["Total Revenue", "Avg Transaction", "Transaction Count"]
        pm_revenue["Revenue %"] = (
            pm_revenue["Total Revenue"] / pm_revenue["Total Revenue"].sum() * 100
        ).round(1)

        st.dataframe(pm_revenue, use_container_width=True)

        # Visualization
        fig = px.pie(
            values=pm_revenue["Total Revenue"],
            names=pm_revenue.index,
            title="Revenue Share by Payment Method",
        )
        st.plotly_chart(fig, use_container_width=True)

    # Time-based revenue analysis
    if "timestamp" in transactions_df.columns:
        st.subheader("📅 Time-based Revenue Analysis")

        df = transactions_df.copy()
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df["hour"] = df["timestamp"].dt.hour
        df["day_of_week"] = df["timestamp"].dt.day_name()
        df["date"] = df["timestamp"].dt.date

        col1, col2 = st.columns(2)

        with col1:
            # Hourly revenue
            hourly_revenue = df.groupby("hour")["amount"].sum()

            fig = px.bar(
                x=hourly_revenue.index,
                y=hourly_revenue.values,
                title="Revenue by Hour of Day",
                labels={"x": "Hour", "y": "Revenue ($)"},
            )
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            # Daily revenue
            dow_order = [
                "Monday",
                "Tuesday",
                "Wednesday",
                "Thursday",
                "Friday",
                "Saturday",
                "Sunday",
            ]
            dow_revenue = (
                df.groupby("day_of_week")["amount"]
                .sum()
                .reindex(dow_order, fill_value=0)
            )

            fig = px.bar(
                x=dow_revenue.index,
                y=dow_revenue.values,
                title="Revenue by Day of Week",
                labels={"x": "Day", "y": "Revenue ($)"},
            )
            fig.update_xaxes(tickangle=45)
            st.plotly_chart(fig, use_container_width=True)


def render_performance_metrics(
    transactions_df: pd.DataFrame, chargebacks_df: pd.DataFrame
):
    """Render performance metrics report."""

    st.subheader("⚡ Performance Metrics")

    # KPI Dashboard
    kpi_col1, kpi_col2, kpi_col3, kpi_col4 = st.columns(4)

    # Calculate KPIs
    total_transactions = len(transactions_df)
    successful_transactions = (
        len(transactions_df[transactions_df["status"] == "completed"])
        if "status" in transactions_df.columns
        else total_transactions
    )
    failed_transactions = (
        len(transactions_df[transactions_df["status"] == "failed"])
        if "status" in transactions_df.columns
        else 0
    )

    success_rate = (
        (successful_transactions / total_transactions * 100)
        if total_transactions > 0
        else 0
    )
    failure_rate = (
        (failed_transactions / total_transactions * 100)
        if total_transactions > 0
        else 0
    )

    with kpi_col1:
        st.metric("Success Rate", f"{success_rate:.2f}%", delta=None)
        st.metric("Failure Rate", f"{failure_rate:.2f}%", delta=None)

    with kpi_col2:
        # Processing volume
        total_volume = (
            transactions_df["amount"].sum()
            if "amount" in transactions_df.columns
            else 0
        )
        successful_volume = (
            transactions_df[transactions_df["status"] == "completed"]["amount"].sum()
            if "status" in transactions_df.columns
            and "amount" in transactions_df.columns
            else total_volume
        )

        st.metric("Processing Volume", f"${total_volume:,.2f}")
        st.metric("Successful Volume", f"${successful_volume:,.2f}")

    with kpi_col3:
        # Customer metrics
        unique_customers = (
            transactions_df["customer_id"].nunique()
            if "customer_id" in transactions_df.columns
            else 0
        )
        avg_per_customer = (
            total_volume / unique_customers if unique_customers > 0 else 0
        )

        st.metric("Unique Customers", f"{unique_customers:,}")
        st.metric("Avg per Customer", f"${avg_per_customer:.2f}")

    with kpi_col4:
        # Risk metrics
        chargeback_count = len(chargebacks_df)
        chargeback_rate = (
            (chargeback_count / total_transactions * 100)
            if total_transactions > 0
            else 0
        )

        st.metric("Chargeback Count", f"{chargeback_count:,}")
        st.metric("Chargeback Rate", f"{chargeback_rate:.3f}%")

    # Performance trends
    if "timestamp" in transactions_df.columns:
        st.subheader("📈 Performance Trends")

        df = transactions_df.copy()
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df["date"] = df["timestamp"].dt.date

        # Daily performance metrics
        daily_performance = df.groupby("date").agg(
            {
                "transaction_id": "count",
                "status": lambda x: (x == "completed").sum()
                if "status" in df.columns
                else len(x),
                "amount": "sum" if "amount" in df.columns else "count",
            }
        )

        daily_performance.columns = [
            "total_transactions",
            "successful_transactions",
            "total_volume",
        ]
        daily_performance["success_rate"] = (
            daily_performance["successful_transactions"]
            / daily_performance["total_transactions"]
            * 100
        ).fillna(0)
        daily_performance["avg_transaction"] = (
            daily_performance["total_volume"] / daily_performance["total_transactions"]
        )

        # Multi-metric chart
        fig = make_subplots(
            rows=2,
            cols=2,
            subplot_titles=(
                "Daily Transaction Count",
                "Success Rate (%)",
                "Daily Volume ($)",
                "Average Transaction ($)",
            ),
            specs=[
                [{"secondary_y": False}, {"secondary_y": False}],
                [{"secondary_y": False}, {"secondary_y": False}],
            ],
        )

        fig.add_trace(
            go.Scatter(
                x=daily_performance.index,
                y=daily_performance["total_transactions"],
                name="Transactions",
            ),
            row=1,
            col=1,
        )

        fig.add_trace(
            go.Scatter(
                x=daily_performance.index,
                y=daily_performance["success_rate"],
                name="Success Rate",
            ),
            row=1,
            col=2,
        )

        if "amount" in df.columns:
            fig.add_trace(
                go.Scatter(
                    x=daily_performance.index,
                    y=daily_performance["total_volume"],
                    name="Volume",
                ),
                row=2,
                col=1,
            )

            fig.add_trace(
                go.Scatter(
                    x=daily_performance.index,
                    y=daily_performance["avg_transaction"],
                    name="Avg Transaction",
                ),
                row=2,
                col=2,
            )

        fig.update_layout(
            height=600, title_text="Performance Metrics Over Time", showlegend=False
        )
        st.plotly_chart(fig, use_container_width=True)

    # Payment method performance
    if "pm_type" in transactions_df.columns:
        st.subheader("💳 Payment Method Performance")

        pm_performance = (
            transactions_df.groupby("pm_type")
            .agg(
                {
                    "transaction_id": "count",
                    "status": lambda x: (x == "completed").sum()
                    if "status" in transactions_df.columns
                    else len(x),
                    "amount": ["sum", "mean"]
                    if "amount" in transactions_df.columns
                    else "count",
                }
            )
            .round(2)
        )

        if "amount" in transactions_df.columns:
            pm_performance.columns = [
                "Total Transactions",
                "Successful",
                "Total Volume",
                "Avg Transaction",
            ]
        else:
            pm_performance.columns = ["Total Transactions", "Successful", "Count"]

        pm_performance["Success Rate (%)"] = (
            pm_performance["Successful"] / pm_performance["Total Transactions"] * 100
        ).round(2)

        st.dataframe(pm_performance, use_container_width=True)


def render_risk_assessment(enriched_df: pd.DataFrame, chargebacks_df: pd.DataFrame):
    """Render risk assessment report."""

    st.subheader("⚠️ Risk Assessment")

    if enriched_df.empty:
        st.warning("No enriched data available for risk assessment.")
        return

    # Risk overview
    col1, col2, col3, col4 = st.columns(4)

    # Risk metrics
    if "risk_score" in enriched_df.columns:
        risk_scores = pd.to_numeric(enriched_df["risk_score"], errors="coerce").dropna()
        avg_risk = risk_scores.mean()
        high_risk_count = (risk_scores >= 0.7).sum()
        high_risk_rate = (
            (high_risk_count / len(risk_scores) * 100) if len(risk_scores) > 0 else 0
        )

        with col1:
            st.metric("Average Risk Score", f"{avg_risk:.3f}")
            st.metric("High Risk Transactions", f"{high_risk_count:,}")

        with col2:
            st.metric("High Risk Rate", f"{high_risk_rate:.2f}%")
            median_risk = risk_scores.median()
            st.metric("Median Risk Score", f"{median_risk:.3f}")

    # Chargeback risk
    chargeback_count = len(chargebacks_df)
    total_transactions = len(enriched_df)
    chargeback_rate = (
        (chargeback_count / total_transactions * 100) if total_transactions > 0 else 0
    )

    with col3:
        st.metric("Chargeback Count", f"{chargeback_count:,}")
        st.metric("Chargeback Rate", f"{chargeback_rate:.3f}%")

    with col4:
        # Failed transactions
        failed_count = (
            len(enriched_df[enriched_df["status"] == "failed"])
            if "status" in enriched_df.columns
            else 0
        )
        failed_rate = (
            (failed_count / total_transactions * 100) if total_transactions > 0 else 0
        )

        st.metric("Failed Transactions", f"{failed_count:,}")
        st.metric("Failure Rate", f"{failed_rate:.2f}%")

    # Risk distribution analysis
    if "risk_score" in enriched_df.columns:
        col1, col2 = st.columns(2)

        with col1:
            # Risk score distribution
            fig = px.histogram(
                x=risk_scores,
                nbins=20,
                title="Risk Score Distribution",
                labels={"x": "Risk Score", "y": "Count"},
            )
            fig.add_vline(
                x=0.7,
                line_dash="dash",
                line_color="red",
                annotation_text="High Risk Threshold",
            )
            st.plotly_chart(fig, use_container_width=True)

        with col2:
            # Risk categories
            if "risk_category" in enriched_df.columns:
                risk_categories = enriched_df["risk_category"].value_counts()

                color_map = {"low": "green", "medium": "orange", "high": "red"}

                fig = px.pie(
                    values=risk_categories.values,
                    names=risk_categories.index,
                    title="Risk Category Distribution",
                    color=risk_categories.index,
                    color_discrete_map=color_map,
                )
                st.plotly_chart(fig, use_container_width=True)

    # Anomaly detection results
    anomaly_cols = [col for col in enriched_df.columns if col.endswith("_anomaly")]
    if anomaly_cols:
        st.subheader("🔍 Anomaly Detection Results")

        anomaly_counts = enriched_df[anomaly_cols].sum().sort_values(ascending=False)

        fig = px.bar(
            x=anomaly_counts.values,
            y=[
                col.replace("_anomaly", "").replace("_", " ").title()
                for col in anomaly_counts.index
            ],
            orientation="h",
            title="Anomalies Detected by Type",
            labels={"x": "Count", "y": "Anomaly Type"},
        )
        st.plotly_chart(fig, use_container_width=True)

    # Risk factors analysis
    st.subheader("🎯 Risk Factor Analysis")

    risk_factors = []

    # High-value transactions
    if "amount" in enriched_df.columns:
        amounts = pd.to_numeric(enriched_df["amount"], errors="coerce").dropna()
        high_value_threshold = amounts.quantile(0.95)
        high_value_count = (amounts >= high_value_threshold).sum()
        risk_factors.append(
            f"**High-Value Transactions**: {high_value_count} transactions ≥ ${high_value_threshold:.2f}"
        )

    # Time-based risks
    if "timestamp" in enriched_df.columns:
        df = enriched_df.copy()
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df["hour"] = df["timestamp"].dt.hour

        unusual_hours = df[(df["hour"] >= 2) & (df["hour"] <= 6)]
        risk_factors.append(
            f"**Unusual Hours**: {len(unusual_hours)} transactions between 2-6 AM"
        )

        weekend_txs = df[df["timestamp"].dt.dayofweek >= 5]
        risk_factors.append(
            f"**Weekend Activity**: {len(weekend_txs)} transactions on weekends"
        )

    # Payment method risks
    if "pm_type" in enriched_df.columns:
        pm_risk_levels = enriched_df["pm_type"].value_counts()
        wallet_txs = pm_risk_levels.get("wallet", 0)
        risk_factors.append(
            f"**Digital Wallet Usage**: {wallet_txs} wallet transactions (higher fraud risk)"
        )

    # Display risk factors
    for factor in risk_factors:
        st.markdown(factor)

    # Risk recommendations
    st.subheader("💡 Risk Mitigation Recommendations")

    recommendations = [
        "🔒 Implement additional verification for high-risk transactions",
        "⏰ Apply stricter monitoring during unusual hours",
        "💳 Enhanced fraud checks for digital wallet payments",
        "📱 Consider implementing 3D Secure authentication",
        "🤖 Tune machine learning models based on latest patterns",
    ]

    for rec in recommendations:
        st.markdown(rec)


def render_operational_report(
    transactions_df: pd.DataFrame, chargebacks_df: pd.DataFrame
):
    """Render operational performance report."""

    st.subheader("⚙️ Operational Report")

    # System performance metrics
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("📊 Processing Statistics")

        stats = [
            ["Total Transactions Processed", f"{len(transactions_df):,}"],
            [
                "Successful Transactions",
                f"{len(transactions_df[transactions_df['status'] == 'completed']):,}"
                if "status" in transactions_df.columns
                else "N/A",
            ],
            [
                "Failed Transactions",
                f"{len(transactions_df[transactions_df['status'] == 'failed']):,}"
                if "status" in transactions_df.columns
                else "N/A",
            ],
            [
                "Average Transaction Size",
                f"${transactions_df['amount'].mean():.2f}"
                if "amount" in transactions_df.columns
                else "N/A",
            ],
            [
                "Unique Customers Served",
                f"{transactions_df['customer_id'].nunique():,}"
                if "customer_id" in transactions_df.columns
                else "N/A",
            ],
        ]

        stats_df = pd.DataFrame(stats, columns=["Metric", "Value"])
        st.dataframe(stats_df, hide_index=True, use_container_width=True)

    with col2:
        st.subheader("🔄 Dispute Management")

        dispute_stats = [
            ["Total Chargebacks", f"{len(chargebacks_df):,}"],
            [
                "Resolved Cases",
                f"{len(chargebacks_df[chargebacks_df['status'] == 'resolved']):,}"
                if "status" in chargebacks_df.columns
                else "N/A",
            ],
            [
                "Pending Cases",
                f"{len(chargebacks_df[chargebacks_df['status'] == 'pending']):,}"
                if "status" in chargebacks_df.columns
                else "N/A",
            ],
            [
                "Total Dispute Amount",
                f"${chargebacks_df['amount'].sum():,.2f}"
                if "amount" in chargebacks_df.columns
                else "N/A",
            ],
            [
                "Avg Resolution Time",
                f"{calculate_avg_resolution_time(chargebacks_df):.1f} days",
            ],
        ]

        dispute_df = pd.DataFrame(dispute_stats, columns=["Metric", "Value"])
        st.dataframe(dispute_df, hide_index=True, use_container_width=True)

    # Error analysis
    if "error_code" in transactions_df.columns:
        st.subheader("❌ Error Analysis")

        error_df = transactions_df[transactions_df["error_code"].notna()]
        if not error_df.empty:
            error_counts = error_df["error_code"].value_counts().head(10)

            fig = px.bar(
                x=error_counts.values,
                y=error_counts.index,
                orientation="h",
                title="Top 10 Error Codes",
                labels={"x": "Count", "y": "Error Code"},
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No error codes found in the data.")

    # Export functionality
    st.subheader("📥 Export Report")

    col1, col2, col3 = st.columns(3)

    with col1:
        if st.button("📊 Export Summary"):
            summary_data = generate_summary_export(transactions_df, chargebacks_df)
            st.download_button(
                "Download Summary CSV",
                data=summary_data.to_csv(index=False),
                file_name=f"financial_summary_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv",
            )

    with col2:
        if st.button("📈 Export Detailed"):
            detailed_data = generate_detailed_export(transactions_df, chargebacks_df)
            st.download_button(
                "Download Detailed CSV",
                data=detailed_data.to_csv(index=False),
                file_name=f"detailed_report_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv",
            )

    with col3:
        if st.button("📋 Export JSON"):
            json_data = generate_json_export(transactions_df, chargebacks_df)
            st.download_button(
                "Download Report JSON",
                data=json.dumps(json_data, indent=2, default=str),
                file_name=f"report_{datetime.now().strftime('%Y%m%d')}.json",
                mime="application/json",
            )


def calculate_avg_resolution_time(chargebacks_df: pd.DataFrame) -> float:
    """Calculate average resolution time for chargebacks."""
    if all(
        col in chargebacks_df.columns for col in ["dispute_date", "resolution_date"]
    ):
        resolved_df = chargebacks_df.dropna(subset=["resolution_date"])
        if not resolved_df.empty:
            resolved_df = resolved_df.copy()
            resolved_df["dispute_date"] = pd.to_datetime(resolved_df["dispute_date"])
            resolved_df["resolution_date"] = pd.to_datetime(
                resolved_df["resolution_date"]
            )
            resolved_df["resolution_days"] = (
                resolved_df["resolution_date"] - resolved_df["dispute_date"]
            ).dt.days
            return resolved_df["resolution_days"].mean()
    return 0.0


def generate_summary_export(
    transactions_df: pd.DataFrame, chargebacks_df: pd.DataFrame
) -> pd.DataFrame:
    """Generate summary data for export."""
    summary_data = {"Metric": [], "Value": []}

    # Add key metrics
    summary_data["Metric"].extend(
        [
            "Total Transactions",
            "Total Volume",
            "Success Rate",
            "Total Chargebacks",
            "Chargeback Rate",
            "Unique Customers",
        ]
    )

    summary_data["Value"].extend(
        [
            len(transactions_df),
            transactions_df["amount"].sum()
            if "amount" in transactions_df.columns
            else 0,
            len(transactions_df[transactions_df["status"] == "completed"])
            / len(transactions_df)
            * 100
            if "status" in transactions_df.columns
            else 0,
            len(chargebacks_df),
            len(chargebacks_df) / len(transactions_df) * 100
            if len(transactions_df) > 0
            else 0,
            transactions_df["customer_id"].nunique()
            if "customer_id" in transactions_df.columns
            else 0,
        ]
    )

    return pd.DataFrame(summary_data)


def generate_detailed_export(
    transactions_df: pd.DataFrame, chargebacks_df: pd.DataFrame
) -> pd.DataFrame:
    """Generate detailed data for export."""
    # Combine key metrics into a single dataframe
    detailed_data = []

    # Transaction summary by status
    if "status" in transactions_df.columns:
        status_summary = (
            transactions_df.groupby("status")
            .agg(
                {
                    "transaction_id": "count",
                    "amount": "sum" if "amount" in transactions_df.columns else "count",
                }
            )
            .reset_index()
        )
        status_summary.columns = ["Status", "Count", "Total_Amount"]
        detailed_data.append(status_summary)

    # Payment method summary
    if "pm_type" in transactions_df.columns:
        pm_summary = (
            transactions_df.groupby("pm_type")
            .agg(
                {
                    "transaction_id": "count",
                    "amount": ["sum", "mean"]
                    if "amount" in transactions_df.columns
                    else "count",
                }
            )
            .reset_index()
        )

        if "amount" in transactions_df.columns:
            pm_summary.columns = [
                "Payment_Method",
                "Count",
                "Total_Amount",
                "Avg_Amount",
            ]
        else:
            pm_summary.columns = ["Payment_Method", "Count"]

        detailed_data.append(pm_summary)

    # Return the first dataframe or empty if none available
    return detailed_data[0] if detailed_data else pd.DataFrame()


def generate_json_export(
    transactions_df: pd.DataFrame, chargebacks_df: pd.DataFrame
) -> dict:
    """Generate JSON export data."""
    return {
        "report_metadata": {
            "generated_at": datetime.now().isoformat(),
            "report_type": "financial_analysis",
            "data_period": {
                "start": transactions_df["timestamp"].min()
                if "timestamp" in transactions_df.columns
                else None,
                "end": transactions_df["timestamp"].max()
                if "timestamp" in transactions_df.columns
                else None,
            },
        },
        "summary_metrics": {
            "total_transactions": len(transactions_df),
            "total_volume": float(transactions_df["amount"].sum())
            if "amount" in transactions_df.columns
            else 0,
            "success_rate": len(
                transactions_df[transactions_df["status"] == "completed"]
            )
            / len(transactions_df)
            * 100
            if "status" in transactions_df.columns
            else 0,
            "chargeback_count": len(chargebacks_df),
            "chargeback_rate": len(chargebacks_df) / len(transactions_df) * 100
            if len(transactions_df) > 0
            else 0,
            "unique_customers": int(transactions_df["customer_id"].nunique())
            if "customer_id" in transactions_df.columns
            else 0,
        },
    }
