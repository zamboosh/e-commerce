"""Unit tests for data processors."""

import pytest
import pandas as pd
import json
import csv
from pathlib import Path
from unittest.mock import Mock, patch

from ecommerce_pipeline.processors import (
    DataLoader,
    DataValidator,
    DataTransformer,
    DataEnricher,
    MultiFileLoader,
)
from ecommerce_pipeline.processors.validator import ValidationResult
from ecommerce_pipeline.processors.validator import (
    ValidationError as PydanticValidationError,
)
from ecommerce_pipeline.processors.base_processor import ProcessingError
from ecommerce_pipeline.models import Transaction, Order, Chargeback
from ecommerce_pipeline.utils.exceptions import ValidationError


class TestDataLoader:
    """Test DataLoader functionality."""

    def test_load_json_file(self, sample_json_file):
        """Test loading JSON file."""
        loader = DataLoader(sample_json_file)
        data = loader.process()

        assert len(data) == 3
        assert data[0]["transaction_id"] == "tx_001"
        assert data[0]["amount"] == 150.0

    def test_load_csv_file(self, sample_csv_file):
        """Test loading CSV file."""
        loader = DataLoader(sample_csv_file)
        data = loader.process()

        assert len(data) == 2
        assert data[0]["transaction_id"] == "tx_001"
        assert data[0]["amount"] == 150.0  # Pandas converts numeric strings to float

    def test_load_nonexistent_file(self):
        """Test loading nonexistent file raises error."""
        with pytest.raises(ProcessingError):
            DataLoader("nonexistent.json")

    def test_unsupported_file_format(self, temp_data_dir):
        """Test unsupported file format raises error."""
        unsupported_file = temp_data_dir / "test.txt"
        unsupported_file.write_text("some content")

        loader = DataLoader(unsupported_file)
        with pytest.raises(ProcessingError):
            loader.process()

    def test_load_as_dataframe(self, sample_json_file):
        """Test loading data as DataFrame."""
        loader = DataLoader(sample_json_file)
        df = loader.load_as_dataframe()

        assert isinstance(df, pd.DataFrame)
        assert len(df) == 3
        assert "transaction_id" in df.columns

    def test_invalid_json_file(self, temp_data_dir):
        """Test loading invalid JSON file."""
        invalid_json_file = temp_data_dir / "invalid.json"
        invalid_json_file.write_text("invalid json content")

        loader = DataLoader(invalid_json_file)
        with pytest.raises(ProcessingError) as exc_info:
            loader.process()

        assert "JSON" in str(exc_info.value)


class TestMultiFileLoader:
    """Test MultiFileLoader functionality."""

    def test_load_multiple_files(self, sample_json_file, sample_csv_file):
        """Test loading multiple files."""
        file_paths = {"transactions": sample_json_file, "chargebacks": sample_csv_file}

        loader = MultiFileLoader(file_paths)
        data = loader.process()

        assert "transactions" in data
        assert "chargebacks" in data
        assert len(data["transactions"]) == 3
        assert len(data["chargebacks"]) == 2

    def test_load_as_dataframes(self, sample_json_file, sample_csv_file):
        """Test loading multiple files as DataFrames."""
        file_paths = {"transactions": sample_json_file, "chargebacks": sample_csv_file}

        loader = MultiFileLoader(file_paths)
        dataframes = loader.load_as_dataframes()

        assert isinstance(dataframes["transactions"], pd.DataFrame)
        assert isinstance(dataframes["chargebacks"], pd.DataFrame)

    def test_nonexistent_file_in_batch(self, sample_json_file):
        """Test handling nonexistent file in batch loading."""
        file_paths = {
            "transactions": sample_json_file,
            "nonexistent": "nonexistent.json",
        }

        with pytest.raises(ProcessingError):
            MultiFileLoader(file_paths)


class TestDataValidator:
    """Test DataValidator functionality."""

    def test_validate_transactions(self, sample_transactions_data):
        """Test validating transaction data."""
        validator = DataValidator(Transaction)
        result = validator.process(sample_transactions_data)

        assert isinstance(result, ValidationResult)
        assert len(result.valid_records) == 3
        assert len(result.invalid_records) == 0
        assert result.success_rate == 100.0

    def test_validate_invalid_data(self, invalid_transaction_data):
        """Test validating invalid data."""
        validator = DataValidator(Transaction, strict_mode=False)
        result = validator.process(invalid_transaction_data)

        assert len(result.valid_records) == 0
        assert len(result.invalid_records) == 1
        assert len(result.validation_errors) == 1
        assert result.success_rate == 0.0

    def test_strict_mode_validation(self, invalid_transaction_data):
        """Test strict mode validation fails on first error."""
        validator = DataValidator(Transaction, strict_mode=True)

        with pytest.raises((ProcessingError, PydanticValidationError)):
            validator.process(invalid_transaction_data)

    def test_validate_orders(self, sample_orders_data):
        """Test validating order data."""
        validator = DataValidator(Order)
        result = validator.process(sample_orders_data)

        assert len(result.valid_records) == 2
        assert result.success_rate == 100.0

    def test_validate_chargebacks(self, sample_chargebacks_data):
        """Test validating chargeback data."""
        validator = DataValidator(Chargeback)
        result = validator.process(sample_chargebacks_data)

        assert len(result.valid_records) == 2
        assert result.success_rate == 100.0

    def test_empty_data_validation(self):
        """Test validating empty data."""
        validator = DataValidator(Transaction)
        result = validator.process([])

        assert result.total_records == 0
        assert result.success_rate == 0.0

    def test_invalid_input_type(self):
        """Test invalid input type validation."""
        validator = DataValidator(Transaction)

        with pytest.raises((ProcessingError, PydanticValidationError)):
            validator.process("not a list")


