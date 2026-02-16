"""Dashboard overview page with key metrics and visualizations."""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from typing import Dict
import sys
from pathlib import Path

# Add parent to path
sys.path.insert(0, str(Path(__file__).parent.parent))
from components.metrics_cards import render_metrics_cards
from components.charts import (
    create_time_series_chart,
    create_pie_chart,
    create_bar_chart,
)


def render(data: Dict[str, pd.DataFrame]):
    """Render the dashboard overview page."""
    st.header("📊 Dashboard Overview")

    # Get main datasets
    transactions_df = data.get("transactions", pd.DataFrame())
    chargebacks_df = data.get("chargebacks", pd.DataFrame())
    enriched_df = data.get("enriched_transactions", transactions_df)

    if transactions_df.empty:
        st.warning("No transaction data available.")
        return

    # Key Metrics Section
    st.subheader("🎯 Key Performance Metrics")
    render_key_metrics(transactions_df, chargebacks_df)

    # Charts Section
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("📈 Transaction Volume Over Time")
        render_volume_time_series(transactions_df)

        st.subheader("💳 Payment Method Distribution")
        render_payment_method_chart(transactions_df)

    with col2:
        st.subheader("✅ Success Rate Trend")
        render_success_rate_chart(transactions_df)

        st.subheader("🎯 Transaction Size Distribution")
        render_transaction_size_chart(transactions_df)

    # Risk Analysis Section
    if not enriched_df.empty and "risk_score" in enriched_df.columns:
        st.subheader("⚠️ Risk Analysis")
        render_risk_analysis(enriched_df)

    # Chargeback Analysis Section
    if not chargebacks_df.empty:
        st.subheader("🔄 Chargeback Overview")
        render_chargeback_overview(chargebacks_df, transactions_df)


def render_key_metrics(transactions_df: pd.DataFrame, chargebacks_df: pd.DataFrame):
    """Render key performance metrics cards."""

    # Calculate metrics
    total_transactions = len(transactions_df)
    total_volume = (
        transactions_df["amount"].sum() if "amount" in transactions_df.columns else 0
    )
    avg_transaction = (
        transactions_df["amount"].mean() if "amount" in transactions_df.columns else 0
    )

    success_count = (
        len(transactions_df[transactions_df["status"] == "completed"])
        if "status" in transactions_df.columns
        else total_transactions
    )
    success_rate = (
        (success_count / total_transactions * 100) if total_transactions > 0 else 0
    )

    chargeback_count = len(chargebacks_df)
    chargeback_rate = (
        (chargeback_count / total_transactions * 100) if total_transactions > 0 else 0
    )

    unique_customers = (
        transactions_df["customer_id"].nunique()
        if "customer_id" in transactions_df.columns
        else 0
    )

    # Display metrics in columns
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Volume", f"${total_volume:,.2f}", delta=None)
        st.metric("Avg Transaction", f"${avg_transaction:.2f}", delta=None)

    with col2:
        st.metric("Total Transactions", f"{total_transactions:,}", delta=None)
        st.metric("Success Rate", f"{success_rate:.1f}%", delta=None)

    with col3:
        st.metric("Chargebacks", f"{chargeback_count:,}", delta=None)
        st.metric("Chargeback Rate", f"{chargeback_rate:.2f}%", delta=None)

    with col4:
        st.metric("Unique Customers", f"{unique_customers:,}", delta=None)
        if "amount" in transactions_df.columns and unique_customers > 0:
            avg_per_customer = total_volume / unique_customers
            st.metric("Avg per Customer", f"${avg_per_customer:.2f}", delta=None)


def render_volume_time_series(transactions_df: pd.DataFrame):
    """Render transaction volume time series chart."""
    if (
        "timestamp" not in transactions_df.columns
        or "amount" not in transactions_df.columns
    ):
        st.info("Timestamp or amount data not available for time series.")
        return

    # Prepare data
    df = transactions_df.copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df["date"] = df["timestamp"].dt.date

    daily_volume = df.groupby("date")["amount"].sum().reset_index()

    # Create chart
    fig = px.line(
        daily_volume,
        x="date",
        y="amount",
        title="Daily Transaction Volume",
        labels={"amount": "Volume ($)", "date": "Date"},
    )

    fig.update_layout(height=300, showlegend=False, margin=dict(l=0, r=0, t=30, b=0))

    st.plotly_chart(fig, use_container_width=True)


