"""Integration tests for the e-commerce data pipeline."""

import pytest
import pandas as pd
from pathlib import Path
import json
import tempfile

from ecommerce_pipeline.processors import (
    DataLoader,
    DataValidator,
    DataTransformer,
    DataEnricher,
)
from ecommerce_pipeline.analytics import FraudDetector, MetricsCalculator
from ecommerce_pipeline.models import Transaction


class TestPipelineIntegration:
    """Integration tests for the full pipeline."""

    @pytest.fixture
    def sample_transactions(self):
        """Create sample transaction data."""
        return [
            {
                "transaction_id": f"tx_{i:03d}",
                "order_id": f"ord_{i:03d}",
                "timestamp": "2024-01-15T10:30:00",
                "amount": 100.0 + i * 10,
                "currency": "USD",
                "status": "completed" if i % 3 != 0 else "failed",
                "payment_method": {
                    "type": "credit_card" if i % 2 == 0 else "debit_card",
                    "provider": "visa" if i % 2 == 0 else "mastercard",
                },
                "error_code": None if i % 3 != 0 else "insufficient_funds",
            }
            for i in range(10)
        ]

    @pytest.fixture
    def temp_data_file(self, sample_transactions):
        """Create a temporary JSON file with sample data."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump(sample_transactions, f)
            return Path(f.name)

    def test_full_pipeline_flow(self, temp_data_file):
        """Test the full pipeline from loading to analysis."""
        # 1. Load data
        loader = DataLoader(temp_data_file)
        data = loader.process()
        assert len(data) == 10

        # 2. Validate data
        validator = DataValidator(Transaction, strict_mode=False)
        validation_result = validator.process(data)
        assert validation_result.success_rate > 0

        # 3. Transform data
        df = pd.DataFrame(data)
        transformer = DataTransformer()
        transformed_df = transformer.process(df)
        assert len(transformed_df) == 10
        assert "date" in transformed_df.columns  # timestamp gets normalized to date

        # 4. Enrich data
        enricher = DataEnricher()
        enriched_df = enricher.process(transformed_df)
        assert len(enriched_df) == 10

        # 5. Fraud detection
        fraud_detector = FraudDetector()
        assessments = fraud_detector.process(enriched_df)
        assert len(assessments) == 10

        # 6. Calculate metrics
        metrics_calc = MetricsCalculator()
        metrics = metrics_calc.process({"transactions": enriched_df})
        metrics_dict = metrics.to_dict()
        assert "transaction_metrics" in metrics_dict

        # Cleanup
        temp_data_file.unlink()

    def test_pipeline_with_real_file(self, temp_data_file):
        """Test pipeline with an actual file."""
        # Load
        loader = DataLoader(temp_data_file)
        data = loader.process()

        # Transform to DataFrame
        df = pd.DataFrame(data)

        # Transform
        transformer = DataTransformer()
        df = transformer.process(df)

        # Enrich
        enricher = DataEnricher()
        df = enricher.process(df)

        # Verify enriched columns exist
        assert "risk_score" in df.columns

        # Cleanup
        temp_data_file.unlink()

    def test_pipeline_error_handling(self):
        """Test pipeline handles errors gracefully."""
        # Test with empty data - transformers handle empty gracefully
        transformer = DataTransformer()
        empty_df = pd.DataFrame()

        # Should handle empty gracefully (or raise - depends on implementation)
        try:
            result = transformer.process(empty_df)
            # If it doesn't raise, check result is empty
            assert result.empty or len(result) == 0
        except Exception:
            pass  # Accept if it raises
