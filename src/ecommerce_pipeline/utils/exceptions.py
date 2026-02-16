"""Custom exceptions for the e-commerce data pipeline."""

from typing import Dict, Any, Optional


class PipelineError(Exception):
    """Base exception for pipeline errors."""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}
    
    def __str__(self) -> str:
        if self.details:
            return f"{self.message} | Details: {self.details}"
        return self.message


class ValidationError(PipelineError):
    """Exception raised for data validation errors."""
    
    def __init__(self, message: str, field: Optional[str] = None, 
                 value: Any = None, details: Optional[Dict[str, Any]] = None):
        details = details or {}
        if field:
            details['field'] = field
        if value is not None:
            details['value'] = str(value)[:200]  # Truncate long values
            
        super().__init__(message, details)
        self.field = field
        self.value = value


class ProcessingError(PipelineError):
    """Exception raised for data processing errors."""
    
    def __init__(self, message: str, processor: Optional[str] = None,
                 stage: Optional[str] = None, details: Optional[Dict[str, Any]] = None):
        details = details or {}
        if processor:
            details['processor'] = processor
        if stage:
            details['stage'] = stage
            
        super().__init__(message, details)
        self.processor = processor
        self.stage = stage


class DataLoadError(PipelineError):
    """Exception raised for data loading errors."""
    
    def __init__(self, message: str, file_path: Optional[str] = None,
                 file_type: Optional[str] = None, details: Optional[Dict[str, Any]] = None):
        details = details or {}
        if file_path:
            details['file_path'] = file_path
        if file_type:
            details['file_type'] = file_type
            
        super().__init__(message, details)
        self.file_path = file_path
        self.file_type = file_type


class TransformationError(ProcessingError):
    """Exception raised for data transformation errors."""
    
    def __init__(self, message: str, transformation: Optional[str] = None,
                 input_data_type: Optional[str] = None, details: Optional[Dict[str, Any]] = None):
        details = details or {}
        if transformation:
            details['transformation'] = transformation
        if input_data_type:
            details['input_data_type'] = input_data_type
            
        super().__init__(message, processor="DataTransformer", details=details)
        self.transformation = transformation
        self.input_data_type = input_data_type


class AnalyticsError(PipelineError):
    """Exception raised for analytics computation errors."""
    
    def __init__(self, message: str, metric: Optional[str] = None,
                 calculation_type: Optional[str] = None, details: Optional[Dict[str, Any]] = None):
        details = details or {}
        if metric:
            details['metric'] = metric
        if calculation_type:
            details['calculation_type'] = calculation_type
            
        super().__init__(message, details)
        self.metric = metric
        self.calculation_type = calculation_type


class ConfigurationError(PipelineError):
    """Exception raised for configuration errors."""
    
    def __init__(self, message: str, setting: Optional[str] = None,
                 expected_type: Optional[str] = None, details: Optional[Dict[str, Any]] = None):
        details = details or {}
        if setting:
            details['setting'] = setting
        if expected_type:
            details['expected_type'] = expected_type
            
        super().__init__(message, details)
        self.setting = setting
        self.expected_type = expected_type


class DatabaseError(PipelineError):
    """Exception raised for database operations."""
    
    def __init__(self, message: str, operation: Optional[str] = None,
                 table: Optional[str] = None, details: Optional[Dict[str, Any]] = None):
        details = details or {}
        if operation:
            details['operation'] = operation
        if table:
            details['table'] = table
            
        super().__init__(message, details)
        self.operation = operation
        self.table = table


class ExternalServiceError(PipelineError):
    """Exception raised for external service errors."""
    
    def __init__(self, message: str, service: Optional[str] = None,
                 status_code: Optional[int] = None, details: Optional[Dict[str, Any]] = None):
        details = details or {}
        if service:
            details['service'] = service
        if status_code:
            details['status_code'] = status_code
            
        super().__init__(message, details)
        self.service = service
        self.status_code = status_code


class FraudDetectionError(AnalyticsError):
    """Exception raised for fraud detection errors."""
    
    def __init__(self, message: str, detection_rule: Optional[str] = None,
                 risk_score: Optional[float] = None, details: Optional[Dict[str, Any]] = None):
        details = details or {}
        if detection_rule:
            details['detection_rule'] = detection_rule
        if risk_score is not None:
            details['risk_score'] = risk_score
            
        super().__init__(message, metric="fraud_detection", details=details)
        self.detection_rule = detection_rule
        self.risk_score = risk_score


class BusinessRuleError(ValidationError):
    """Exception raised for business rule violations."""
    
    def __init__(self, message: str, rule: Optional[str] = None,
                 threshold: Optional[float] = None, actual_value: Optional[float] = None,
                 details: Optional[Dict[str, Any]] = None):
        details = details or {}
        if rule:
            details['rule'] = rule
        if threshold is not None:
            details['threshold'] = threshold
        if actual_value is not None:
            details['actual_value'] = actual_value
            
        super().__init__(message, details=details)
        self.rule = rule
        self.threshold = threshold
        self.actual_value = actual_value


# Exception hierarchy helper functions

def get_error_hierarchy() -> Dict[str, Any]:
    """Get the exception hierarchy for documentation."""
    return {
        'PipelineError': {
            'description': 'Base exception for all pipeline errors',
            'children': {
                'ValidationError': {
                    'description': 'Data validation errors',
                    'children': {
                        'BusinessRuleError': 'Business rule violations'
                    }
                },
                'ProcessingError': {
                    'description': 'Data processing errors',
                    'children': {
                        'TransformationError': 'Data transformation errors'
                    }
                },
                'DataLoadError': 'Data loading and file I/O errors',
                'AnalyticsError': {
                    'description': 'Analytics computation errors',
                    'children': {
                        'FraudDetectionError': 'Fraud detection specific errors'
                    }
                },
                'ConfigurationError': 'Configuration and settings errors',
                'DatabaseError': 'Database operation errors',
                'ExternalServiceError': 'External service communication errors'
            }
        }
    }


def format_error_context(error: PipelineError) -> str:
    """Format error with full context for logging."""
    context_parts = [
        f"Error: {error.message}",
        f"Type: {type(error).__name__}"
    ]
    
    if hasattr(error, 'processor') and error.processor:
        context_parts.append(f"Processor: {error.processor}")
    
    if hasattr(error, 'field') and error.field:
        context_parts.append(f"Field: {error.field}")
    
    if hasattr(error, 'file_path') and error.file_path:
        context_parts.append(f"File: {error.file_path}")
    
    if error.details:
        details_str = ", ".join(f"{k}={v}" for k, v in error.details.items())
        context_parts.append(f"Details: {details_str}")
    
    return " | ".join(context_parts)