"""Filter components for data analysis."""

import streamlit as st
import pandas as pd
from typing import Tuple, Optional, List
from datetime import datetime, date


def render_date_filter(df: pd.DataFrame, column: str = 'timestamp') -> Optional[Tuple[date, date]]:
    """Render date range filter."""
    
    if column not in df.columns:
        return None
    
    dates = pd.to_datetime(df[column], errors='coerce').dropna()
    if dates.empty:
        st.warning(f"No valid dates found in {column} column.")
        return None
    
    min_date = dates.min().date()
    max_date = dates.max().date()
    
    date_range = st.date_input(
        "Date Range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
        help="Select the date range for analysis"
    )
    
    if len(date_range) == 2:
        return date_range
    elif len(date_range) == 1:
        return (date_range[0], date_range[0])
    
    return None


def render_amount_filter(df: pd.DataFrame, column: str = 'amount') -> Optional[Tuple[float, float]]:
    """Render amount range filter."""
    
    if column not in df.columns:
        return None
    
    amounts = pd.to_numeric(df[column], errors='coerce').dropna()
    if amounts.empty:
        st.warning(f"No valid amounts found in {column} column.")
        return None
    
    min_amount = float(amounts.min())
    max_amount = float(amounts.max())
    
    # Use logarithmic scale for better UX with wide ranges
    if max_amount > min_amount * 100:
        # Wide range - use select boxes for common ranges
        amount_ranges = {
            "All": (min_amount, max_amount),
            "$0 - $100": (0, 100),
            "$100 - $500": (100, 500),
            "$500 - $2,000": (500, 2000),
            "$2,000 - $10,000": (2000, 10000),
            f"$10,000+": (10000, max_amount),
            "Custom": None
        }
        
        range_option = st.selectbox(
            "Amount Range",
            options=list(amount_ranges.keys()),
            help="Select amount range for filtering"
        )
        
        if range_option == "Custom":
            amount_range = st.slider(
                "Custom Amount Range",
                min_value=min_amount,
                max_value=max_amount,
                value=(min_amount, max_amount),
                format="$%.2f"
            )
        else:
            amount_range = amount_ranges[range_option]
    else:
        # Narrow range - use slider
        amount_range = st.slider(
            "Amount Range",
            min_value=min_amount,
            max_value=max_amount,
            value=(min_amount, max_amount),
            format="$%.2f",
            help="Select the amount range for filtering"
        )
    
    return amount_range


def render_status_filter(df: pd.DataFrame, column: str = 'status') -> Optional[List[str]]:
    """Render status multiselect filter."""
    
    if column not in df.columns:
        return None
    
    unique_statuses = df[column].dropna().unique().tolist()
    if not unique_statuses:
        return None
    
    selected_statuses = st.multiselect(
        "Transaction Status",
        options=unique_statuses,
        default=unique_statuses,
        help="Select which transaction statuses to include"
    )
    
    return selected_statuses if selected_statuses else None


def render_payment_method_filter(df: pd.DataFrame, column: str = 'pm_type') -> Optional[List[str]]:
    """Render payment method multiselect filter."""
    
    if column not in df.columns:
        return None
    
    unique_methods = df[column].dropna().unique().tolist()
    if not unique_methods:
        return None
    
    selected_methods = st.multiselect(
        "Payment Methods",
        options=unique_methods,
        default=unique_methods,
        help="Select which payment methods to include"
    )
    
    return selected_methods if selected_methods else None


def render_customer_filter(df: pd.DataFrame, column: str = 'customer_id') -> Optional[List[str]]:
    """Render customer ID filter (for top customers)."""
    
    if column not in df.columns:
        return None
    
    customer_counts = df[column].value_counts()
    top_customers = customer_counts.head(20).index.tolist()
    
    if not top_customers:
        return None
    
    filter_type = st.radio(
        "Customer Filter",
        options=["All Customers", "Top Customers", "Specific Customers"],
        help="Choose how to filter customers"
    )
    
    if filter_type == "All Customers":
        return None
    elif filter_type == "Top Customers":
        top_n = st.slider("Number of Top Customers", 5, 50, 10)
        return customer_counts.head(top_n).index.tolist()
    else:  # Specific Customers
        selected_customers = st.multiselect(
            "Select Customers",
            options=top_customers,
            help="Select specific customers to analyze"
        )
        return selected_customers if selected_customers else None


