"""
Error Classification Module
Centralized error types and handling strategies
"""

from enum import Enum
from typing import Optional, Any
from dataclasses import dataclass


class ErrorCategory(Enum):
    """
    Error classification for determining handling strategy

    Categories:
    - TRANSIENT: Temporary errors that can be automatically retried
    - AUTH_CHALLENGE: Authentication challenges requiring user intervention
    - PERMISSION: Permission or account-related issues
    - LOCATOR_FAILED: Page structure changes, locator failures
    - BUSINESS: Business logic errors (invalid email, already member, etc.)
    - SYSTEM: Critical system errors (browser crash, memory issues)
    """

    # Transient errors - can auto-retry with exponential backoff
    TRANSIENT = "transient"

    # Authentication challenges - need user intervention
    AUTH_CHALLENGE = "auth"

    # Permission errors - skip and continue
    PERMISSION = "permission"

    # Locator failures - stop and report
    LOCATOR_FAILED = "locator"

    # Business logic errors - log and continue
    BUSINESS = "business"

    # System errors - critical failure
    SYSTEM = "system"


@dataclass
class RetryStrategy:
    """Retry configuration for an error category"""
    should_retry: bool
    max_attempts: int
    base_delay: float  # seconds
    exponential_backoff: bool
    requires_user_action: bool


# Retry strategies per error category
RETRY_STRATEGIES: dict[ErrorCategory, RetryStrategy] = {
    ErrorCategory.TRANSIENT: RetryStrategy(
        should_retry=True,
        max_attempts=3,
        base_delay=2.0,
        exponential_backoff=True,
        requires_user_action=False
    ),
    ErrorCategory.AUTH_CHALLENGE: RetryStrategy(
        should_retry=False,
        max_attempts=0,
        base_delay=0,
        exponential_backoff=False,
        requires_user_action=True
    ),
    ErrorCategory.PERMISSION: RetryStrategy(
        should_retry=False,
        max_attempts=0,
        base_delay=0,
        exponential_backoff=False,
        requires_user_action=False
    ),
    ErrorCategory.LOCATOR_FAILED: RetryStrategy(
        should_retry=False,
        max_attempts=0,
        base_delay=0,
        exponential_backoff=False,
        requires_user_action=True
    ),
    ErrorCategory.BUSINESS: RetryStrategy(
        should_retry=False,
        max_attempts=0,
        base_delay=0,
        exponential_backoff=False,
        requires_user_action=False
    ),
    ErrorCategory.SYSTEM: RetryStrategy(
        should_retry=False,
        max_attempts=0,
        base_delay=0,
        exponential_backoff=False,
        requires_user_action=True
    ),
}


class AppError(Exception):
    """
    Base application error with category classification

    Attributes:
        message: Human-readable error message
        category: Error category for handling strategy
        details: Additional error context
        original_error: Original exception if wrapped
        recoverable: Whether the operation can continue
    """

    def __init__(
        self,
        message: str,
        category: ErrorCategory = ErrorCategory.SYSTEM,
        details: Optional[dict[str, Any]] = None,
        original_error: Optional[Exception] = None,
        recoverable: bool = False
    ):
        super().__init__(message)
        self.message = message
        self.category = category
        self.details = details or {}
        self.original_error = original_error
        self.recoverable = recoverable

    @property
    def retry_strategy(self) -> RetryStrategy:
        """Get the retry strategy for this error"""
        return RETRY_STRATEGIES[self.category]

    def __str__(self) -> str:
        return f"[{self.category.value}] {self.message}"


# Specific error classes for common scenarios

class NetworkError(AppError):
    """Network-related transient errors"""

    def __init__(self, message: str, **kwargs):
        super().__init__(
            message,
            category=ErrorCategory.TRANSIENT,
            recoverable=True,
            **kwargs
        )


class AuthenticationError(AppError):
    """Authentication challenge errors"""

    def __init__(self, message: str, challenge_type: str = "unknown", **kwargs):
        details = kwargs.pop("details", {})
        details["challenge_type"] = challenge_type
        super().__init__(
            message,
            category=ErrorCategory.AUTH_CHALLENGE,
            details=details,
            **kwargs
        )


class PermissionError(AppError):
    """Permission or account restriction errors"""

    def __init__(self, message: str, **kwargs):
        super().__init__(
            message,
            category=ErrorCategory.PERMISSION,
            recoverable=True,
            **kwargs
        )


class LocatorError(AppError):
    """Page element locator failures"""

    def __init__(
        self,
        message: str,
        locator: str = "",
        page_url: str = "",
        **kwargs
    ):
        details = kwargs.pop("details", {})
        details.update({"locator": locator, "page_url": page_url})
        super().__init__(
            message,
            category=ErrorCategory.LOCATOR_FAILED,
            details=details,
            **kwargs
        )


class BusinessError(AppError):
    """Business logic errors (invalid data, already exists, etc.)"""

    def __init__(self, message: str, **kwargs):
        super().__init__(
            message,
            category=ErrorCategory.BUSINESS,
            recoverable=True,
            **kwargs
        )


class SessionError(AppError):
    """Session-related errors"""

    def __init__(self, message: str, expired: bool = False, **kwargs):
        details = kwargs.pop("details", {})
        details["expired"] = expired
        super().__init__(
            message,
            category=ErrorCategory.AUTH_CHALLENGE if expired else ErrorCategory.SYSTEM,
            details=details,
            **kwargs
        )


class BrowserError(AppError):
    """Browser-related system errors"""

    def __init__(self, message: str, **kwargs):
        super().__init__(
            message,
            category=ErrorCategory.SYSTEM,
            **kwargs
        )


def classify_browser_error(error: Exception) -> ErrorCategory:
    """
    Classify a browser automation error into an error category

    Works with DrissionPage errors

    Args:
        error: The browser automation exception

    Returns:
        Appropriate ErrorCategory
    """
    error_str = str(error).lower()

    # Network errors
    if any(term in error_str for term in ["timeout", "net::", "network", "connection"]):
        return ErrorCategory.TRANSIENT

    # Element not found
    if any(term in error_str for term in ["element", "not found", "no such element", "找不到"]):
        return ErrorCategory.LOCATOR_FAILED

    # Browser disconnected/crashed
    if any(term in error_str for term in ["crash", "closed", "disconnected", "已断开"]):
        return ErrorCategory.SYSTEM

    # Default to transient (most automation errors are recoverable)
    return ErrorCategory.TRANSIENT


# Alias for backwards compatibility
classify_playwright_error = classify_browser_error
