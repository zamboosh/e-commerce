"""Transaction analysis page with detailed transaction insights."""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from typing import Dict
import numpy as np
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from components.filters import render_date_filter, render_amount_filter
from components.charts import create_correlation_heatmap


def render(data: Dict[str, pd.DataFrame]):
    """Render the transaction analysis page."""
    st.header("💳 Transaction Analysis")

    transactions_df = data.get("transactions", pd.DataFrame())
    enriched_df = data.get("enriched_transactions", transactions_df)

    if transactions_df.empty:
        st.warning("No transaction data available.")
        return

    # Filters
    with st.sidebar:
        st.subheader("🔍 Filters")

        # Date filter
        if "timestamp" in transactions_df.columns:
            date_range = render_date_filter(transactions_df)
            if date_range:
                transactions_df = filter_by_date(transactions_df, date_range)
                enriched_df = (
                    filter_by_date(enriched_df, date_range)
                    if not enriched_df.empty
                    else enriched_df
                )

        # Amount filter
        if "amount" in transactions_df.columns:
            amount_range = render_amount_filter(transactions_df)
            if amount_range:
                transactions_df = filter_by_amount(transactions_df, amount_range)
                enriched_df = (
                    filter_by_amount(enriched_df, amount_range)
                    if not enriched_df.empty
                    else enriched_df
                )

        # Status filter
        if "status" in transactions_df.columns:
            status_options = st.multiselect(
                "Transaction Status",
                options=transactions_df["status"].unique(),
                default=transactions_df["status"].unique(),
            )
            if status_options:
                transactions_df = transactions_df[
                    transactions_df["status"].isin(status_options)
                ]
                enriched_df = (
                    enriched_df[enriched_df["status"].isin(status_options)]
                    if not enriched_df.empty
                    else enriched_df
                )

        # Payment method filter
        if "pm_type" in transactions_df.columns:
            pm_options = st.multiselect(
                "Payment Methods",
                options=transactions_df["pm_type"].unique(),
                default=transactions_df["pm_type"].unique(),
            )
            if pm_options:
                transactions_df = transactions_df[
                    transactions_df["pm_type"].isin(pm_options)
                ]
                enriched_df = (
                    enriched_df[enriched_df["pm_type"].isin(pm_options)]
                    if not enriched_df.empty
                    else enriched_df
                )

    # Summary metrics after filtering
    render_filtered_summary(transactions_df)

    # Analysis tabs
    tab1, tab2, tab3, tab4 = st.tabs(
        [
            "📊 Overview",
            "💰 Amount Analysis",
            "⏰ Time Patterns",
            "🔄 Customer Behavior",
        ]
    )

    with tab1:
        render_transaction_overview(transactions_df)

    with tab2:
        render_amount_analysis(transactions_df)

    with tab3:
        render_time_analysis(transactions_df)

    with tab4:
        render_customer_analysis(
            enriched_df if not enriched_df.empty else transactions_df
        )


def filter_by_date(df: pd.DataFrame, date_range: tuple) -> pd.DataFrame:
    """Filter dataframe by date range."""
    if "timestamp" not in df.columns:
        return df

    start_date, end_date = date_range
    df_filtered = df.copy()
    df_filtered["timestamp"] = pd.to_datetime(df_filtered["timestamp"])

    return df_filtered[
        (df_filtered["timestamp"].dt.date >= start_date)
        & (df_filtered["timestamp"].dt.date <= end_date)
    ]


def filter_by_amount(df: pd.DataFrame, amount_range: tuple) -> pd.DataFrame:
    """Filter dataframe by amount range."""
    if "amount" not in df.columns:
        return df

    min_amount, max_amount = amount_range
    amounts = pd.to_numeric(df["amount"], errors="coerce")

    return df[(amounts >= min_amount) & (amounts <= max_amount)]