def render_risk_filter(df: pd.DataFrame, risk_column: str = 'risk_score', 
                      category_column: str = 'risk_category') -> Optional[dict]:
    """Render risk-based filters."""
    
    filters = {}
    
    # Risk score filter
    if risk_column in df.columns:
        risk_scores = pd.to_numeric(df[risk_column], errors='coerce').dropna()
        
        if not risk_scores.empty:
            min_risk = float(risk_scores.min())
            max_risk = float(risk_scores.max())
            
            risk_range = st.slider(
                "Risk Score Range",
                min_value=min_risk,
                max_value=max_risk,
                value=(min_risk, max_risk),
                format="%.3f",
                help="Filter by risk score range"
            )
            filters['risk_score_range'] = risk_range
    
    # Risk category filter
    if category_column in df.columns:
        risk_categories = df[category_column].dropna().unique().tolist()
        
        if risk_categories:
            selected_categories = st.multiselect(
                "Risk Categories",
                options=risk_categories,
                default=risk_categories,
                help="Select risk categories to include"
            )
            filters['risk_categories'] = selected_categories
    
    return filters if filters else None


def render_time_filters(df: pd.DataFrame, timestamp_column: str = 'timestamp') -> Optional[dict]:
    """Render time-based filters."""
    
    if timestamp_column not in df.columns:
        return None
    
    df_time = df.copy()
    df_time[timestamp_column] = pd.to_datetime(df_time[timestamp_column], errors='coerce')
    df_time = df_time.dropna(subset=[timestamp_column])
    
    if df_time.empty:
        return None
    
    filters = {}
    
    # Hour of day filter
    df_time['hour'] = df_time[timestamp_column].dt.hour
    hours = sorted(df_time['hour'].unique())
    
    selected_hours = st.multiselect(
        "Hours of Day",
        options=hours,
        default=hours,
        format_func=lambda x: f"{x:02d}:00",
        help="Select hours of day to include"
    )
    if selected_hours:
        filters['hours'] = selected_hours
    
    # Day of week filter
    df_time['day_name'] = df_time[timestamp_column].dt.day_name()
    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    available_days = [day for day in days if day in df_time['day_name'].values]
    
    selected_days = st.multiselect(
        "Days of Week",
        options=available_days,
        default=available_days,
        help="Select days of week to include"
    )
    if selected_days:
        filters['days_of_week'] = selected_days
    
    # Business hours toggle
    business_hours_only = st.checkbox(
        "Business Hours Only (9 AM - 5 PM)",
        value=False,
        help="Filter to show only business hours transactions"
    )
    if business_hours_only:
        filters['business_hours_only'] = True
    
    return filters if filters else None


