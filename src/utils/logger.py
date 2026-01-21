"""
Logging Configuration Module
Loguru-based logging with GUI integration support
"""

import sys
from pathlib import Path
from typing import Optional, Callable
from loguru import logger


# Global callback for GUI log updates
_gui_log_callback: Optional[Callable[[str], None]] = None


def set_gui_log_callback(callback: Callable[[str], None]) -> None:
    """
    Set a callback function to receive log messages for GUI display

    Args:
        callback: Function that accepts a formatted log message string
    """
    global _gui_log_callback
    _gui_log_callback = callback


def _gui_sink(message) -> None:
    """Custom sink that forwards logs to GUI"""
    if _gui_log_callback:
        _gui_log_callback(message.strip())


def setup_logger(
    level: str = "INFO",
    log_file: Optional[Path] = None,
    rotation: str = "10 MB",
    retention: str = "7 days",
    enable_gui_sink: bool = True
) -> None:
    """
    Configure the global logger

    Args:
        level: Minimum log level (DEBUG, INFO, WARNING, ERROR)
        log_file: Path to log file (optional)
        rotation: Log rotation threshold
        retention: Log retention period
        enable_gui_sink: Whether to enable GUI log forwarding
    """
    # Remove default handler
    logger.remove()

    # Console handler with colored output
    console_format = (
        "<green>{time:HH:mm:ss}</green> | "
        "<level>{level: <8}</level> | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
        "<level>{message}</level>"
    )
    logger.add(
        sys.stderr,
        format=console_format,
        level=level,
        colorize=True
    )

    # File handler if specified
    if log_file:
        # Ensure log directory exists
        log_file.parent.mkdir(parents=True, exist_ok=True)

        file_format = (
            "{time:YYYY-MM-DD HH:mm:ss.SSS} | "
            "{level: <8} | "
            "{name}:{function}:{line} - "
            "{message}"
        )
        logger.add(
            str(log_file),
            format=file_format,
            level=level,
            rotation=rotation,
            retention=retention,
            encoding="utf-8",
            enqueue=True  # Thread-safe
        )

    # GUI sink for real-time log display
    if enable_gui_sink:
        gui_format = "[{time:HH:mm:ss}] {level.icon} {message}"
        logger.add(
            _gui_sink,
            format=gui_format,
            level=level,
            filter=lambda record: _gui_log_callback is not None
        )

    logger.info("Logger initialized successfully")


def get_logger(name: str = None):
    """
    Get a logger instance

    Args:
        name: Optional name for the logger context

    Returns:
        Logger instance
    """
    if name:
        return logger.bind(name=name)
    return logger


# Utility functions for common log patterns
def log_operation_start(operation: str, details: str = "") -> None:
    """Log the start of an operation"""
    msg = f"🔄 Starting: {operation}"
    if details:
        msg += f" - {details}"
    logger.info(msg)


def log_operation_success(operation: str, details: str = "") -> None:
    """Log successful operation completion"""
    msg = f"✅ Success: {operation}"
    if details:
        msg += f" - {details}"
    logger.success(msg)


def log_operation_warning(operation: str, details: str = "") -> None:
    """Log operation warning"""
    msg = f"⚠️ Warning: {operation}"
    if details:
        msg += f" - {details}"
    logger.warning(msg)


def log_operation_error(operation: str, error: Exception = None, details: str = "") -> None:
    """Log operation error"""
    msg = f"❌ Error: {operation}"
    if details:
        msg += f" - {details}"
    if error:
        msg += f" | Exception: {type(error).__name__}: {str(error)}"
    logger.error(msg)


def log_member_result(email: str, result: str, icon: str = "✅") -> None:
    """Log member operation result"""
    logger.info(f"{icon} {email} - {result}")


# Email sanitization for logging (partial masking)
def sanitize_email(email: str) -> str:
    """
    Partially mask email for logging

    Args:
        email: Full email address

    Returns:
        Masked email (e.g., "us***@gmail.com")
    """
    if "@" not in email:
        return "***"

    local, domain = email.rsplit("@", 1)
    if len(local) <= 2:
        masked_local = local[0] + "***"
    else:
        masked_local = local[:2] + "***"

    return f"{masked_local}@{domain}"