def render_filtered_summary(transactions_df: pd.DataFrame):
    """Render summary metrics for filtered data."""
    col1, col2, col3, col4 = st.columns(4)

    total_count = len(transactions_df)
    total_volume = (
        transactions_df["amount"].sum() if "amount" in transactions_df.columns else 0
    )
    avg_amount = (
        transactions_df["amount"].mean()
        if "amount" in transactions_df.columns and total_count > 0
        else 0
    )

    success_count = (
        len(transactions_df[transactions_df["status"] == "completed"])
        if "status" in transactions_df.columns
        else total_count
    )
    success_rate = (success_count / total_count * 100) if total_count > 0 else 0

    with col1:
        st.metric("Filtered Transactions", f"{total_count:,}")

    with col2:
        st.metric("Total Volume", f"${total_volume:,.2f}")

    with col3:
        st.metric("Average Amount", f"${avg_amount:.2f}")

    with col4:
        st.metric("Success Rate", f"{success_rate:.1f}%")


def render_transaction_overview(transactions_df: pd.DataFrame):
    """Render transaction overview charts."""

    col1, col2 = st.columns(2)

    with col1:
        # Status distribution
        if "status" in transactions_df.columns:
            status_counts = transactions_df["status"].value_counts()

            fig = px.pie(
                values=status_counts.values,
                names=status_counts.index,
                title="Transaction Status Distribution",
                color_discrete_map={
                    "completed": "green",
                    "failed": "red",
                    "pending": "orange",
                },
            )
            st.plotly_chart(fig, use_container_width=True)

        # Payment method performance
        if all(col in transactions_df.columns for col in ["pm_type", "status"]):
            pm_performance = (
                transactions_df.groupby("pm_type")
                .agg({"status": ["count", lambda x: (x == "completed").sum()]})
                .round(2)
            )

            pm_performance.columns = ["total", "successful"]
            pm_performance["success_rate"] = (
                pm_performance["successful"] / pm_performance["total"] * 100
            ).round(1)

            fig = px.bar(
                pm_performance.reset_index(),
                x="pm_type",
                y="success_rate",
                title="Success Rate by Payment Method",
                labels={
                    "pm_type": "Payment Method",
                    "success_rate": "Success Rate (%)",
                },
            )
            st.plotly_chart(fig, use_container_width=True)

    with col2:
        # Error code analysis
        if "error_code" in transactions_df.columns:
            error_df = transactions_df[transactions_df["error_code"].notna()]
            if not error_df.empty:
                error_counts = error_df["error_code"].value_counts().head(10)

                fig = px.bar(
                    x=error_counts.values,
                    y=error_counts.index,
                    orientation="h",
                    title="Top Error Codes",
                    labels={"x": "Count", "y": "Error Code"},
                )
                st.plotly_chart(fig, use_container_width=True)

        # Transaction volume by payment method
        if all(col in transactions_df.columns for col in ["pm_type", "amount"]):
            pm_volume = (
                transactions_df.groupby("pm_type")["amount"]
                .sum()
                .sort_values(ascending=True)
            )

            fig = px.bar(
                x=pm_volume.values,
                y=pm_volume.index,
                orientation="h",
                title="Volume by Payment Method",
                labels={"x": "Volume ($)", "y": "Payment Method"},
            )
            st.plotly_chart(fig, use_container_width=True)


