"""Data validation processor using Pydantic models."""

from typing import List, Dict, Any, Type, TypeVar, Optional, Tuple
import pandas as pd
from pydantic import ValidationError

from .base_processor import BaseProcessor, ProcessingError
from ..models.base import BaseModel
from ..models import Transaction, Order, Chargeback

T = TypeVar('T', bound=BaseModel)


class ValidationResult:
    """Container for validation results."""
    
    def __init__(self):
        self.valid_records: List[BaseModel] = []
        self.invalid_records: List[Dict[str, Any]] = []
        self.validation_errors: List[Dict[str, Any]] = []
        
    @property
    def total_records(self) -> int:
        """Total number of records processed."""
        return len(self.valid_records) + len(self.invalid_records)
    
    @property
    def success_rate(self) -> float:
        """Percentage of successful validations."""
        if self.total_records == 0:
            return 0.0
        return len(self.valid_records) / self.total_records * 100
    
    def get_summary(self) -> Dict[str, Any]:
        """Get validation summary statistics."""
        return {
            "total_records": self.total_records,
            "valid_records": len(self.valid_records),
            "invalid_records": len(self.invalid_records),
            "success_rate": self.success_rate,
            "error_count": len(self.validation_errors),
        }


class DataValidator(BaseProcessor[ValidationResult]):
    """Validator for e-commerce data models."""
    
    def __init__(self, model_class: Type[T], strict_mode: bool = True):
        super().__init__(f"DataValidator[{model_class.__name__}]")
        self.model_class = model_class
        self.strict_mode = strict_mode
    
    def process(self, data: List[Dict[str, Any]]) -> ValidationResult:
        """Validate a list of records against the model."""
        if not self.validate_input(data):
            raise ProcessingError("Invalid input data for validation")
        
        result = ValidationResult()
        
        self.logger.info(
            "Starting data validation",
            model=self.model_class.__name__,
            record_count=len(data),
            strict_mode=self.strict_mode
        )
        
        for i, record in enumerate(data):
            try:
                validated_model = self.model_class(**record)
                result.valid_records.append(validated_model)
                self.processing_stats["successful"] += 1
                
            except ValidationError as e:
                error_info = {
                    "record_index": i,
                    "record_data": record,
                    "validation_errors": e.errors(),
                    "error_count": len(e.errors())
                }
                
                result.invalid_records.append(record)
                result.validation_errors.append(error_info)
                self.processing_stats["failed"] += 1
                
                self.logger.warning(
                    "Validation failed for record",
                    record_index=i,
                    model=self.model_class.__name__,
                    error_count=len(e.errors()),
                    errors=e.errors()
                )
                
                if self.strict_mode:
                    raise ProcessingError(
                        f"Validation failed in strict mode at record {i}",
                        details=error_info
                    )
            
            except Exception as e:
                error_info = {
                    "record_index": i,
                    "record_data": record,
                    "unexpected_error": str(e)
                }
                
                result.invalid_records.append(record)
                result.validation_errors.append(error_info)
                self.processing_stats["failed"] += 1
                
                self.logger.error(
                    "Unexpected validation error",
                    record_index=i,
                    model=self.model_class.__name__,
                    error=str(e)
                )
                
                if self.strict_mode:
                    raise ProcessingError(
                        f"Unexpected error in strict mode at record {i}: {e}",
                        details=error_info
                    )
            
            self.processing_stats["total_processed"] += 1
        
        summary = result.get_summary()
        self.logger.info(
            "Data validation completed",
            model=self.model_class.__name__,
            **summary
        )
        
        return result
    
    def validate_input(self, data: Any) -> bool:
        """Validate input data format."""
        if not isinstance(data, list):
            return False
        
        if len(data) == 0:
            self.logger.warning("Empty data list provided for validation")
            return True
        
        # Check if all items are dictionaries
        for i, item in enumerate(data[:5]):  # Check first 5 items
            if not isinstance(item, dict):
                self.logger.error(
                    "Invalid data format at index",
                    index=i,
                    expected="dict",
                    actual=type(item).__name__
                )
                return False
        
        return True


