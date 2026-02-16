"""Metrics cards components for displaying KPIs."""

import streamlit as st
import pandas as pd
from typing import Dict, Any, Optional


def render_metrics_cards(metrics: Dict[str, Any], columns: int = 4):
    """Render a set of metric cards in columns."""
    
    if not metrics:
        st.warning("No metrics available to display.")
        return
    
    # Split metrics into chunks for columns
    metric_items = list(metrics.items())
    chunk_size = len(metric_items) // columns + (1 if len(metric_items) % columns else 0)
    
    cols = st.columns(columns)
    
    for i, (key, value) in enumerate(metric_items):
        col_idx = i // chunk_size
        if col_idx < len(cols):
            with cols[col_idx]:
                # Format the key as a readable title
                title = key.replace('_', ' ').title()
                
                # Format the value based on its type
                if isinstance(value, float):
                    if 'rate' in key.lower() or 'percentage' in key.lower():
                        formatted_value = f"{value:.2f}%"
                    elif 'amount' in key.lower() or 'volume' in key.lower():
                        formatted_value = f"${value:,.2f}"
                    else:
                        formatted_value = f"{value:.2f}"
                elif isinstance(value, int):
                    formatted_value = f"{value:,}"
                else:
                    formatted_value = str(value)
                
                st.metric(title, formatted_value)


def render_kpi_card(title: str, value: Any, delta: Optional[float] = None, 
                   delta_color: str = "normal", help_text: Optional[str] = None):
    """Render a single KPI card with optional delta and help text."""
    
    # Format value based on type
    if isinstance(value, float):
        if 'rate' in title.lower() or '%' in str(value):
            formatted_value = f"{value:.2f}%"
        elif '$' in str(value) or 'amount' in title.lower() or 'volume' in title.lower():
            formatted_value = f"${value:,.2f}"
        else:
            formatted_value = f"{value:.2f}"
    elif isinstance(value, int):
        formatted_value = f"{value:,}"
    else:
        formatted_value = str(value)
    
    # Format delta if provided
    formatted_delta = None
    if delta is not None:
        if isinstance(delta, float):
            formatted_delta = f"{delta:+.2f}%"
        else:
            formatted_delta = str(delta)
    
    st.metric(
        label=title,
        value=formatted_value,
        delta=formatted_delta,
        help=help_text
    )


def render_financial_summary_cards(transactions_df: pd.DataFrame, chargebacks_df: pd.DataFrame):
    """Render financial summary cards."""
    
    col1, col2, col3, col4 = st.columns(4)
    
    # Calculate metrics
    total_transactions = len(transactions_df)
    total_volume = transactions_df['amount'].sum() if 'amount' in transactions_df.columns else 0
    avg_transaction = transactions_df['amount'].mean() if 'amount' in transactions_df.columns and total_transactions > 0 else 0
    
    success_count = len(transactions_df[transactions_df['status'] == 'completed']) if 'status' in transactions_df.columns else total_transactions
    success_rate = (success_count / total_transactions * 100) if total_transactions > 0 else 0
    
    chargeback_count = len(chargebacks_df)
    chargeback_rate = (chargeback_count / total_transactions * 100) if total_transactions > 0 else 0
    
    unique_customers = transactions_df['customer_id'].nunique() if 'customer_id' in transactions_df.columns else 0
    
    with col1:
        render_kpi_card(
            "Total Volume",
            total_volume,
            help_text="Total transaction volume in USD"
        )
    
    with col2:
        render_kpi_card(
            "Total Transactions",
            total_transactions,
            help_text="Total number of transactions processed"
        )
    
    with col3:
        render_kpi_card(
            "Success Rate",
            success_rate,
            help_text="Percentage of successful transactions"
        )
    
    with col4:
        render_kpi_card(
            "Chargeback Rate", 
            chargeback_rate,
            help_text="Percentage of transactions that resulted in chargebacks"
        )


