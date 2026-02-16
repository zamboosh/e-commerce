"""Chargeback analysis page with detailed chargeback insights."""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from typing import Dict
from datetime import datetime, timedelta


def render(data: Dict[str, pd.DataFrame]):
    """Render the chargeback analysis page."""
    st.header("⚠️ Chargeback Analysis")
    
    chargebacks_df = data.get('chargebacks', pd.DataFrame())
    transactions_df = data.get('transactions', pd.DataFrame())
    
    if chargebacks_df.empty:
        st.warning("No chargeback data available.")
        render_chargeback_prevention_tips()
        return
    
    # Filters
    with st.sidebar:
        st.subheader("🔍 Chargeback Filters")
        
        # Status filter
        if 'status' in chargebacks_df.columns:
            status_options = st.multiselect(
                "Chargeback Status",
                options=chargebacks_df['status'].unique(),
                default=chargebacks_df['status'].unique()
            )
            if status_options:
                chargebacks_df = chargebacks_df[chargebacks_df['status'].isin(status_options)]
        
        # Reason code filter
        if 'reason_code' in chargebacks_df.columns:
            reason_options = st.multiselect(
                "Reason Codes",
                options=chargebacks_df['reason_code'].unique(),
                default=chargebacks_df['reason_code'].unique()
            )
            if reason_options:
                chargebacks_df = chargebacks_df[chargebacks_df['reason_code'].isin(reason_options)]
        
        # Amount filter
        if 'amount' in chargebacks_df.columns:
            amounts = pd.to_numeric(chargebacks_df['amount'], errors='coerce').dropna()
            if not amounts.empty:
                min_amount = float(amounts.min())
                max_amount = float(amounts.max())
                
                amount_range = st.slider(
                    "Amount Range",
                    min_value=min_amount,
                    max_value=max_amount,
                    value=(min_amount, max_amount),
                    format="$%.2f"
                )
                
                chargebacks_df = chargebacks_df[
                    (pd.to_numeric(chargebacks_df['amount'], errors='coerce') >= amount_range[0]) &
                    (pd.to_numeric(chargebacks_df['amount'], errors='coerce') <= amount_range[1])
                ]
    
    # Summary metrics
    render_chargeback_summary(chargebacks_df, transactions_df)
    
    # Analysis tabs
    tab1, tab2, tab3, tab4 = st.tabs(["📊 Overview", "📈 Trends", "🔍 Deep Dive", "🛡️ Prevention"])
    
    with tab1:
        render_chargeback_overview(chargebacks_df)
    
    with tab2:
        render_chargeback_trends(chargebacks_df)
    
    with tab3:
        render_chargeback_deep_dive(chargebacks_df, transactions_df)
    
    with tab4:
        render_chargeback_prevention(chargebacks_df, transactions_df)


def render_chargeback_summary(chargebacks_df: pd.DataFrame, transactions_df: pd.DataFrame):
    """Render chargeback summary metrics."""
    
    col1, col2, col3, col4 = st.columns(4)
    
    total_chargebacks = len(chargebacks_df)
    total_transactions = len(transactions_df) if not transactions_df.empty else 1
    chargeback_rate = (total_chargebacks / total_transactions) * 100
    
    total_chargeback_amount = chargebacks_df['amount'].sum() if 'amount' in chargebacks_df.columns else 0
    avg_chargeback_amount = chargebacks_df['amount'].mean() if 'amount' in chargebacks_df.columns and total_chargebacks > 0 else 0
    
    resolved_chargebacks = len(chargebacks_df[chargebacks_df['status'] == 'resolved']) if 'status' in chargebacks_df.columns else 0
    resolution_rate = (resolved_chargebacks / total_chargebacks * 100) if total_chargebacks > 0 else 0
    
    with col1:
        st.metric("Total Chargebacks", f"{total_chargebacks:,}")
        st.metric("Chargeback Rate", f"{chargeback_rate:.2f}%")
    
    with col2:
        st.metric("Total Amount", f"${total_chargeback_amount:,.2f}")
        st.metric("Average Amount", f"${avg_chargeback_amount:.2f}")
    
    with col3:
        st.metric("Resolved Cases", f"{resolved_chargebacks:,}")
        st.metric("Resolution Rate", f"{resolution_rate:.1f}%")
    
    with col4:
        # Calculate additional metrics
        pending_chargebacks = len(chargebacks_df[chargebacks_df['status'] == 'pending']) if 'status' in chargebacks_df.columns else 0
        
        if 'dispute_date' in chargebacks_df.columns:
            recent_chargebacks = len(chargebacks_df[
                pd.to_datetime(chargebacks_df['dispute_date']) >= 
                (datetime.now() - timedelta(days=30))
            ])
            st.metric("Recent (30d)", f"{recent_chargebacks:,}")
        
        st.metric("Pending Cases", f"{pending_chargebacks:,}")