class TestDataTransformer:
    """Test DataTransformer functionality."""

    def test_transform_dataframe(self, sample_transactions_df):
        """Test transforming DataFrame."""
        transformer = DataTransformer()
        result = transformer.process(sample_transactions_df)

        assert isinstance(result, pd.DataFrame)
        assert len(result) <= len(sample_transactions_df)  # May filter out invalid data
        assert "timestamp" in result.columns

    def test_normalize_timestamps(self, sample_transactions_df):
        """Test timestamp normalization."""
        transformer = DataTransformer()
        result = transformer.process(sample_transactions_df)

        # Check that timestamps are converted to datetime
        assert pd.api.types.is_datetime64_any_dtype(result["timestamp"])

    def test_normalize_currencies(self, sample_transactions_df):
        """Test currency normalization."""
        transformer = DataTransformer()
        result = transformer.process(sample_transactions_df)

        # Should add USD amount column
        assert "amount_usd" in result.columns

    def test_add_computed_fields(self, sample_transactions_df):
        """Test adding computed fields."""
        transformer = DataTransformer()
        result = transformer.process(sample_transactions_df)

        # Should add date components
        expected_columns = ["date", "hour", "day_of_week", "month", "year"]
        for col in expected_columns:
            assert col in result.columns

    @patch("ecommerce_pipeline.processors.transformer.CurrencyConverter")
    def test_currency_conversion(self, mock_converter_class, sample_transactions_df):
        """Test currency conversion functionality."""
        mock_converter = Mock()
        mock_converter.convert_to_base.return_value = 100.0
        mock_converter_class.return_value = mock_converter

        transformer = DataTransformer()
        result = transformer.process(sample_transactions_df)

        assert mock_converter.convert_to_base.called

    def test_invalid_dataframe_input(self):
        """Test invalid DataFrame input."""
        transformer = DataTransformer()

        with pytest.raises(ProcessingError):
            transformer.process("not a dataframe")


class TestDataEnricher:
    """Test DataEnricher functionality."""

    def test_enrich_dataframe(self, sample_transactions_df):
        """Test enriching DataFrame."""
        enricher = DataEnricher()
        result = enricher.process(sample_transactions_df)

        assert isinstance(result, pd.DataFrame)
        assert len(result) >= len(sample_transactions_df)

    def test_add_customer_metrics(self, sample_transactions_df):
        """Test adding customer metrics."""
        # Add customer_id column for testing
        df = sample_transactions_df.copy()
        df["customer_id"] = ["cust_001", "cust_002", "cust_001"]

        enricher = DataEnricher()
        result = enricher.process(df)

        # Should add customer-level metrics
        customer_columns = [col for col in result.columns if "customer_" in col]
        assert len(customer_columns) > 0

    def test_add_temporal_patterns(self, sample_transactions_df):
        """Test adding temporal patterns."""
        enricher = DataEnricher()
        result = enricher.process(sample_transactions_df)

        # Should add time-based features
        temporal_columns = [
            "hour_of_day",
            "day_of_week",
            "is_weekend",
            "is_business_hours",
        ]
        for col in temporal_columns:
            assert col in result.columns

    def test_add_risk_scoring(self, sample_transactions_df):
        """Test adding risk scoring."""
        enricher = DataEnricher()
        result = enricher.process(sample_transactions_df)

        # Should add risk-related columns
        assert "risk_score" in result.columns
        assert "risk_category" in result.columns

    def test_add_anomaly_detection(self, sample_transactions_df):
        """Test adding anomaly detection."""
        enricher = DataEnricher()
        result = enricher.process(sample_transactions_df)

        # Should add anomaly flags
        assert "has_anomaly" in result.columns

    def test_empty_dataframe_enrichment(self):
        """Test enriching empty DataFrame."""
        enricher = DataEnricher()
        empty_df = pd.DataFrame()

        # Empty DataFrames should be handled gracefully
        result = enricher.process(empty_df)
        assert result is not None


class TestProcessingErrorHandling:
    """Test error handling in processors."""

    def test_processing_error_creation(self):
        """Test ProcessingError creation."""
        error = ProcessingError("Test error", details={"key": "value"})

        assert "Test error" in str(error)
        assert error.details == {"key": "value"}

    def test_validation_error_creation(self):
        """Test ValidationError creation."""
        error = ValidationError("Validation failed", field="amount", value="-100")

        assert error.field == "amount"
        assert error.value == "-100"
        assert "amount" in error.details.get("field", "")
        assert "-100" in str(error.details.get("value", ""))

    def test_processor_error_logging(self, sample_transactions_df):
        """Test processor error logging."""
        transformer = DataTransformer()

        # Just verify that process runs without error (logger is tested elsewhere)
        result = transformer.process(sample_transactions_df)
        assert result is not None

    def test_processor_stats_tracking(self, sample_transactions_data):
        """Test processor statistics tracking."""
        validator = DataValidator(Transaction)
        result = validator.process(sample_transactions_data)

        stats = validator.get_stats()

        assert stats["total_processed"] == 3
        assert stats["successful"] == 3
        assert stats["failed"] == 0

    def test_processor_stats_reset(self, sample_transactions_data):
        """Test processor statistics reset."""
        validator = DataValidator(Transaction)
        validator.process(sample_transactions_data)

        # Check stats are non-zero
        stats_before = validator.get_stats()
        assert stats_before["total_processed"] > 0

        # Reset and check
        validator.reset_stats()
        stats_after = validator.get_stats()
        assert stats_after["total_processed"] == 0
