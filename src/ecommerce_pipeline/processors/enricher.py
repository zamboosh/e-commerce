"""Data enrichment processor for adding derived insights."""

from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta
from collections import defaultdict
import pandas as pd
import numpy as np

from .base_processor import DataFrameProcessor, ProcessingError
from ..models import Transaction, Order, Chargeback


class DataEnricher(DataFrameProcessor):
    """Enrich datasets with business intelligence and derived metrics."""
    
    def __init__(self):
        super().__init__("DataEnricher")
        self.enrichment_functions = {
            'customer_metrics': self._add_customer_metrics,
            'temporal_patterns': self._add_temporal_patterns,
            'risk_scoring': self._add_risk_scoring,
            'business_segments': self._add_business_segments,
            'anomaly_detection': self._add_anomaly_detection,
        }
    
    def process(self, data: pd.DataFrame) -> pd.DataFrame:
        """Apply all enrichment functions to the dataset."""
        if not self.validate_input(data):
            raise ProcessingError("Invalid input data for enrichment")
        
        df = data.copy()
        
        self.logger.info(
            "Starting data enrichment",
            input_shape=df.shape,
            enrichment_functions=list(self.enrichment_functions.keys())
        )
        
        # Apply each enrichment function
        for func_name, func in self.enrichment_functions.items():
            try:
                df = func(df)
                self.logger.debug(f"Applied enrichment: {func_name}")
            except Exception as e:
                self.logger.warning(
                    f"Failed to apply enrichment: {func_name}",
                    error=str(e)
                )
        
        self.logger.info(
            "Data enrichment completed",
            output_shape=df.shape,
            new_columns=list(set(df.columns) - set(data.columns))
        )
        
        return df
    
    def _add_customer_metrics(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add customer-level behavioral metrics."""
        if 'customer_id' not in df.columns:
            return df
        
        # Customer lifetime metrics
        customer_stats = df.groupby('customer_id').agg({
            'amount': ['sum', 'mean', 'count', 'std'],
            'timestamp': ['min', 'max'],
            'is_successful': 'mean' if 'is_successful' in df.columns else 'count'
        }).round(2)
        
        customer_stats.columns = [
            'customer_total_spend',
            'customer_avg_transaction',
            'customer_transaction_count',
            'customer_spend_volatility',
            'customer_first_transaction',
            'customer_last_transaction',
            'customer_success_rate'
        ]
        
        # Calculate customer tenure in days
        customer_stats['customer_tenure_days'] = (
            customer_stats['customer_last_transaction'] - 
            customer_stats['customer_first_transaction']
        ).dt.days
        
        # Customer segmentation
        customer_stats['customer_segment'] = pd.cut(
            customer_stats['customer_total_spend'],
            bins=[0, 500, 2000, 10000, float('inf')],
            labels=['bronze', 'silver', 'gold', 'platinum']
        )
        
        # Merge back to main dataset
        df = df.merge(customer_stats, left_on='customer_id', right_index=True, how='left')
        
        return df
    
    def _add_temporal_patterns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add temporal pattern analysis."""
        if 'timestamp' not in df.columns:
            return df
        
        # Ensure timestamp is datetime
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        # Time-based features
        df['hour_of_day'] = df['timestamp'].dt.hour
        df['day_of_week'] = df['timestamp'].dt.dayofweek
        df['month_of_year'] = df['timestamp'].dt.month
        df['quarter'] = df['timestamp'].dt.quarter
        df['is_weekend'] = df['day_of_week'].isin([5, 6])
        
        # Business hours classification
        df['is_business_hours'] = (
            (df['hour_of_day'] >= 9) & 
            (df['hour_of_day'] <= 17) & 
            (~df['is_weekend'])
        )
        
        # Seasonal indicators
        df['season'] = df['month_of_year'].map({
            12: 'winter', 1: 'winter', 2: 'winter',
            3: 'spring', 4: 'spring', 5: 'spring',
            6: 'summer', 7: 'summer', 8: 'summer',
            9: 'autumn', 10: 'autumn', 11: 'autumn'
        })
        
        # Time since last transaction (if customer_id available)
        if 'customer_id' in df.columns:
            df_sorted = df.sort_values(['customer_id', 'timestamp'])
            df_sorted['time_since_last_tx'] = df_sorted.groupby('customer_id')['timestamp'].diff()
            df_sorted['time_since_last_tx_hours'] = df_sorted['time_since_last_tx'].dt.total_seconds() / 3600
            
            # Merge back
            df = df.merge(
                df_sorted[['customer_id', 'timestamp', 'time_since_last_tx_hours']],
                on=['customer_id', 'timestamp'],
                how='left'
            )
        
        return df
    
    def _add_risk_scoring(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add risk scoring based on various factors."""
        risk_score = pd.Series(0.0, index=df.index, name='risk_score')
        
        # Amount-based risk
        if 'amount' in df.columns:
            risk_score += (df['amount'] > df['amount'].quantile(0.95)).astype(float) * 0.3
            risk_score += (df['amount'] > df['amount'].quantile(0.99)).astype(float) * 0.2
        
        # Time-based risk
        if 'is_business_hours' in df.columns:
            risk_score += (~df['is_business_hours']).astype(float) * 0.1
        
        # Velocity-based risk
        if 'customer_transaction_count' in df.columns:
            high_velocity = df['customer_transaction_count'] > df['customer_transaction_count'].quantile(0.9)
            risk_score += high_velocity.astype(float) * 0.2
        
        # Payment method risk
        if 'pm_type' in df.columns:  # Assuming payment method was flattened
            risk_score += (df['pm_type'] == 'wallet').astype(float) * 0.1
        
        # Failure history risk
        if 'customer_success_rate' in df.columns:
            low_success_rate = df['customer_success_rate'] < 0.8
            risk_score += low_success_rate.astype(float) * 0.2
        
        # Normalize risk score to 0-1 range
        df['risk_score'] = np.clip(risk_score, 0, 1)
        
        # Risk categories
        df['risk_category'] = pd.cut(
            df['risk_score'],
            bins=[0, 0.3, 0.6, 1.0],
            labels=['low', 'medium', 'high'],
            include_lowest=True
        )
        
        return df
    
    def _add_business_segments(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add business segmentation based on behavior patterns."""
        # Transaction size segmentation
        if 'amount' in df.columns:
            df['transaction_size_segment'] = pd.cut(
                df['amount'],
                bins=[0, 25, 100, 500, 2000, float('inf')],
                labels=['micro', 'small', 'medium', 'large', 'enterprise']
            )
        
        # Customer value segmentation (RFM-like analysis)
        if all(col in df.columns for col in ['customer_total_spend', 'customer_last_transaction', 'customer_transaction_count']):
            # Recency (days since last transaction)
            max_date = df['timestamp'].max() if 'timestamp' in df.columns else datetime.now()
            df['recency_days'] = (max_date - df['customer_last_transaction']).dt.days
            
            # Create RFM segments
            df['recency_score'] = pd.qcut(df['recency_days'], 3, labels=['high', 'medium', 'low'])
            df['frequency_score'] = pd.qcut(df['customer_transaction_count'], 3, labels=['low', 'medium', 'high'])
            df['monetary_score'] = pd.qcut(df['customer_total_spend'], 3, labels=['low', 'medium', 'high'])
            
            # Combined RFM segment
            df['rfm_segment'] = (
                df['recency_score'].astype(str) + '_' +
                df['frequency_score'].astype(str) + '_' +
                df['monetary_score'].astype(str)
            )
        
        return df
    
    def _add_anomaly_detection(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add anomaly detection indicators."""
        anomaly_flags = pd.DataFrame(index=df.index)
        
        # Amount anomalies (using IQR method)
        if 'amount' in df.columns:
            Q1 = df['amount'].quantile(0.25)
            Q3 = df['amount'].quantile(0.75)
            IQR = Q3 - Q1
            lower_bound = Q1 - 1.5 * IQR
            upper_bound = Q3 + 1.5 * IQR
            
            anomaly_flags['amount_anomaly'] = (
                (df['amount'] < lower_bound) | 
                (df['amount'] > upper_bound)
            )
        
        # Time anomalies (unusual transaction times)
        if 'hour_of_day' in df.columns:
            # Transactions between 2 AM and 5 AM are considered unusual
            anomaly_flags['time_anomaly'] = df['hour_of_day'].between(2, 5)
        
        # Velocity anomalies
        if 'time_since_last_tx_hours' in df.columns:
            # Very quick consecutive transactions (less than 1 minute)
            anomaly_flags['velocity_anomaly'] = (
                df['time_since_last_tx_hours'] < 0.017
            )  # 0.017 hours = 1 minute
        
        # Customer behavior anomalies
        if 'customer_avg_transaction' in df.columns and 'amount' in df.columns:
            # Transaction significantly different from customer's average
            deviation_threshold = 5  # 5x the average
            anomaly_flags['customer_behavior_anomaly'] = (
                df['amount'] > deviation_threshold * df['customer_avg_transaction']
            )
        
        # Composite anomaly score
        anomaly_cols = [col for col in anomaly_flags.columns if col.endswith('_anomaly')]
        df['anomaly_count'] = anomaly_flags[anomaly_cols].sum(axis=1)
        df['has_anomaly'] = df['anomaly_count'] > 0
        
        # Add individual anomaly flags
        for col in anomaly_cols:
            df[col] = anomaly_flags[col]
        
        return df


class GeographicEnricher(DataFrameProcessor):
    """Add geographic and location-based enrichments."""
    
    def __init__(self, ip_geolocation_enabled: bool = False):
        super().__init__("GeographicEnricher")
        self.ip_geolocation_enabled = ip_geolocation_enabled
    
    def process(self, data: pd.DataFrame) -> pd.DataFrame:
        """Add geographic enrichments."""
        df = data.copy()
        
        # Add timezone information
        df = self._add_timezone_info(df)
        
        # Add country-based risk factors
        df = self._add_country_risk_factors(df)
        
        return df
    
    def _add_timezone_info(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add timezone-based analysis."""
        if 'country_code' in df.columns:
            # Map countries to primary timezones
            timezone_map = {
                'US': 'America/New_York',
                'GB': 'Europe/London', 
                'DE': 'Europe/Berlin',
                'FR': 'Europe/Paris',
                'CA': 'America/Toronto',
                'AU': 'Australia/Sydney',
                'JP': 'Asia/Tokyo',
                'CN': 'Asia/Shanghai',
            }
            
            df['primary_timezone'] = df['country_code'].map(timezone_map)
        
        return df
    
    def _add_country_risk_factors(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add country-based risk factors."""
        if 'country_code' in df.columns:
            # Define risk levels for different countries
            high_risk_countries = {'XX', 'YY', 'ZZ'}  # Placeholder codes
            medium_risk_countries = {'AA', 'BB', 'CC'}  # Placeholder codes
            
            df['country_risk_level'] = df['country_code'].apply(
                lambda x: 'high' if x in high_risk_countries
                else 'medium' if x in medium_risk_countries
                else 'low'
            )
            
            # Add fraud rate by country (would be loaded from external data)
            country_fraud_rates = defaultdict(lambda: 0.02)  # Default 2% fraud rate
            df['country_fraud_rate'] = df['country_code'].map(country_fraud_rates)
        
        return df


class IndustryEnricher(DataFrameProcessor):
    """Add industry-specific enrichments."""
    
    def __init__(self):
        super().__init__("IndustryEnricher")
    
    def process(self, data: pd.DataFrame) -> pd.DataFrame:
        """Add industry-specific enrichments."""
        df = data.copy()
        
        # Add merchant category analysis
        df = self._add_merchant_category_analysis(df)
        
        # Add seasonal business patterns
        df = self._add_seasonal_patterns(df)
        
        return df
    
    def _add_merchant_category_analysis(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add merchant category code analysis."""
        if 'merchant_category_code' in df.columns:
            # Map MCC codes to industries
            mcc_to_industry = {
                '5411': 'grocery',
                '5812': 'restaurant',
                '5999': 'retail',
                '4111': 'transportation',
                '7399': 'services',
            }
            
            df['industry'] = df['merchant_category_code'].map(mcc_to_industry)
            df['industry'] = df['industry'].fillna('other')
            
            # Add industry-specific risk factors
            high_risk_industries = {'gambling', 'adult_entertainment', 'cryptocurrency'}
            df['is_high_risk_industry'] = df['industry'].isin(high_risk_industries)
        
        return df
    
    def _add_seasonal_patterns(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add seasonal business pattern analysis."""
        if 'month_of_year' in df.columns and 'industry' in df.columns:
            # Define seasonal patterns for different industries
            seasonal_patterns = {
                'retail': [11, 12, 1],  # Holiday season
                'travel': [6, 7, 8],    # Summer season
                'restaurant': [12, 1],   # Holiday dining
            }
            
            df['is_seasonal_peak'] = df.apply(
                lambda row: row['month_of_year'] in seasonal_patterns.get(row['industry'], []),
                axis=1
            )
        
        return df