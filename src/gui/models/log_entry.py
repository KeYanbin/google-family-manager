"""
Log Entry Module
Data structures for log entries with severity levels

Requirements: 4.1
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class LogLevel(Enum):
    """
    Log severity levels with associated display properties.
    
    Levels are ordered by severity: INFO < SUCCESS < WARNING < ERROR
    """
    INFO = "info"
    SUCCESS = "success"
    WARNING = "warning"
    ERROR = "error"
    
    @property
    def icon(self) -> str:
        """Get the icon/emoji for this log level."""
        icons = {
            LogLevel.INFO: "ℹ️",
            LogLevel.SUCCESS: "✅",
            LogLevel.WARNING: "⚠️",
            LogLevel.ERROR: "❌",
        }
        return icons.get(self, "•")
    
    @property
    def severity(self) -> int:
        """
        Get numeric severity for comparison.
        Higher values = more severe.
        """
        severities = {
            LogLevel.INFO: 0,
            LogLevel.SUCCESS: 1,
            LogLevel.WARNING: 2,
            LogLevel.ERROR: 3,
        }
        return severities.get(self, 0)
    
    def __ge__(self, other: "LogLevel") -> bool:
        """Compare severity levels."""
        if not isinstance(other, LogLevel):
            return NotImplemented
        return self.severity >= other.severity
    
    def __gt__(self, other: "LogLevel") -> bool:
        """Compare severity levels."""
        if not isinstance(other, LogLevel):
            return NotImplemented
        return self.severity > other.severity
    
    def __le__(self, other: "LogLevel") -> bool:
        """Compare severity levels."""
        if not isinstance(other, LogLevel):
            return NotImplemented
        return self.severity <= other.severity
    
    def __lt__(self, other: "LogLevel") -> bool:
        """Compare severity levels."""
        if not isinstance(other, LogLevel):
            return NotImplemented
        return self.severity < other.severity


@dataclass
class LogEntry:
    """
    Represents a single log entry with timestamp, level, and message.
    
    Attributes:
        message: The log message content
        level: Severity level of the log entry
        timestamp: When the log entry was created
        
    Requirements: 4.1
    """
    message: str
    level: LogLevel = LogLevel.INFO
    timestamp: datetime = field(default_factory=datetime.now)
    
    @property
    def formatted(self) -> str:
        """
        Get the formatted log entry string with timestamp.
        
        Returns:
            Formatted string like "[HH:MM:SS] message"
        """
        time_str = self.timestamp.strftime("%H:%M:%S")
        return f"[{time_str}] {self.message}"
    
    @property
    def formatted_with_icon(self) -> str:
        """
        Get the formatted log entry string with icon and timestamp.
        
        Returns:
            Formatted string like "[HH:MM:SS] ✅ message"
        """
        time_str = self.timestamp.strftime("%H:%M:%S")
        return f"[{time_str}] {self.level.icon} {self.message}"
    
    def matches_filter(self, filter_level: Optional[LogLevel]) -> bool:
        """
        Check if this entry passes the filter level.
        
        Args:
            filter_level: Minimum level to show, or None to show all
            
        Returns:
            True if entry should be visible with given filter
        """
        if filter_level is None:
            return True
        return self.level >= filter_level
    
    def matches_search(self, search_text: str) -> bool:
        """
        Check if this entry matches the search text (case-insensitive).
        
        Args:
            search_text: Text to search for
            
        Returns:
            True if message contains search text
        """
        if not search_text:
            return True
        return search_text.lower() in self.message.lower()
    
    @classmethod
    def info(cls, message: str) -> "LogEntry":
        """Create an INFO level log entry."""
        return cls(message=message, level=LogLevel.INFO)
    
    @classmethod
    def success(cls, message: str) -> "LogEntry":
        """Create a SUCCESS level log entry."""
        return cls(message=message, level=LogLevel.SUCCESS)
    
    @classmethod
    def warning(cls, message: str) -> "LogEntry":
        """Create a WARNING level log entry."""
        return cls(message=message, level=LogLevel.WARNING)
    
    @classmethod
    def error(cls, message: str) -> "LogEntry":
        """Create an ERROR level log entry."""
        return cls(message=message, level=LogLevel.ERROR)