def render_amount_analysis(transactions_df: pd.DataFrame):
    """Render amount-based analysis."""

    if "amount" not in transactions_df.columns:
        st.warning("Amount data not available.")
        return

    amounts = pd.to_numeric(transactions_df["amount"], errors="coerce").dropna()

    col1, col2 = st.columns(2)

    with col1:
        # Amount distribution histogram
        fig = px.histogram(
            x=amounts,
            nbins=30,
            title="Transaction Amount Distribution",
            labels={"x": "Amount ($)", "y": "Count"},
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

        # Amount statistics
        st.subheader("📈 Amount Statistics")
        stats_df = pd.DataFrame(
            {
                "Statistic": [
                    "Mean",
                    "Median",
                    "Standard Deviation",
                    "Min",
                    "Max",
                    "Q1",
                    "Q3",
                ],
                "Value": [
                    f"${amounts.mean():.2f}",
                    f"${amounts.median():.2f}",
                    f"${amounts.std():.2f}",
                    f"${amounts.min():.2f}",
                    f"${amounts.max():.2f}",
                    f"${amounts.quantile(0.25):.2f}",
                    f"${amounts.quantile(0.75):.2f}",
                ],
            }
        )
        st.dataframe(stats_df, use_container_width=True)

    with col2:
        # Box plot
        fig = px.box(
            y=amounts, title="Amount Distribution Box Plot", labels={"y": "Amount ($)"}
        )
        st.plotly_chart(fig, use_container_width=True)

        # Amount categories
        bins = [0, 50, 200, 1000, 5000, float("inf")]
        labels = ["$0-50", "$50-200", "$200-1K", "$1K-5K", "$5K+"]
        amount_categories = pd.cut(
            amounts, bins=bins, labels=labels, include_lowest=True
        )
        category_counts = amount_categories.value_counts()

        fig = px.bar(
            x=category_counts.index,
            y=category_counts.values,
            title="Transactions by Amount Category",
            labels={"x": "Amount Category", "y": "Count"},
        )
        st.plotly_chart(fig, use_container_width=True)

    # Amount vs Success Rate Analysis
    if "status" in transactions_df.columns:
        st.subheader("💰 Amount vs Success Rate")

        # Create amount bins for success rate analysis
        transactions_with_bins = transactions_df.copy()
        transactions_with_bins["amount_bin"] = pd.cut(
            pd.to_numeric(transactions_with_bins["amount"], errors="coerce"),
            bins=10,
            precision=0,
        )

        success_by_amount = (
            transactions_with_bins.groupby("amount_bin")
            .agg({"status": ["count", lambda x: (x == "completed").sum()]})
            .round(2)
        )

        success_by_amount.columns = ["total", "successful"]
        success_by_amount["success_rate"] = (
            success_by_amount["successful"] / success_by_amount["total"] * 100
        ).round(1)
        success_by_amount = success_by_amount.reset_index()

        fig = px.bar(
            success_by_amount,
            x="amount_bin",
            y="success_rate",
            title="Success Rate by Amount Range",
            labels={"amount_bin": "Amount Range", "success_rate": "Success Rate (%)"},
        )
        fig.update_xaxes(tickangle=45)
        st.plotly_chart(fig, use_container_width=True)


def render_time_analysis(transactions_df: pd.DataFrame):
    """Render time-based analysis."""

    if "timestamp" not in transactions_df.columns:
        st.warning("Timestamp data not available.")
        return

    df = transactions_df.copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df["hour"] = df["timestamp"].dt.hour
    df["day_of_week"] = df["timestamp"].dt.day_name()
    df["date"] = df["timestamp"].dt.date

    col1, col2 = st.columns(2)

    with col1:
        # Hourly distribution
        hourly_counts = df["hour"].value_counts().sort_index()

        fig = px.bar(
            x=hourly_counts.index,
            y=hourly_counts.values,
            title="Transactions by Hour of Day",
            labels={"x": "Hour", "y": "Count"},
        )
        st.plotly_chart(fig, use_container_width=True)

        # Day of week distribution
        day_order = [
            "Monday",
            "Tuesday",
            "Wednesday",
            "Thursday",
            "Friday",
            "Saturday",
            "Sunday",
        ]
        dow_counts = df["day_of_week"].value_counts().reindex(day_order, fill_value=0)

        fig = px.bar(
            x=dow_counts.index,
            y=dow_counts.values,
            title="Transactions by Day of Week",
            labels={"x": "Day", "y": "Count"},
        )
        fig.update_xaxes(tickangle=45)
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        # Daily transaction count
        daily_counts = df.groupby("date").size()

        fig = px.line(
            x=daily_counts.index,
            y=daily_counts.values,
            title="Daily Transaction Count",
            labels={"x": "Date", "y": "Count"},
        )
        st.plotly_chart(fig, use_container_width=True)

        # Daily volume if amount available
        if "amount" in df.columns:
            daily_volume = df.groupby("date")["amount"].sum()

            fig = px.line(
                x=daily_volume.index,
                y=daily_volume.values,
                title="Daily Transaction Volume",
                labels={"x": "Date", "y": "Volume ($)"},
            )
            st.plotly_chart(fig, use_container_width=True)

    # Heatmap of hourly patterns
    st.subheader("🔥 Transaction Heatmap")

    # Create heatmap data
    df["day_num"] = df["timestamp"].dt.dayofweek
    heatmap_data = df.groupby(["day_num", "hour"]).size().unstack(fill_value=0)

    if not heatmap_data.empty:
        day_labels = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

        fig = px.imshow(
            heatmap_data.values,
            x=heatmap_data.columns,
            y=day_labels,
            title="Transaction Volume Heatmap (Day vs Hour)",
            labels={"x": "Hour", "y": "Day of Week", "color": "Count"},
            aspect="auto",
        )
        st.plotly_chart(fig, use_container_width=True)


def render_customer_analysis(transactions_df: pd.DataFrame):
    """Render customer behavior analysis."""

    if "customer_id" not in transactions_df.columns:
        st.warning("Customer ID data not available.")
        return

    col1, col2 = st.columns(2)

    with col1:
        # Customer transaction frequency
        customer_freq = transactions_df["customer_id"].value_counts()

        fig = px.histogram(
            x=customer_freq.values,
            nbins=20,
            title="Customer Transaction Frequency",
            labels={"x": "Number of Transactions", "y": "Number of Customers"},
        )
        st.plotly_chart(fig, use_container_width=True)

        # Top customers by transaction count
        top_customers = customer_freq.head(10)

        fig = px.bar(
            x=top_customers.values,
            y=[f"Customer {i + 1}" for i in range(len(top_customers))],
            orientation="h",
            title="Top 10 Customers by Transaction Count",
            labels={"x": "Transaction Count", "y": "Customer"},
        )
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        # Customer spending analysis
        if "amount" in transactions_df.columns:
            customer_spending = transactions_df.groupby("customer_id")["amount"].sum()

            fig = px.histogram(
                x=customer_spending.values,
                nbins=20,
                title="Customer Total Spending Distribution",
                labels={"x": "Total Spending ($)", "y": "Number of Customers"},
            )
            st.plotly_chart(fig, use_container_width=True)

            # Top customers by spending
            top_spenders = customer_spending.nlargest(10)

            fig = px.bar(
                x=top_spenders.values,
                y=[f"Customer {i + 1}" for i in range(len(top_spenders))],
                orientation="h",
                title="Top 10 Customers by Total Spending",
                labels={"x": "Total Spending ($)", "y": "Customer"},
            )
            st.plotly_chart(fig, use_container_width=True)

    # Customer segments if available
    if "customer_segment" in transactions_df.columns:
        st.subheader("👥 Customer Segmentation")

        segment_counts = transactions_df["customer_segment"].value_counts()

        fig = px.pie(
            values=segment_counts.values,
            names=segment_counts.index,
            title="Customer Segment Distribution",
        )
        st.plotly_chart(fig, use_container_width=True)

        # Segment performance
        if "amount" in transactions_df.columns:
            segment_performance = (
                transactions_df.groupby("customer_segment")
                .agg({"amount": ["sum", "mean", "count"]})
                .round(2)
            )

            segment_performance.columns = [
                "Total Volume",
                "Avg Transaction",
                "Transaction Count",
            ]
            st.dataframe(segment_performance, use_container_width=True)
