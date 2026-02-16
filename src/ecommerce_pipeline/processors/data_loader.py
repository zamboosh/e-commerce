"""Data loading utilities for various file formats."""

import json
import csv
from pathlib import Path
from typing import List, Dict, Any, Union, Optional
import pandas as pd

from .base_processor import BaseProcessor, ProcessingError


class DataLoader(BaseProcessor[List[Dict[str, Any]]]):
    """Data loader for JSON and CSV files."""
    
    def __init__(self, file_path: Union[str, Path]):
        super().__init__("DataLoader")
        self.file_path = Path(file_path)
        
        if not self.file_path.exists():
            raise ProcessingError(
                f"File does not exist: {self.file_path}",
                details={"file_path": str(self.file_path)}
            )
    
    def process(self, data: Any = None) -> List[Dict[str, Any]]:
        """Load data from the specified file."""
        try:
            if self.file_path.suffix.lower() == '.json':
                return self._load_json()
            elif self.file_path.suffix.lower() == '.csv':
                return self._load_csv()
            else:
                raise ProcessingError(
                    f"Unsupported file format: {self.file_path.suffix}",
                    details={"file_path": str(self.file_path)}
                )
        except Exception as e:
            self.handle_error(e, {"file_path": str(self.file_path)})
    
    def _load_json(self) -> List[Dict[str, Any]]:
        """Load data from JSON file."""
        self.logger.info("Loading JSON file", file_path=str(self.file_path))
        
        try:
            with open(self.file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Handle different JSON structures
            if isinstance(data, list):
                result = data
            elif isinstance(data, dict):
                # If it's a single object, wrap in list
                result = [data]
            else:
                raise ProcessingError(
                    "JSON file must contain an object or array",
                    details={"data_type": type(data).__name__}
                )
            
            self.logger.info(
                "JSON file loaded successfully",
                file_path=str(self.file_path),
                record_count=len(result)
            )
            
            return result
            
        except json.JSONDecodeError as e:
            raise ProcessingError(
                f"Invalid JSON format: {e}",
                details={"file_path": str(self.file_path), "json_error": str(e)}
            )
    
    def _load_csv(self) -> List[Dict[str, Any]]:
        """Load data from CSV file."""
        self.logger.info("Loading CSV file", file_path=str(self.file_path))
        
        try:
            df = pd.read_csv(self.file_path)
            
            # Convert DataFrame to list of dictionaries
            result = df.to_dict('records')
            
            self.logger.info(
                "CSV file loaded successfully",
                file_path=str(self.file_path),
                record_count=len(result),
                columns=list(df.columns)
            )
            
            return result
            
        except Exception as e:
            raise ProcessingError(
                f"Error reading CSV file: {e}",
                details={"file_path": str(self.file_path), "csv_error": str(e)}
            )
    
    def load_as_dataframe(self) -> pd.DataFrame:
        """Load data directly as pandas DataFrame."""
        try:
            if self.file_path.suffix.lower() == '.json':
                data = self._load_json()
                return pd.DataFrame(data)
            elif self.file_path.suffix.lower() == '.csv':
                return pd.read_csv(self.file_path)
            else:
                raise ProcessingError(
                    f"Unsupported file format: {self.file_path.suffix}",
                    details={"file_path": str(self.file_path)}
                )
        except Exception as e:
            self.handle_error(e, {"file_path": str(self.file_path)})


class MultiFileLoader(BaseProcessor[Dict[str, List[Dict[str, Any]]]]):
    """Load multiple data files with different formats."""
    
    def __init__(self, file_paths: Dict[str, Union[str, Path]]):
        super().__init__("MultiFileLoader")
        self.file_paths = {
            name: Path(path) for name, path in file_paths.items()
        }
        
        # Validate all files exist
        for name, path in self.file_paths.items():
            if not path.exists():
                raise ProcessingError(
                    f"File '{name}' does not exist: {path}",
                    details={"file_name": name, "file_path": str(path)}
                )
    
    def process(self, data: Any = None) -> Dict[str, List[Dict[str, Any]]]:
        """Load all specified files."""
        results = {}
        
        for name, file_path in self.file_paths.items():
            try:
                loader = DataLoader(file_path)
                results[name] = loader.process()
                self.processing_stats["successful"] += 1
                
            except Exception as e:
                self.logger.error(
                    "Failed to load file",
                    file_name=name,
                    file_path=str(file_path),
                    error=str(e)
                )
                self.processing_stats["failed"] += 1
                self.processing_stats["errors"].append({
                    "file_name": name,
                    "file_path": str(file_path),
                    "error": str(e)
                })
                
            self.processing_stats["total_processed"] += 1
        
        if self.processing_stats["failed"] > 0:
            self.logger.warning(
                "Some files failed to load",
                stats=self.processing_stats
            )
        
        return results
    
    def load_as_dataframes(self) -> Dict[str, pd.DataFrame]:
        """Load all files as pandas DataFrames."""
        results = {}
        
        for name, file_path in self.file_paths.items():
            try:
                loader = DataLoader(file_path)
                results[name] = loader.load_as_dataframe()
                
            except Exception as e:
                self.logger.error(
                    "Failed to load file as DataFrame",
                    file_name=name,
                    file_path=str(file_path),
                    error=str(e)
                )
        
        return results


class StreamingDataLoader(BaseProcessor[Dict[str, Any]]):
    """Load and process data in streaming fashion for large files."""
    
    def __init__(self, file_path: Union[str, Path], chunk_size: int = 1000):
        super().__init__("StreamingDataLoader")
        self.file_path = Path(file_path)
        self.chunk_size = chunk_size
        
        if not self.file_path.exists():
            raise ProcessingError(
                f"File does not exist: {self.file_path}",
                details={"file_path": str(self.file_path)}
            )
    
    def process(self, data: Any = None) -> Dict[str, Any]:
        """Process file in chunks and return summary statistics."""
        if self.file_path.suffix.lower() == '.csv':
            return self._process_csv_chunks()
        else:
            raise ProcessingError(
                "Streaming is only supported for CSV files",
                details={"file_format": self.file_path.suffix}
            )
    
    def _process_csv_chunks(self) -> Dict[str, Any]:
        """Process CSV file in chunks."""
        chunk_stats = {
            "total_rows": 0,
            "chunks_processed": 0,
            "columns": None,
            "sample_data": None
        }
        
        self.logger.info(
            "Starting streaming CSV processing",
            file_path=str(self.file_path),
            chunk_size=self.chunk_size
        )
        
        try:
            chunk_iter = pd.read_csv(self.file_path, chunksize=self.chunk_size)
            
            for i, chunk in enumerate(chunk_iter):
                chunk_stats["total_rows"] += len(chunk)
                chunk_stats["chunks_processed"] += 1
                
                if chunk_stats["columns"] is None:
                    chunk_stats["columns"] = list(chunk.columns)
                
                if chunk_stats["sample_data"] is None:
                    chunk_stats["sample_data"] = chunk.head(3).to_dict('records')
                
                # Log progress periodically
                if i % 10 == 0:
                    self.logger.info(
                        "Processing chunk",
                        chunk_number=i,
                        rows_processed=chunk_stats["total_rows"]
                    )
            
            self.logger.info(
                "Streaming processing completed",
                final_stats=chunk_stats
            )
            
            return chunk_stats
            
        except Exception as e:
            raise ProcessingError(
                f"Error in streaming processing: {e}",
                details={"file_path": str(self.file_path)}
            )