def render_performance_cards(transactions_df: pd.DataFrame):
    """Render performance-related metric cards."""
    
    if transactions_df.empty:
        st.warning("No data available for performance metrics.")
        return
    
    col1, col2, col3, col4 = st.columns(4)
    
    # Calculate performance metrics
    total_count = len(transactions_df)
    
    if 'status' in transactions_df.columns:
        successful_count = len(transactions_df[transactions_df['status'] == 'completed'])
        failed_count = len(transactions_df[transactions_df['status'] == 'failed'])
        success_rate = (successful_count / total_count * 100) if total_count > 0 else 0
        failure_rate = (failed_count / total_count * 100) if total_count > 0 else 0
    else:
        successful_count = total_count
        failed_count = 0
        success_rate = 100.0
        failure_rate = 0.0
    
    with col1:
        render_kpi_card("Successful Transactions", successful_count)
    
    with col2:
        render_kpi_card("Failed Transactions", failed_count)
    
    with col3:
        render_kpi_card("Success Rate", success_rate)
    
    with col4:
        render_kpi_card("Failure Rate", failure_rate)


def render_risk_cards(enriched_df: pd.DataFrame):
    """Render risk-related metric cards."""
    
    if enriched_df.empty:
        st.warning("No enriched data available for risk metrics.")
        return
    
    col1, col2, col3, col4 = st.columns(4)
    
    # Risk score metrics
    if 'risk_score' in enriched_df.columns:
        risk_scores = pd.to_numeric(enriched_df['risk_score'], errors='coerce').dropna()
        
        avg_risk = risk_scores.mean() if len(risk_scores) > 0 else 0
        high_risk_count = (risk_scores >= 0.7).sum() if len(risk_scores) > 0 else 0
        high_risk_rate = (high_risk_count / len(risk_scores) * 100) if len(risk_scores) > 0 else 0
        max_risk = risk_scores.max() if len(risk_scores) > 0 else 0
    else:
        avg_risk = high_risk_count = high_risk_rate = max_risk = 0
    
    with col1:
        render_kpi_card("Average Risk Score", avg_risk, help_text="Average risk score across all transactions")
    
    with col2:
        render_kpi_card("High Risk Transactions", high_risk_count, help_text="Transactions with risk score ≥ 0.7")
    
    with col3:
        render_kpi_card("High Risk Rate", high_risk_rate, help_text="Percentage of high-risk transactions")
    
    with col4:
        render_kpi_card("Maximum Risk Score", max_risk, help_text="Highest risk score observed")


def render_customer_cards(transactions_df: pd.DataFrame):
    """Render customer-related metric cards."""
    
    if 'customer_id' not in transactions_df.columns:
        st.warning("Customer ID data not available.")
        return
    
    col1, col2, col3, col4 = st.columns(4)
    
    # Customer metrics
    unique_customers = transactions_df['customer_id'].nunique()
    total_transactions = len(transactions_df)
    avg_transactions_per_customer = total_transactions / unique_customers if unique_customers > 0 else 0
    
    if 'amount' in transactions_df.columns:
        total_volume = transactions_df['amount'].sum()
        avg_spend_per_customer = total_volume / unique_customers if unique_customers > 0 else 0
        
        customer_spending = transactions_df.groupby('customer_id')['amount'].sum()
        top_customer_spend = customer_spending.max()
    else:
        avg_spend_per_customer = top_customer_spend = 0
    
    with col1:
        render_kpi_card("Unique Customers", unique_customers)
    
    with col2:
        render_kpi_card("Avg Transactions/Customer", avg_transactions_per_customer)
    
    with col3:
        if 'amount' in transactions_df.columns:
            render_kpi_card("Avg Spend/Customer", avg_spend_per_customer)
        else:
            st.metric("Avg Spend/Customer", "N/A")
    
    with col4:
        if 'amount' in transactions_df.columns:
            render_kpi_card("Top Customer Spend", top_customer_spend)
        else:
            st.metric("Top Customer Spend", "N/A")


