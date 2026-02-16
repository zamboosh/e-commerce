"""Base processor class for data pipeline operations."""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, TypeVar, Generic
import pandas as pd

from ..config.logging_config import LoggingMixin

T = TypeVar('T')


class ProcessingError(Exception):
    """Custom exception for processing errors."""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.details = details or {}


class BaseProcessor(ABC, LoggingMixin, Generic[T]):
    """Abstract base class for all data processors."""
    
    def __init__(self, name: Optional[str] = None):
        """Initialize processor with optional name."""
        self.name = name or self.__class__.__name__
        self.processing_stats = {
            "total_processed": 0,
            "successful": 0,
            "failed": 0,
            "errors": [],
        }
    
    @abstractmethod
    def process(self, data: Any) -> T:
        """Process the input data and return transformed result."""
        pass
    
    def process_batch(self, data_list: List[Any]) -> List[T]:
        """Process a batch of data items."""
        results = []
        
        self.logger.info(
            "Starting batch processing",
            processor=self.name,
            batch_size=len(data_list)
        )
        
        for i, item in enumerate(data_list):
            try:
                result = self.process(item)
                results.append(result)
                self.processing_stats["successful"] += 1
            except Exception as e:
                self.logger.error(
                    "Failed to process item",
                    processor=self.name,
                    item_index=i,
                    error=str(e)
                )
                self.processing_stats["failed"] += 1
                self.processing_stats["errors"].append({
                    "index": i,
                    "error": str(e),
                    "item": str(item)[:200]  # Truncate for logging
                })
                
            self.processing_stats["total_processed"] += 1
        
        self.logger.info(
            "Batch processing completed",
            processor=self.name,
            stats=self.processing_stats
        )
        
        return results
    
    def get_stats(self) -> Dict[str, Any]:
        """Get processing statistics."""
        return self.processing_stats.copy()
    
    def reset_stats(self) -> None:
        """Reset processing statistics."""
        self.processing_stats = {
            "total_processed": 0,
            "successful": 0,
            "failed": 0,
            "errors": [],
        }
    
    def validate_input(self, data: Any) -> bool:
        """Validate input data format."""
        return data is not None
    
    def handle_error(self, error: Exception, context: Dict[str, Any] = None) -> None:
        """Handle processing errors with context."""
        error_details = {
            "processor": self.name,
            "error_type": type(error).__name__,
            "error_message": str(error),
            **(context or {})
        }
        
        self.logger.error("Processing error occurred", **error_details)
        
        if isinstance(error, ProcessingError):
            error_details.update(error.details)
        
        raise ProcessingError(
            f"Error in {self.name}: {str(error)}",
            details=error_details
        )


class DataFrameProcessor(BaseProcessor[pd.DataFrame]):
    """Base class for processors that work with pandas DataFrames."""
    
    def validate_dataframe(self, df: pd.DataFrame, required_columns: List[str] = None) -> bool:
        """Validate DataFrame structure."""
        if df is None or df.empty:
            raise ProcessingError("DataFrame is empty or None")
        
        if required_columns:
            missing_columns = set(required_columns) - set(df.columns)
            if missing_columns:
                raise ProcessingError(
                    f"Missing required columns: {missing_columns}",
                    details={"missing_columns": list(missing_columns)}
                )
        
        return True
    
    def clean_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """Apply common DataFrame cleaning operations."""
        # Remove duplicate rows
        initial_rows = len(df)
        df = df.drop_duplicates()
        
        # Log cleaning results
        removed_duplicates = initial_rows - len(df)
        if removed_duplicates > 0:
            self.logger.info(
                "Removed duplicate rows",
                processor=self.name,
                duplicates_removed=removed_duplicates
            )
        
        return df