def render_chargeback_overview(chargebacks_df: pd.DataFrame):
    """Render chargeback overview charts."""
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Reason code distribution
        if 'reason_code' in chargebacks_df.columns:
            reason_counts = chargebacks_df['reason_code'].value_counts()
            
            fig = px.pie(
                values=reason_counts.values,
                names=reason_counts.index,
                title="Chargeback Reasons Distribution"
            )
            st.plotly_chart(fig, use_container_width=True)
        
        # Amount distribution
        if 'amount' in chargebacks_df.columns:
            amounts = pd.to_numeric(chargebacks_df['amount'], errors='coerce').dropna()
            
            fig = px.histogram(
                x=amounts,
                nbins=20,
                title="Chargeback Amount Distribution",
                labels={'x': 'Amount ($)', 'y': 'Count'}
            )
            fig.add_vline(x=amounts.mean(), line_dash="dash", line_color="red",
                         annotation_text=f"Mean: ${amounts.mean():.2f}")
            st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        # Status distribution
        if 'status' in chargebacks_df.columns:
            status_counts = chargebacks_df['status'].value_counts()
            
            color_map = {
                'resolved': 'green',
                'pending': 'orange',
                'disputed': 'blue',
                'accepted': 'red',
                'expired': 'gray'
            }
            
            fig = px.bar(
                x=status_counts.index,
                y=status_counts.values,
                title="Chargeback Status Distribution",
                labels={'x': 'Status', 'y': 'Count'},
                color=status_counts.index,
                color_discrete_map=color_map
            )
            st.plotly_chart(fig, use_container_width=True)
        
        # Top reasons by amount
        if all(col in chargebacks_df.columns for col in ['reason_code', 'amount']):
            reason_amounts = chargebacks_df.groupby('reason_code')['amount'].sum().sort_values(ascending=True).tail(5)
            
            fig = px.bar(
                x=reason_amounts.values,
                y=reason_amounts.index,
                orientation='h',
                title="Top Reason Codes by Total Amount",
                labels={'x': 'Total Amount ($)', 'y': 'Reason Code'}
            )
            st.plotly_chart(fig, use_container_width=True)


def render_chargeback_trends(chargebacks_df: pd.DataFrame):
    """Render chargeback trend analysis."""
    
    if 'dispute_date' not in chargebacks_df.columns:
        st.warning("Dispute date not available for trend analysis.")
        return
    
    df = chargebacks_df.copy()
    df['dispute_date'] = pd.to_datetime(df['dispute_date'])
    df['dispute_month'] = df['dispute_date'].dt.to_period('M')
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Monthly chargeback count trend
        monthly_counts = df.groupby('dispute_month').size()
        
        fig = px.line(
            x=monthly_counts.index.astype(str),
            y=monthly_counts.values,
            title="Monthly Chargeback Count Trend",
            labels={'x': 'Month', 'y': 'Count'}
        )
        st.plotly_chart(fig, use_container_width=True)
        
        # Reason code trends
        if 'reason_code' in df.columns:
            reason_trends = df.groupby(['dispute_month', 'reason_code']).size().unstack(fill_value=0)
            
            fig = px.line(
                reason_trends,
                title="Chargeback Reason Trends",
                labels={'index': 'Month', 'value': 'Count', 'variable': 'Reason Code'}
            )
            st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        # Monthly chargeback amount trend
        if 'amount' in df.columns:
            monthly_amounts = df.groupby('dispute_month')['amount'].sum()
            
            fig = px.line(
                x=monthly_amounts.index.astype(str),
                y=monthly_amounts.values,
                title="Monthly Chargeback Amount Trend",
                labels={'x': 'Month', 'y': 'Amount ($)'}
            )
            st.plotly_chart(fig, use_container_width=True)
        
        # Resolution time analysis
        if all(col in df.columns for col in ['dispute_date', 'resolution_date']):
            resolved_df = df.dropna(subset=['resolution_date'])
            if not resolved_df.empty:
                resolved_df['resolution_date'] = pd.to_datetime(resolved_df['resolution_date'])
                resolved_df['resolution_days'] = (
                    resolved_df['resolution_date'] - resolved_df['dispute_date']
                ).dt.days
                
                fig = px.histogram(
                    x=resolved_df['resolution_days'],
                    nbins=20,
                    title="Chargeback Resolution Time Distribution",
                    labels={'x': 'Days to Resolution', 'y': 'Count'}
                )
                fig.add_vline(x=resolved_df['resolution_days'].mean(), line_dash="dash", line_color="red",
                             annotation_text=f"Mean: {resolved_df['resolution_days'].mean():.1f} days")
                st.plotly_chart(fig, use_container_width=True)