class MultiModelValidator(BaseProcessor[Dict[str, ValidationResult]]):
    """Validate multiple data sources with different models."""
    
    MODEL_MAPPING = {
        'transactions': Transaction,
        'orders': Order,
        'chargebacks': Chargeback,
    }
    
    def __init__(self, strict_mode: bool = False):
        super().__init__("MultiModelValidator")
        self.strict_mode = strict_mode
        self.validators = {
            name: DataValidator(model_class, strict_mode)
            for name, model_class in self.MODEL_MAPPING.items()
        }
    
    def process(self, data: Dict[str, List[Dict[str, Any]]]) -> Dict[str, ValidationResult]:
        """Validate multiple data sources."""
        if not isinstance(data, dict):
            raise ProcessingError("Input must be a dictionary of data sources")
        
        results = {}
        
        for data_source, records in data.items():
            if data_source not in self.validators:
                self.logger.warning(
                    "No validator found for data source",
                    data_source=data_source,
                    available_validators=list(self.validators.keys())
                )
                continue
            
            try:
                validator = self.validators[data_source]
                validation_result = validator.process(records)
                results[data_source] = validation_result
                
                self.logger.info(
                    "Data source validated",
                    data_source=data_source,
                    **validation_result.get_summary()
                )
                
            except Exception as e:
                self.logger.error(
                    "Validation failed for data source",
                    data_source=data_source,
                    error=str(e)
                )
                
                if self.strict_mode:
                    raise ProcessingError(
                        f"Validation failed for {data_source}: {e}",
                        details={"data_source": data_source}
                    )
        
        return results


class CrossValidationProcessor(BaseProcessor[Dict[str, Any]]):
    """Perform cross-validation between different data sources."""
    
    def __init__(self):
        super().__init__("CrossValidationProcessor")
    
    def process(self, validation_results: Dict[str, ValidationResult]) -> Dict[str, Any]:
        """Perform cross-validation checks."""
        cross_validation_results = {
            "transaction_order_match": {},
            "chargeback_transaction_match": {},
            "amount_consistency": {},
            "timestamp_consistency": {},
        }
        
        # Extract valid records by type
        transactions = []
        orders = []
        chargebacks = []
        
        if 'transactions' in validation_results:
            transactions = validation_results['transactions'].valid_records
        
        if 'orders' in validation_results:
            orders = validation_results['orders'].valid_records
        
        if 'chargebacks' in validation_results:
            chargebacks = validation_results['chargebacks'].valid_records
        
        # Transaction-Order matching
        if transactions and orders:
            cross_validation_results["transaction_order_match"] = self._validate_transaction_order_match(
                transactions, orders
            )
        
        # Chargeback-Transaction matching
        if chargebacks and transactions:
            cross_validation_results["chargeback_transaction_match"] = self._validate_chargeback_transaction_match(
                chargebacks, transactions
            )
        
        return cross_validation_results
    
    def _validate_transaction_order_match(self, transactions: List[Transaction], orders: List[Order]) -> Dict[str, Any]:
        """Validate that transactions match their corresponding orders."""
        order_map = {order.order_id: order for order in orders}
        
        matches = 0
        mismatches = []
        missing_orders = []
        
        for transaction in transactions:
            if transaction.order_id not in order_map:
                missing_orders.append(transaction.order_id)
                continue
            
            order = order_map[transaction.order_id]
            
            # Check amount consistency
            if abs(float(transaction.amount) - float(order.total_amount)) > 0.01:
                mismatches.append({
                    "transaction_id": transaction.transaction_id,
                    "order_id": transaction.order_id,
                    "transaction_amount": float(transaction.amount),
                    "order_amount": float(order.total_amount),
                    "difference": abs(float(transaction.amount) - float(order.total_amount))
                })
            else:
                matches += 1
        
        return {
            "total_transactions": len(transactions),
            "matched_amounts": matches,
            "mismatched_amounts": len(mismatches),
            "missing_orders": len(missing_orders),
            "amount_mismatch_details": mismatches[:10],  # Limit for logging
            "missing_order_ids": missing_orders[:10],  # Limit for logging
        }
    
    def _validate_chargeback_transaction_match(self, chargebacks: List[Chargeback], transactions: List[Transaction]) -> Dict[str, Any]:
        """Validate that chargebacks match existing transactions."""
        transaction_map = {tx.transaction_id: tx for tx in transactions}
        
        matches = 0
        missing_transactions = []
        amount_mismatches = []
        
        for chargeback in chargebacks:
            if chargeback.transaction_id not in transaction_map:
                missing_transactions.append(chargeback.transaction_id)
                continue
            
            transaction = transaction_map[chargeback.transaction_id]
            
            # Check if chargeback amount doesn't exceed transaction amount
            if float(chargeback.amount) > float(transaction.amount):
                amount_mismatches.append({
                    "chargeback_id": getattr(chargeback, 'chargeback_id', 'N/A'),
                    "transaction_id": chargeback.transaction_id,
                    "chargeback_amount": float(chargeback.amount),
                    "transaction_amount": float(transaction.amount),
                })
            else:
                matches += 1
        
        return {
            "total_chargebacks": len(chargebacks),
            "matched_transactions": matches,
            "missing_transactions": len(missing_transactions),
            "amount_mismatches": len(amount_mismatches),
            "missing_transaction_ids": missing_transactions[:10],  # Limit for logging
            "amount_mismatch_details": amount_mismatches[:10],  # Limit for logging
        }