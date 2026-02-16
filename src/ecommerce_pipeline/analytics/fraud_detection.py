"""Fraud detection and risk assessment engine."""

from typing import Dict, List, Any, Optional, Tuple, Set
from datetime import datetime, timedelta
from decimal import Decimal
import pandas as pd
import numpy as np
from collections import defaultdict, Counter

from ..processors.base_processor import DataFrameProcessor, ProcessingError
from ..utils.exceptions import FraudDetectionError
from ..config.logging_config import LoggingMixin


class RiskAssessment:
    """Container for risk assessment results."""
    
    def __init__(self, transaction_id: str):
        self.transaction_id = transaction_id
        self.overall_risk_score: float = 0.0
        self.risk_category: str = "low"
        self.risk_factors: Dict[str, float] = {}
        self.triggered_rules: List[str] = []
        self.recommendations: List[str] = []
        self.confidence_score: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            'transaction_id': self.transaction_id,
            'overall_risk_score': self.overall_risk_score,
            'risk_category': self.risk_category,
            'risk_factors': self.risk_factors,
            'triggered_rules': self.triggered_rules,
            'recommendations': self.recommendations,
            'confidence_score': self.confidence_score,
        }


class FraudDetector(DataFrameProcessor):
    """Advanced fraud detection engine with multiple detection strategies."""
    
    def __init__(self, risk_thresholds: Optional[Dict[str, float]] = None):
        super().__init__("FraudDetector")
        
        # Default risk thresholds
        self.risk_thresholds = risk_thresholds or {
            'high_amount': 5000.0,
            'velocity_transactions_per_hour': 5,
            'velocity_amount_per_hour': 10000.0,
            'high_risk_score': 0.7,
            'unusual_time_start': 2,  # 2 AM
            'unusual_time_end': 6,    # 6 AM
            'chargeback_history_threshold': 0.1,  # 10% chargeback rate
        }
        
        # Fraud detection rules
        self.detection_rules = {
            'amount_anomaly': self._detect_amount_anomaly,
            'velocity_fraud': self._detect_velocity_fraud,
            'temporal_anomaly': self._detect_temporal_anomaly,
            'customer_behavior_anomaly': self._detect_customer_behavior_anomaly,
            'payment_method_risk': self._detect_payment_method_risk,
            'geographic_risk': self._detect_geographic_risk,
            'chargeback_history': self._detect_chargeback_history,
            'duplicate_transaction': self._detect_duplicate_transactions,
        }
        
        # Risk weights for different factors
        self.risk_weights = {
            'amount_anomaly': 0.2,
            'velocity_fraud': 0.25,
            'temporal_anomaly': 0.1,
            'customer_behavior_anomaly': 0.15,
            'payment_method_risk': 0.1,
            'geographic_risk': 0.1,
            'chargeback_history': 0.2,
            'duplicate_transaction': 0.3,
        }
    
    def process(self, data: pd.DataFrame) -> List[RiskAssessment]:
        """Process transactions and generate risk assessments."""
        if not self.validate_input(data):
            raise FraudDetectionError("Invalid input data for fraud detection")
        
        self.logger.info(f"Starting fraud detection for {len(data)} transactions")
        
        risk_assessments = []
        
        for idx, row in data.iterrows():
            try:
                assessment = self._assess_transaction_risk(row, data)
                risk_assessments.append(assessment)
                
                if assessment.risk_category == "high":
                    self.logger.warning(
                        "High-risk transaction detected",
                        transaction_id=assessment.transaction_id,
                        risk_score=assessment.overall_risk_score,
                        triggered_rules=assessment.triggered_rules
                    )
            
            except Exception as e:
                self.logger.error(
                    "Failed to assess transaction risk",
                    transaction_id=row.get('transaction_id', 'unknown'),
                    error=str(e)
                )
                continue
        
        # Generate summary statistics
        high_risk_count = sum(1 for a in risk_assessments if a.risk_category == "high")
        medium_risk_count = sum(1 for a in risk_assessments if a.risk_category == "medium")
        
        self.logger.info(
            "Fraud detection completed",
            total_assessments=len(risk_assessments),
            high_risk_transactions=high_risk_count,
            medium_risk_transactions=medium_risk_count,
            fraud_rate=f"{(high_risk_count / len(risk_assessments)) * 100:.2f}%" if risk_assessments else "0%"
        )
        
        return risk_assessments
    
    def _assess_transaction_risk(self, transaction: pd.Series, full_dataset: pd.DataFrame) -> RiskAssessment:
        """Assess risk for a single transaction."""
        assessment = RiskAssessment(transaction.get('transaction_id', 'unknown'))
        
        # Apply all detection rules
        for rule_name, rule_func in self.detection_rules.items():
            try:
                risk_score, triggered = rule_func(transaction, full_dataset)
                
                if triggered:
                    assessment.triggered_rules.append(rule_name)
                    assessment.risk_factors[rule_name] = risk_score
                    
                    # Add weighted contribution to overall risk
                    weight = self.risk_weights.get(rule_name, 0.1)
                    assessment.overall_risk_score += risk_score * weight
                    
            except Exception as e:
                self.logger.warning(
                    f"Failed to apply fraud rule: {rule_name}",
                    transaction_id=assessment.transaction_id,
                    error=str(e)
                )
        
        # Normalize overall risk score to 0-1 range
        assessment.overall_risk_score = min(assessment.overall_risk_score, 1.0)
        
        # Determine risk category
        if assessment.overall_risk_score >= self.risk_thresholds.get('high_risk_score', 0.7):
            assessment.risk_category = "high"
        elif assessment.overall_risk_score >= 0.4:
            assessment.risk_category = "medium"
        else:
            assessment.risk_category = "low"
        
        # Generate recommendations
        assessment.recommendations = self._generate_recommendations(assessment)
        
        # Calculate confidence score based on number of triggered rules
        assessment.confidence_score = min(len(assessment.triggered_rules) / 3, 1.0)
        
        return assessment
    
    def _detect_amount_anomaly(self, transaction: pd.Series, dataset: pd.DataFrame) -> Tuple[float, bool]:
        """Detect unusually high transaction amounts."""
        amount = float(transaction.get('amount', 0))
        
        # High amount threshold
        if amount >= self.risk_thresholds['high_amount']:
            risk_score = min(amount / self.risk_thresholds['high_amount'] * 0.5, 1.0)
            return risk_score, True
        
        # Statistical anomaly detection
        if 'amount' in dataset.columns and len(dataset) > 10:
            amounts = pd.to_numeric(dataset['amount'], errors='coerce').dropna()
            mean_amount = amounts.mean()
            std_amount = amounts.std()
            
            if std_amount > 0:
                z_score = abs((amount - mean_amount) / std_amount)
                if z_score > 3:  # 3 standard deviations
                    risk_score = min(z_score / 5, 1.0)
                    return risk_score, True
        
        return 0.0, False
    
    def _detect_velocity_fraud(self, transaction: pd.Series, dataset: pd.DataFrame) -> Tuple[float, bool]:
        """Detect high velocity patterns (multiple transactions in short time)."""
        customer_id = transaction.get('customer_id')
        timestamp = transaction.get('timestamp')
        amount = float(transaction.get('amount', 0))
        
        if not customer_id or not timestamp:
            return 0.0, False
        
        # Convert timestamp if needed
        if isinstance(timestamp, str):
            timestamp = pd.to_datetime(timestamp)
        
        # Find transactions within the last hour
        hour_ago = timestamp - timedelta(hours=1)
        recent_transactions = dataset[
            (dataset['customer_id'] == customer_id) & 
            (pd.to_datetime(dataset['timestamp']) >= hour_ago) &
            (pd.to_datetime(dataset['timestamp']) <= timestamp)
        ]
        
        # Transaction count velocity
        tx_count = len(recent_transactions)
        if tx_count >= self.risk_thresholds['velocity_transactions_per_hour']:
            count_risk = min(tx_count / self.risk_thresholds['velocity_transactions_per_hour'], 1.0)
        else:
            count_risk = 0.0
        
        # Amount velocity
        total_amount = pd.to_numeric(recent_transactions['amount'], errors='coerce').sum()
        if total_amount >= self.risk_thresholds['velocity_amount_per_hour']:
            amount_risk = min(total_amount / self.risk_thresholds['velocity_amount_per_hour'], 1.0)
        else:
            amount_risk = 0.0
        
        # Combined velocity risk
        velocity_risk = max(count_risk, amount_risk) * 0.8  # Scale down slightly
        
        return velocity_risk, velocity_risk > 0.3
    
    def _detect_temporal_anomaly(self, transaction: pd.Series, dataset: pd.DataFrame) -> Tuple[float, bool]:
        """Detect transactions at unusual times."""
        timestamp = transaction.get('timestamp')
        
        if not timestamp:
            return 0.0, False
        
        if isinstance(timestamp, str):
            timestamp = pd.to_datetime(timestamp)
        
        hour = timestamp.hour
        
        # Unusual hours (late night/early morning)
        unusual_start = self.risk_thresholds['unusual_time_start']
        unusual_end = self.risk_thresholds['unusual_time_end']
        
        if unusual_start <= hour <= unusual_end:
            # Calculate risk based on how unusual the hour is
            risk_score = 0.3  # Base risk for unusual hours
            
            # Higher risk for very unusual hours (3-4 AM)
            if 3 <= hour <= 4:
                risk_score = 0.5
                
            return risk_score, True
        
        # Weekend transactions might be slightly more risky
        if timestamp.weekday() >= 5:  # Saturday or Sunday
            return 0.1, True
        
        return 0.0, False
    
    def _detect_customer_behavior_anomaly(self, transaction: pd.Series, dataset: pd.DataFrame) -> Tuple[float, bool]:
        """Detect deviations from customer's normal behavior."""
        customer_id = transaction.get('customer_id')
        amount = float(transaction.get('amount', 0))
        
        if not customer_id:
            return 0.0, False
        
        # Get customer's historical transactions
        customer_txs = dataset[dataset['customer_id'] == customer_id]
        
        if len(customer_txs) < 3:  # Need some history
            return 0.0, False
        
        # Analyze historical amounts
        historical_amounts = pd.to_numeric(customer_txs['amount'], errors='coerce').dropna()
        
        if len(historical_amounts) == 0:
            return 0.0, False
        
        avg_amount = historical_amounts.mean()
        std_amount = historical_amounts.std()
        
        # Check if current transaction is significantly different
        if std_amount > 0:
            z_score = abs((amount - avg_amount) / std_amount)
            
            # Anomaly if more than 2 standard deviations from personal average
            if z_score > 2:
                risk_score = min(z_score / 4, 0.7)  # Cap at 0.7
                return risk_score, True
        
        # Check for sudden increase in transaction frequency
        recent_count = len(customer_txs[
            pd.to_datetime(customer_txs['timestamp']) >= 
            pd.to_datetime(transaction['timestamp']) - timedelta(days=7)
        ])
        
        if recent_count > len(historical_amounts) * 0.5:  # More than 50% of history in last week
            return 0.4, True
        
        return 0.0, False
    
    def _detect_payment_method_risk(self, transaction: pd.Series, dataset: pd.DataFrame) -> Tuple[float, bool]:
        """Assess risk based on payment method."""
        payment_method = transaction.get('pm_type', '').lower()
        provider = transaction.get('pm_provider', '').lower()
        
        # Define risk levels for different payment methods
        payment_method_risks = {
            'wallet': 0.3,      # Digital wallets have higher fraud risk
            'debit_card': 0.1,  # Lower risk
            'credit_card': 0.2, # Medium risk
        }
        
        base_risk = payment_method_risks.get(payment_method, 0.2)
        
        # High-risk providers (would be configured based on historical data)
        high_risk_providers = {'high_risk_provider_1', 'high_risk_provider_2'}
        
        if provider in high_risk_providers:
            base_risk += 0.3
        
        return min(base_risk, 0.6), base_risk > 0.25
    
    def _detect_geographic_risk(self, transaction: pd.Series, dataset: pd.DataFrame) -> Tuple[float, bool]:
        """Detect geographic risk factors."""
        country_code = transaction.get('country_code', '').upper()
        
        # High-risk countries (would be loaded from external data)
        high_risk_countries = {'XX', 'YY', 'ZZ'}  # Placeholder
        medium_risk_countries = {'AA', 'BB', 'CC'}  # Placeholder
        
        if country_code in high_risk_countries:
            return 0.6, True
        elif country_code in medium_risk_countries:
            return 0.3, True
        
        return 0.0, False
    
    def _detect_chargeback_history(self, transaction: pd.Series, dataset: pd.DataFrame) -> Tuple[float, bool]:
        """Detect customers with high chargeback history."""
        customer_id = transaction.get('customer_id')
        
        if not customer_id:
            return 0.0, False
        
        # Check if customer has chargeback history (would typically be from a separate dataset)
        if 'has_chargeback' in transaction:
            if transaction['has_chargeback']:
                return 0.7, True
        
        # Check customer's chargeback rate if available
        if 'customer_chargeback_rate' in transaction:
            chargeback_rate = float(transaction.get('customer_chargeback_rate', 0))
            if chargeback_rate >= self.risk_thresholds['chargeback_history_threshold']:
                risk_score = min(chargeback_rate * 2, 0.8)  # Scale up chargeback rate
                return risk_score, True
        
        return 0.0, False
    
    def _detect_duplicate_transactions(self, transaction: pd.Series, dataset: pd.DataFrame) -> Tuple[float, bool]:
        """Detect potential duplicate or repeated transactions."""
        customer_id = transaction.get('customer_id')
        amount = transaction.get('amount')
        timestamp = transaction.get('timestamp')
        
        if not all([customer_id, amount, timestamp]):
            return 0.0, False
        
        # Convert timestamp
        if isinstance(timestamp, str):
            timestamp = pd.to_datetime(timestamp)
        
        # Look for very similar transactions within a short time window
        time_window = timedelta(minutes=30)
        similar_txs = dataset[
            (dataset['customer_id'] == customer_id) &
            (abs(pd.to_numeric(dataset['amount'], errors='coerce') - float(amount)) < 0.01) &
            (abs(pd.to_datetime(dataset['timestamp']) - timestamp) <= time_window)
        ]
        
        if len(similar_txs) > 1:  # Found duplicates
            # Higher risk for more duplicates
            risk_score = min(len(similar_txs) * 0.4, 0.9)
            return risk_score, True
        
        return 0.0, False
    
    def _generate_recommendations(self, assessment: RiskAssessment) -> List[str]:
        """Generate recommendations based on risk assessment."""
        recommendations = []
        
        if assessment.risk_category == "high":
            recommendations.extend([
                "Block transaction pending manual review",
                "Request additional customer verification",
                "Flag customer account for monitoring"
            ])
        elif assessment.risk_category == "medium":
            recommendations.extend([
                "Apply additional fraud checks",
                "Monitor customer activity closely",
                "Consider requiring step-up authentication"
            ])
        
        # Specific recommendations based on triggered rules
        if "velocity_fraud" in assessment.triggered_rules:
            recommendations.append("Implement velocity limits for customer")
        
        if "amount_anomaly" in assessment.triggered_rules:
            recommendations.append("Verify large transaction with customer")
        
        if "temporal_anomaly" in assessment.triggered_rules:
            recommendations.append("Apply stricter verification for off-hours transactions")
        
        if "duplicate_transaction" in assessment.triggered_rules:
            recommendations.append("Check for duplicate transaction processing")
        
        return list(set(recommendations))  # Remove duplicates
    
    def analyze_fraud_patterns(self, assessments: List[RiskAssessment]) -> Dict[str, Any]:
        """Analyze patterns in fraud detection results."""
        if not assessments:
            return {}
        
        # Basic statistics
        total_assessments = len(assessments)
        high_risk = sum(1 for a in assessments if a.risk_category == "high")
        medium_risk = sum(1 for a in assessments if a.risk_category == "medium")
        low_risk = sum(1 for a in assessments if a.risk_category == "low")
        
        # Most common fraud indicators
        all_rules = []
        for assessment in assessments:
            all_rules.extend(assessment.triggered_rules)
        
        rule_counts = Counter(all_rules)
        
        # Risk score distribution
        risk_scores = [a.overall_risk_score for a in assessments]
        
        analysis = {
            'summary': {
                'total_transactions': total_assessments,
                'high_risk_count': high_risk,
                'medium_risk_count': medium_risk,
                'low_risk_count': low_risk,
                'fraud_rate': (high_risk / total_assessments) * 100 if total_assessments > 0 else 0,
            },
            'risk_distribution': {
                'high': high_risk,
                'medium': medium_risk,
                'low': low_risk,
            },
            'most_common_fraud_indicators': dict(rule_counts.most_common(5)),
            'risk_score_statistics': {
                'mean': np.mean(risk_scores) if risk_scores else 0,
                'median': np.median(risk_scores) if risk_scores else 0,
                'std': np.std(risk_scores) if risk_scores else 0,
                'max': max(risk_scores) if risk_scores else 0,
            }
        }
        
        return analysis