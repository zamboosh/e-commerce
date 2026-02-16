"""Date and time processing utilities."""

from datetime import datetime, timedelta, timezone
from typing import Optional, Union, List, Tuple
import pandas as pd
import pytz
from dateutil import parser

from ..config.logging_config import LoggingMixin


class DateTimeProcessor(LoggingMixin):
    """Utilities for date and time processing."""
    
    def __init__(self, default_timezone: str = "UTC"):
        self.default_timezone = pytz.timezone(default_timezone)
        
    def parse_timestamp(self, timestamp: Union[str, datetime], 
                       input_timezone: Optional[str] = None) -> datetime:
        """Parse timestamp from various formats."""
        if isinstance(timestamp, datetime):
            if timestamp.tzinfo is None:
                # Naive datetime, assume input timezone or default
                tz = pytz.timezone(input_timezone) if input_timezone else self.default_timezone
                return tz.localize(timestamp)
            return timestamp
        
        if isinstance(timestamp, str):
            try:
                # Try ISO format first
                if 'T' in timestamp:
                    dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                    if dt.tzinfo is None:
                        tz = pytz.timezone(input_timezone) if input_timezone else self.default_timezone
                        return tz.localize(dt)
                    return dt
                
                # Use dateutil parser for other formats
                dt = parser.parse(timestamp)
                if dt.tzinfo is None:
                    tz = pytz.timezone(input_timezone) if input_timezone else self.default_timezone
                    return tz.localize(dt)
                return dt
                
            except (ValueError, TypeError) as e:
                self.logger.error(f"Failed to parse timestamp: {timestamp}", error=str(e))
                raise ValueError(f"Unable to parse timestamp: {timestamp}")
        
        raise ValueError(f"Invalid timestamp type: {type(timestamp)}")
    
    def convert_timezone(self, dt: datetime, target_timezone: str) -> datetime:
        """Convert datetime to target timezone."""
        if dt.tzinfo is None:
            dt = self.default_timezone.localize(dt)
        
        target_tz = pytz.timezone(target_timezone)
        return dt.astimezone(target_tz)
    
    def to_utc(self, dt: datetime) -> datetime:
        """Convert datetime to UTC."""
        return self.convert_timezone(dt, "UTC")
    
    def normalize_timestamps(self, timestamps: List[Union[str, datetime]], 
                           input_timezone: Optional[str] = None,
                           output_timezone: str = "UTC") -> List[datetime]:
        """Normalize a list of timestamps to consistent timezone."""
        normalized = []
        
        for ts in timestamps:
            try:
                parsed_dt = self.parse_timestamp(ts, input_timezone)
                normalized_dt = self.convert_timezone(parsed_dt, output_timezone)
                normalized.append(normalized_dt)
            except Exception as e:
                self.logger.warning(f"Failed to normalize timestamp: {ts}", error=str(e))
                normalized.append(None)
        
        return normalized
    
    def get_business_hours_range(self, date: datetime, 
                               start_hour: int = 9, end_hour: int = 17,
                               timezone: str = "UTC") -> Tuple[datetime, datetime]:
        """Get business hours range for a given date."""
        tz = pytz.timezone(timezone)
        
        # Ensure date is in the target timezone
        if date.tzinfo is None:
            date = self.default_timezone.localize(date)
        date = date.astimezone(tz)
        
        start_time = tz.localize(datetime.combine(date.date(), datetime.min.time().replace(hour=start_hour)))
        end_time = tz.localize(datetime.combine(date.date(), datetime.min.time().replace(hour=end_hour)))
        
        return start_time, end_time
    
    def is_business_hours(self, dt: datetime, 
                         start_hour: int = 9, end_hour: int = 17,
                         timezone: str = "UTC", 
                         include_weekends: bool = False) -> bool:
        """Check if datetime falls within business hours."""
        # Convert to target timezone
        tz = pytz.timezone(timezone)
        if dt.tzinfo is None:
            dt = self.default_timezone.localize(dt)
        dt = dt.astimezone(tz)
        
        # Check weekend
        if not include_weekends and dt.weekday() >= 5:  # Saturday = 5, Sunday = 6
            return False
        
        # Check hour range
        return start_hour <= dt.hour < end_hour
    
    def get_time_buckets(self, start_date: datetime, end_date: datetime,
                        bucket_size: str = "1H") -> List[datetime]:
        """Generate time buckets between start and end dates."""
        date_range = pd.date_range(start=start_date, end=end_date, freq=bucket_size)
        return date_range.tolist()
    
    def calculate_business_days(self, start_date: datetime, end_date: datetime) -> int:
        """Calculate number of business days between two dates."""
        if start_date > end_date:
            start_date, end_date = end_date, start_date
        
        # Convert to dates only
        start_date = start_date.date() if isinstance(start_date, datetime) else start_date
        end_date = end_date.date() if isinstance(end_date, datetime) else end_date
        
        # Generate business days
        business_days = pd.bdate_range(start=start_date, end=end_date)
        return len(business_days)
    
    def get_time_since_last(self, timestamps: List[datetime]) -> List[Optional[float]]:
        """Calculate time since last occurrence in hours."""
        if not timestamps:
            return []
        
        sorted_timestamps = sorted(timestamps)
        time_diffs = [None]  # First timestamp has no previous
        
        for i in range(1, len(sorted_timestamps)):
            diff = sorted_timestamps[i] - sorted_timestamps[i-1]
            hours_diff = diff.total_seconds() / 3600
            time_diffs.append(hours_diff)
        
        return time_diffs
    
    def group_by_time_period(self, data: pd.DataFrame, 
                            timestamp_column: str,
                            period: str = "D") -> pd.DataFrame:
        """Group data by time period."""
        if timestamp_column not in data.columns:
            raise ValueError(f"Column {timestamp_column} not found in data")
        
        # Ensure datetime type
        data[timestamp_column] = pd.to_datetime(data[timestamp_column])
        
        # Set as index for resampling
        data_indexed = data.set_index(timestamp_column)
        
        # Group by period
        grouped = data_indexed.resample(period).agg({
            col: 'count' if col != timestamp_column else 'size' 
            for col in data.columns if col != timestamp_column
        })
        
        return grouped.reset_index()