def render_chargeback_deep_dive(chargebacks_df: pd.DataFrame, transactions_df: pd.DataFrame):
    """Render detailed chargeback analysis."""
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("🔍 Detailed Statistics")
        
        # Create detailed statistics table
        stats_data = []
        
        if 'amount' in chargebacks_df.columns:
            amounts = pd.to_numeric(chargebacks_df['amount'], errors='coerce').dropna()
            stats_data.extend([
                ['Total Chargebacks', f"{len(chargebacks_df):,}"],
                ['Total Amount', f"${amounts.sum():,.2f}"],
                ['Average Amount', f"${amounts.mean():.2f}"],
                ['Median Amount', f"${amounts.median():.2f}"],
                ['Largest Chargeback', f"${amounts.max():.2f}"],
            ])
        
        if 'dispute_date' in chargebacks_df.columns:
            df = chargebacks_df.copy()
            df['dispute_date'] = pd.to_datetime(df['dispute_date'])
            
            date_range = (df['dispute_date'].max() - df['dispute_date'].min()).days
            stats_data.extend([
                ['Date Range', f"{date_range} days"],
                ['Earliest Dispute', df['dispute_date'].min().strftime('%Y-%m-%d')],
                ['Latest Dispute', df['dispute_date'].max().strftime('%Y-%m-%d')],
            ])
        
        if 'resolution_date' in chargebacks_df.columns:
            resolved_df = chargebacks_df.dropna(subset=['resolution_date'])
            if not resolved_df.empty:
                resolved_df['resolution_date'] = pd.to_datetime(resolved_df['resolution_date'])
                resolved_df['resolution_days'] = (
                    resolved_df['resolution_date'] - pd.to_datetime(resolved_df['dispute_date'])
                ).dt.days
                
                stats_data.extend([
                    ['Avg Resolution Time', f"{resolved_df['resolution_days'].mean():.1f} days"],
                    ['Fastest Resolution', f"{resolved_df['resolution_days'].min()} days"],
                    ['Slowest Resolution', f"{resolved_df['resolution_days'].max()} days"],
                ])
        
        if stats_data:
            stats_df = pd.DataFrame(stats_data, columns=['Metric', 'Value'])
            st.dataframe(stats_df, use_container_width=True, hide_index=True)
    
    with col2:
        st.subheader("📋 Recent Chargebacks")
        
        # Show recent chargebacks
        if 'dispute_date' in chargebacks_df.columns:
            recent_df = chargebacks_df.copy()
            recent_df['dispute_date'] = pd.to_datetime(recent_df['dispute_date'])
            recent_df = recent_df.sort_values('dispute_date', ascending=False).head(10)
            
            # Select columns to display
            display_cols = ['transaction_id', 'dispute_date', 'amount', 'reason_code', 'status']
            display_cols = [col for col in display_cols if col in recent_df.columns]
            
            if display_cols:
                st.dataframe(recent_df[display_cols], use_container_width=True, hide_index=True)
    
    # Correlation with transaction data
    if not transactions_df.empty and 'transaction_id' in chargebacks_df.columns:
        st.subheader("🔗 Transaction Correlation Analysis")
        
        # Merge with transaction data
        merged_df = chargebacks_df.merge(
            transactions_df[['transaction_id', 'amount', 'pm_type', 'timestamp']], 
            on='transaction_id', 
            how='left',
            suffixes=('_chargeback', '_transaction')
        )
        
        if not merged_df.empty:
            col3, col4 = st.columns(2)
            
            with col3:
                # Chargeback rate by payment method
                if 'pm_type' in merged_df.columns:
                    tx_by_pm = transactions_df['pm_type'].value_counts()
                    cb_by_pm = merged_df['pm_type'].value_counts()
                    
                    pm_analysis = pd.DataFrame({
                        'Transactions': tx_by_pm,
                        'Chargebacks': cb_by_pm
                    }).fillna(0)
                    
                    pm_analysis['Chargeback_Rate'] = (pm_analysis['Chargebacks'] / pm_analysis['Transactions'] * 100).round(2)
                    
                    fig = px.bar(
                        pm_analysis.reset_index(),
                        x='index',
                        y='Chargeback_Rate',
                        title="Chargeback Rate by Payment Method",
                        labels={'index': 'Payment Method', 'Chargeback_Rate': 'Chargeback Rate (%)'}
                    )
                    st.plotly_chart(fig, use_container_width=True)
            
            with col4:
                # Time to chargeback analysis
                if all(col in merged_df.columns for col in ['dispute_date', 'timestamp']):
                    merged_df['dispute_date'] = pd.to_datetime(merged_df['dispute_date'])
                    merged_df['timestamp'] = pd.to_datetime(merged_df['timestamp'])
                    merged_df['time_to_chargeback'] = (
                        merged_df['dispute_date'] - merged_df['timestamp']
                    ).dt.days
                    
                    valid_times = merged_df['time_to_chargeback'].dropna()
                    if not valid_times.empty:
                        fig = px.histogram(
                            x=valid_times,
                            nbins=20,
                            title="Time from Transaction to Chargeback",
                            labels={'x': 'Days', 'y': 'Count'}
                        )
                        fig.add_vline(x=valid_times.mean(), line_dash="dash", line_color="red",
                                     annotation_text=f"Mean: {valid_times.mean():.1f} days")
                        st.plotly_chart(fig, use_container_width=True)