def apply_filters(df: pd.DataFrame, **filters) -> pd.DataFrame:
    """Apply multiple filters to a dataframe."""
    
    filtered_df = df.copy()
    
    # Date range filter
    if 'date_range' in filters and filters['date_range'] is not None:
        start_date, end_date = filters['date_range']
        timestamp_col = filters.get('timestamp_column', 'timestamp')
        
        if timestamp_col in filtered_df.columns:
            dates = pd.to_datetime(filtered_df[timestamp_col], errors='coerce')
            mask = (dates.dt.date >= start_date) & (dates.dt.date <= end_date)
            filtered_df = filtered_df[mask]
    
    # Amount range filter
    if 'amount_range' in filters and filters['amount_range'] is not None:
        min_amount, max_amount = filters['amount_range']
        amount_col = filters.get('amount_column', 'amount')
        
        if amount_col in filtered_df.columns:
            amounts = pd.to_numeric(filtered_df[amount_col], errors='coerce')
            mask = (amounts >= min_amount) & (amounts <= max_amount)
            filtered_df = filtered_df[mask]
    
    # Status filter
    if 'statuses' in filters and filters['statuses'] is not None:
        status_col = filters.get('status_column', 'status')
        
        if status_col in filtered_df.columns:
            filtered_df = filtered_df[filtered_df[status_col].isin(filters['statuses'])]
    
    # Payment method filter
    if 'payment_methods' in filters and filters['payment_methods'] is not None:
        pm_col = filters.get('payment_method_column', 'pm_type')
        
        if pm_col in filtered_df.columns:
            filtered_df = filtered_df[filtered_df[pm_col].isin(filters['payment_methods'])]
    
    # Customer filter
    if 'customers' in filters and filters['customers'] is not None:
        customer_col = filters.get('customer_column', 'customer_id')
        
        if customer_col in filtered_df.columns:
            filtered_df = filtered_df[filtered_df[customer_col].isin(filters['customers'])]
    
    # Risk filters
    if 'risk_score_range' in filters:
        min_risk, max_risk = filters['risk_score_range']
        risk_col = filters.get('risk_score_column', 'risk_score')
        
        if risk_col in filtered_df.columns:
            risk_scores = pd.to_numeric(filtered_df[risk_col], errors='coerce')
            mask = (risk_scores >= min_risk) & (risk_scores <= max_risk)
            filtered_df = filtered_df[mask]
    
    if 'risk_categories' in filters and filters['risk_categories']:
        risk_cat_col = filters.get('risk_category_column', 'risk_category')
        
        if risk_cat_col in filtered_df.columns:
            filtered_df = filtered_df[filtered_df[risk_cat_col].isin(filters['risk_categories'])]
    
    # Time filters
    if 'hours' in filters and filters['hours']:
        timestamp_col = filters.get('timestamp_column', 'timestamp')
        
        if timestamp_col in filtered_df.columns:
            df_temp = filtered_df.copy()
            df_temp[timestamp_col] = pd.to_datetime(df_temp[timestamp_col], errors='coerce')
            df_temp['hour'] = df_temp[timestamp_col].dt.hour
            filtered_df = filtered_df[df_temp['hour'].isin(filters['hours'])]
    
    if 'days_of_week' in filters and filters['days_of_week']:
        timestamp_col = filters.get('timestamp_column', 'timestamp')
        
        if timestamp_col in filtered_df.columns:
            df_temp = filtered_df.copy()
            df_temp[timestamp_col] = pd.to_datetime(df_temp[timestamp_col], errors='coerce')
            df_temp['day_name'] = df_temp[timestamp_col].dt.day_name()
            filtered_df = filtered_df[df_temp['day_name'].isin(filters['days_of_week'])]
    
    if 'business_hours_only' in filters and filters['business_hours_only']:
        timestamp_col = filters.get('timestamp_column', 'timestamp')
        
        if timestamp_col in filtered_df.columns:
            df_temp = filtered_df.copy()
            df_temp[timestamp_col] = pd.to_datetime(df_temp[timestamp_col], errors='coerce')
            df_temp['hour'] = df_temp[timestamp_col].dt.hour
            df_temp['weekday'] = df_temp[timestamp_col].dt.weekday
            
            # Business hours: 9 AM - 5 PM, Monday - Friday
            business_mask = (
                (df_temp['hour'] >= 9) & 
                (df_temp['hour'] < 17) & 
                (df_temp['weekday'] < 5)
            )
            filtered_df = filtered_df[business_mask]
    
    return filtered_df


def render_filter_summary(original_count: int, filtered_count: int):
    """Render a summary of applied filters."""
    
    if filtered_count != original_count:
        reduction_pct = ((original_count - filtered_count) / original_count * 100) if original_count > 0 else 0
        
        st.info(
            f"**Filters Applied**: Showing {filtered_count:,} of {original_count:,} records "
            f"({reduction_pct:.1f}% filtered out)"
        )
    else:
        st.info(f"**No Filters Applied**: Showing all {original_count:,} records")