def render_time_period_cards(transactions_df: pd.DataFrame):
    """Render time period metric cards."""
    
    if 'timestamp' not in transactions_df.columns:
        st.warning("Timestamp data not available.")
        return
    
    col1, col2, col3, col4 = st.columns(4)
    
    # Time-based calculations
    df = transactions_df.copy()
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    
    # Date range
    date_range = (df['timestamp'].max() - df['timestamp'].min()).days
    total_transactions = len(df)
    
    # Daily averages
    daily_transactions = total_transactions / max(date_range, 1)
    
    if 'amount' in df.columns:
        total_volume = df['amount'].sum()
        daily_volume = total_volume / max(date_range, 1)
    else:
        daily_volume = 0
    
    # Peak day
    daily_counts = df.groupby(df['timestamp'].dt.date).size()
    peak_day_transactions = daily_counts.max() if len(daily_counts) > 0 else 0
    
    with col1:
        render_kpi_card("Date Range (Days)", date_range)
    
    with col2:
        render_kpi_card("Daily Avg Transactions", daily_transactions)
    
    with col3:
        if 'amount' in df.columns:
            render_kpi_card("Daily Avg Volume", daily_volume)
        else:
            st.metric("Daily Avg Volume", "N/A")
    
    with col4:
        render_kpi_card("Peak Day Transactions", peak_day_transactions)


def render_payment_method_cards(transactions_df: pd.DataFrame):
    """Render payment method metric cards."""
    
    if 'pm_type' not in transactions_df.columns:
        st.warning("Payment method data not available.")
        return
    
    # Payment method analysis
    pm_counts = transactions_df['pm_type'].value_counts()
    total_transactions = len(transactions_df)
    
    # Get top payment methods
    top_pm = pm_counts.index[0] if len(pm_counts) > 0 else "N/A"
    top_pm_count = pm_counts.iloc[0] if len(pm_counts) > 0 else 0
    top_pm_share = (top_pm_count / total_transactions * 100) if total_transactions > 0 else 0
    
    payment_methods_count = len(pm_counts)
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        render_kpi_card("Payment Methods", payment_methods_count)
    
    with col2:
        render_kpi_card("Top Payment Method", top_pm)
    
    with col3:
        render_kpi_card("Top PM Transactions", top_pm_count)
    
    with col4:
        render_kpi_card("Top PM Market Share", top_pm_share)


def render_chargeback_cards(chargebacks_df: pd.DataFrame, transactions_df: pd.DataFrame):
    """Render chargeback-related metric cards."""
    
    col1, col2, col3, col4 = st.columns(4)
    
    # Chargeback metrics
    total_chargebacks = len(chargebacks_df)
    total_transactions = len(transactions_df) if not transactions_df.empty else 1
    chargeback_rate = (total_chargebacks / total_transactions * 100) if total_transactions > 0 else 0
    
    if 'amount' in chargebacks_df.columns and not chargebacks_df.empty:
        total_chargeback_amount = chargebacks_df['amount'].sum()
        avg_chargeback_amount = chargebacks_df['amount'].mean()
    else:
        total_chargeback_amount = avg_chargeback_amount = 0
    
    if 'status' in chargebacks_df.columns:
        resolved_count = len(chargebacks_df[chargebacks_df['status'] == 'resolved'])
        resolution_rate = (resolved_count / total_chargebacks * 100) if total_chargebacks > 0 else 0
    else:
        resolved_count = 0
        resolution_rate = 0
    
    with col1:
        render_kpi_card("Total Chargebacks", total_chargebacks)
    
    with col2:
        render_kpi_card("Chargeback Rate", chargeback_rate)
    
    with col3:
        render_kpi_card("Chargeback Amount", total_chargeback_amount)
    
    with col4:
        render_kpi_card("Resolution Rate", resolution_rate)