def render_chargeback_prevention(chargebacks_df: pd.DataFrame, transactions_df: pd.DataFrame):
    """Render chargeback prevention insights and recommendations."""
    
    st.subheader("🛡️ Prevention Insights")
    
    # Analyze high-risk patterns
    insights = []
    
    if 'reason_code' in chargebacks_df.columns:
        top_reason = chargebacks_df['reason_code'].mode().iloc[0]
        top_reason_count = chargebacks_df['reason_code'].value_counts().iloc[0]
        total_chargebacks = len(chargebacks_df)
        
        insights.append(
            f"**Top Chargeback Reason**: {top_reason} ({top_reason_count}/{total_chargebacks} = {top_reason_count/total_chargebacks*100:.1f}%)"
        )
        
        # Reason-specific recommendations
        if top_reason in ['fraud', 'authorization']:
            insights.append("🔐 **Recommendation**: Implement stronger fraud detection and customer verification")
        elif top_reason == 'processing_error':
            insights.append("⚙️ **Recommendation**: Review payment processing workflow for errors")
        elif top_reason == 'consumer_dispute':
            insights.append("🤝 **Recommendation**: Improve customer service and dispute resolution process")
    
    if 'amount' in chargebacks_df.columns:
        amounts = pd.to_numeric(chargebacks_df['amount'], errors='coerce').dropna()
        high_value_threshold = amounts.quantile(0.8)
        high_value_count = (amounts >= high_value_threshold).sum()
        
        insights.append(
            f"**High-Value Chargebacks**: {high_value_count} chargebacks ≥ ${high_value_threshold:.2f} ({high_value_count/len(amounts)*100:.1f}%)"
        )
        insights.append("💰 **Recommendation**: Implement additional verification for high-value transactions")
    
    # Display insights
    for insight in insights:
        st.markdown(insight)
    
    # Prevention recommendations
    render_chargeback_prevention_tips()
    
    # Risk indicators
    if not transactions_df.empty:
        st.subheader("⚠️ Risk Indicators")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("""
            **Transaction-Level Red Flags:**
            - Unusually high transaction amounts
            - Multiple failed attempts before success
            - Transactions outside normal business hours
            - New customer with large first purchase
            - Mismatched billing and shipping addresses
            """)
        
        with col2:
            st.markdown("""
            **Customer-Level Red Flags:**
            - Rapid succession of transactions
            - Multiple payment methods used
            - High velocity of purchases
            - Previous chargeback history
            - Unusual purchasing patterns
            """)


def render_chargeback_prevention_tips():
    """Render general chargeback prevention tips."""
    
    st.subheader("💡 Chargeback Prevention Best Practices")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("""
        **Fraud Prevention:**
        - Implement robust fraud detection systems
        - Use CVV verification and AVS checks
        - Monitor for suspicious transaction patterns
        - Implement 3D Secure authentication
        - Set transaction velocity limits
        
        **Customer Communication:**
        - Clear billing descriptors
        - Proactive customer notifications
        - Easy-to-find contact information
        - Transparent refund policies
        """)
    
    with col2:
        st.markdown("""
        **Operational Excellence:**
        - Process refunds quickly when appropriate
        - Maintain detailed transaction records
        - Respond to disputes promptly
        - Train customer service staff
        - Monitor chargeback ratios regularly
        
        **Technical Measures:**
        - Implement machine learning fraud models
        - Use real-time transaction monitoring
        - Maintain PCI DSS compliance
        - Regular security audits
        """)
    
    # Chargeback thresholds warning
    st.warning("""
    ⚠️ **Important**: Monitor your chargeback ratio closely. Most payment processors have thresholds:
    - **Warning Level**: 0.65% - 0.9% chargeback ratio
    - **Excessive Level**: 1.0%+ chargeback ratio
    - **High Risk**: May result in account termination or increased fees
    """)
    
    st.info("""
    💡 **Pro Tip**: Focus on preventing chargebacks rather than just fighting them. 
    Prevention is more cost-effective and better for your merchant reputation.
    """)