def render_success_rate_chart(transactions_df: pd.DataFrame):
    """Render success rate trend chart."""
    if (
        "timestamp" not in transactions_df.columns
        or "status" not in transactions_df.columns
    ):
        st.info("Timestamp or status data not available for success rate.")
        return

    # Prepare data
    df = transactions_df.copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df["date"] = df["timestamp"].dt.date

    daily_stats = (
        df.groupby("date")
        .agg(
            {
                "status": [
                    lambda x: len(x),  # total
                    lambda x: (x == "completed").sum(),  # successful
                ]
            }
        )
        .reset_index()
    )

    daily_stats.columns = ["date", "total", "successful"]
    daily_stats["success_rate"] = (
        daily_stats["successful"] / daily_stats["total"] * 100
    ).fillna(0)

    # Create chart
    fig = px.line(
        daily_stats,
        x="date",
        y="success_rate",
        title="Daily Success Rate",
        labels={"success_rate": "Success Rate (%)", "date": "Date"},
    )

    fig.update_layout(
        height=300,
        showlegend=False,
        margin=dict(l=0, r=0, t=30, b=0),
        yaxis=dict(range=[0, 100]),
    )

    st.plotly_chart(fig, use_container_width=True)


def render_payment_method_chart(transactions_df: pd.DataFrame):
    """Render payment method distribution chart."""
    if "pm_type" not in transactions_df.columns:
        st.info("Payment method data not available.")
        return

    # Prepare data
    pm_counts = transactions_df["pm_type"].value_counts()

    # Create pie chart
    fig = px.pie(
        values=pm_counts.values,
        names=pm_counts.index,
        title="Payment Method Distribution",
    )

    fig.update_layout(height=300, margin=dict(l=0, r=0, t=30, b=0))

    st.plotly_chart(fig, use_container_width=True)


def render_transaction_size_chart(transactions_df: pd.DataFrame):
    """Render transaction size distribution chart."""
    if "amount" not in transactions_df.columns:
        st.info("Amount data not available for size distribution.")
        return

    # Create size categories
    amounts = pd.to_numeric(transactions_df["amount"], errors="coerce").dropna()

    bins = [0, 50, 200, 1000, 5000, float("inf")]
    labels = ["$0-50", "$50-200", "$200-1K", "$1K-5K", "$5K+"]

    size_categories = pd.cut(amounts, bins=bins, labels=labels, include_lowest=True)
    size_counts = size_categories.value_counts()

    # Create bar chart
    fig = px.bar(
        x=size_counts.index,
        y=size_counts.values,
        title="Transaction Size Distribution",
        labels={"x": "Transaction Size", "y": "Count"},
    )

    fig.update_layout(height=300, showlegend=False, margin=dict(l=0, r=0, t=30, b=0))

    st.plotly_chart(fig, use_container_width=True)


def render_risk_analysis(enriched_df: pd.DataFrame):
    """Render risk analysis section."""
    col1, col2 = st.columns(2)

    with col1:
        # Risk score distribution
        if "risk_score" in enriched_df.columns:
            risk_scores = pd.to_numeric(
                enriched_df["risk_score"], errors="coerce"
            ).dropna()

            fig = px.histogram(
                x=risk_scores,
                nbins=20,
                title="Risk Score Distribution",
                labels={"x": "Risk Score", "y": "Count"},
            )

            fig.update_layout(
                height=250, showlegend=False, margin=dict(l=0, r=0, t=30, b=0)
            )

            st.plotly_chart(fig, use_container_width=True)

    with col2:
        # Risk category breakdown
        if "risk_category" in enriched_df.columns:
            risk_categories = enriched_df["risk_category"].value_counts()

            fig = px.pie(
                values=risk_categories.values,
                names=risk_categories.index,
                title="Risk Category Breakdown",
                color_discrete_map={"low": "green", "medium": "orange", "high": "red"},
            )

            fig.update_layout(height=250, margin=dict(l=0, r=0, t=30, b=0))

            st.plotly_chart(fig, use_container_width=True)


def render_chargeback_overview(
    chargebacks_df: pd.DataFrame, transactions_df: pd.DataFrame
):
    """Render chargeback overview section."""
    col1, col2 = st.columns(2)

    with col1:
        # Chargeback reasons
        if "reason_code" in chargebacks_df.columns:
            reason_counts = chargebacks_df["reason_code"].value_counts().head(5)

            fig = px.bar(
                x=reason_counts.values,
                y=reason_counts.index,
                orientation="h",
                title="Top Chargeback Reasons",
                labels={"x": "Count", "y": "Reason"},
            )

            fig.update_layout(
                height=250, showlegend=False, margin=dict(l=0, r=0, t=30, b=0)
            )

            st.plotly_chart(fig, use_container_width=True)

    with col2:
        # Chargeback status
        if "status" in chargebacks_df.columns:
            status_counts = chargebacks_df["status"].value_counts()

            fig = px.pie(
                values=status_counts.values,
                names=status_counts.index,
                title="Chargeback Status Distribution",
            )

            fig.update_layout(height=250, margin=dict(l=0, r=0, t=30, b=0))

            st.plotly_chart(fig, use_container_width=True)