class BusinessCalendar(LoggingMixin):
    """Business calendar with holiday and weekend handling."""
    
    def __init__(self, country_code: str = "US"):
        self.country_code = country_code
        self.holidays = self._load_holidays()
    
    def _load_holidays(self) -> List[datetime]:
        """Load holidays for the specified country."""
        # In production, this would load from a holiday API or database
        # For now, return common US holidays for demonstration
        current_year = datetime.now().year
        us_holidays = [
            datetime(current_year, 1, 1),   # New Year's Day
            datetime(current_year, 7, 4),   # Independence Day  
            datetime(current_year, 12, 25), # Christmas Day
        ]
        return us_holidays
    
    def is_business_day(self, date: datetime) -> bool:
        """Check if date is a business day."""
        # Check if weekend
        if date.weekday() >= 5:
            return False
        
        # Check if holiday
        date_only = date.date() if isinstance(date, datetime) else date
        for holiday in self.holidays:
            holiday_date = holiday.date() if isinstance(holiday, datetime) else holiday
            if date_only == holiday_date:
                return False
        
        return True
    
    def next_business_day(self, date: datetime) -> datetime:
        """Get next business day."""
        next_day = date + timedelta(days=1)
        
        while not self.is_business_day(next_day):
            next_day += timedelta(days=1)
        
        return next_day
    
    def previous_business_day(self, date: datetime) -> datetime:
        """Get previous business day."""
        prev_day = date - timedelta(days=1)
        
        while not self.is_business_day(prev_day):
            prev_day -= timedelta(days=1)
        
        return prev_day
    
    def business_days_between(self, start_date: datetime, end_date: datetime) -> int:
        """Count business days between two dates."""
        if start_date > end_date:
            return 0
        
        count = 0
        current_date = start_date
        
        while current_date <= end_date:
            if self.is_business_day(current_date):
                count += 1
            current_date += timedelta(days=1)
        
        return count


class TimeZoneManager:
    """Manage timezone operations for global e-commerce."""
    
    COMMON_TIMEZONES = {
        'US': ['America/New_York', 'America/Chicago', 'America/Denver', 'America/Los_Angeles'],
        'EU': ['Europe/London', 'Europe/Paris', 'Europe/Berlin', 'Europe/Madrid'],
        'ASIA': ['Asia/Tokyo', 'Asia/Shanghai', 'Asia/Kolkata', 'Asia/Singapore'],
        'OCEANIA': ['Australia/Sydney', 'Australia/Melbourne', 'Pacific/Auckland'],
    }
    
    @classmethod
    def get_timezone_by_country(cls, country_code: str) -> str:
        """Get primary timezone for a country."""
        timezone_map = {
            'US': 'America/New_York',
            'CA': 'America/Toronto', 
            'GB': 'Europe/London',
            'DE': 'Europe/Berlin',
            'FR': 'Europe/Paris',
            'JP': 'Asia/Tokyo',
            'CN': 'Asia/Shanghai',
            'AU': 'Australia/Sydney',
            'IN': 'Asia/Kolkata',
        }
        
        return timezone_map.get(country_code.upper(), 'UTC')
    
    @classmethod
    def convert_to_local_time(cls, utc_time: datetime, country_code: str) -> datetime:
        """Convert UTC time to local time for a country."""
        local_tz_name = cls.get_timezone_by_country(country_code)
        local_tz = pytz.timezone(local_tz_name)
        
        if utc_time.tzinfo is None:
            utc_time = pytz.UTC.localize(utc_time)
        
        return utc_time.astimezone(local_tz)
    
    @classmethod
    def get_business_hours_by_region(cls, region: str) -> Tuple[int, int]:
        """Get standard business hours for a region."""
        business_hours = {
            'US': (9, 17),      # 9 AM - 5 PM
            'EU': (9, 18),      # 9 AM - 6 PM  
            'ASIA': (9, 18),    # 9 AM - 6 PM
            'MENA': (8, 16),    # 8 AM - 4 PM
        }
        
        return business_hours.get(region.upper(), (9, 17))