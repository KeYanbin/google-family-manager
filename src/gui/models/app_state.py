"""
Application State Module
Centralized state management for the GUI application.

This module implements the AppState data class as specified in the design document,
providing clear separation between UI state and business logic.

Requirements: 9.1, 9.2
"""

from dataclasses import dataclass, field
from typing import Optional, Callable, List
from enum import Enum, auto


class ConnectionState(Enum):
    """Connection state enumeration."""
    DISCONNECTED = auto()
    CONNECTING = auto()
    CONNECTED = auto()
    ERROR = auto()


class OperationState(Enum):
    """Operation state enumeration."""
    IDLE = auto()
    RUNNING = auto()
    PAUSED = auto()
    COMPLETED = auto()
    FAILED = auto()


@dataclass
class AppState:
    """
    Application state data class.
    
    Maintains the central state of the application and provides
    methods for state updates with change notification support.
    
    Requirements: 9.1, 9.2
    
    Attributes:
        is_connected: Whether the user is logged in
        current_email: The currently logged in email address
        is_operation_running: Whether a batch operation is in progress
        operation_progress: Tuple of (current, total) for progress tracking
        connection_state: Detailed connection state
        operation_state: Detailed operation state
    """
    
    # Core state fields
    is_connected: bool = False
    current_email: Optional[str] = None
    is_operation_running: bool = False
    operation_progress: tuple = (0, 0)  # (current, total)
    
    # Detailed state enums
    connection_state: ConnectionState = ConnectionState.DISCONNECTED
    operation_state: OperationState = OperationState.IDLE
    
    # Error state
    last_error: Optional[str] = None
    
    # State change listeners (not serialized)
    _listeners: List[Callable[['AppState'], None]] = field(
        default_factory=list, 
        repr=False, 
        compare=False
    )
    
    def add_listener(self, listener: Callable[['AppState'], None]) -> None:
        """
        Add a state change listener.
        
        Args:
            listener: Callback function that receives the updated state
        """
        if listener not in self._listeners:
            self._listeners.append(listener)
    
    def remove_listener(self, listener: Callable[['AppState'], None]) -> None:
        """
        Remove a state change listener.
        
        Args:
            listener: The listener to remove
        """
        if listener in self._listeners:
            self._listeners.remove(listener)
    
    def _notify_listeners(self) -> None:
        """Notify all listeners of state change."""
        for listener in self._listeners:
            try:
                listener(self)
            except Exception:
                pass  # Don't let listener errors break state updates
    
    # ===== State Update Methods (Requirements: 9.2) =====
    
    def set_connected(self, email: str) -> None:
        """
        Update state to connected.
        
        Args:
            email: The logged in email address
        """
        self.is_connected = True
        self.current_email = email
        self.connection_state = ConnectionState.CONNECTED
        self.last_error = None
        self._notify_listeners()
    
    def set_disconnected(self) -> None:
        """Update state to disconnected."""
        self.is_connected = False
        self.current_email = None
        self.connection_state = ConnectionState.DISCONNECTED
        self._notify_listeners()
    
    def set_connecting(self) -> None:
        """Update state to connecting."""
        self.connection_state = ConnectionState.CONNECTING
        self._notify_listeners()
    
    def set_connection_error(self, error: str) -> None:
        """
        Update state to connection error.
        
        Args:
            error: Error message
        """
        self.is_connected = False
        self.connection_state = ConnectionState.ERROR
        self.last_error = error
        self._notify_listeners()
    
    def start_operation(self) -> None:
        """Update state when operation starts."""
        self.is_operation_running = True
        self.operation_state = OperationState.RUNNING
        self.operation_progress = (0, 0)
        self._notify_listeners()
    
    def stop_operation(self) -> None:
        """Update state when operation stops."""
        self.is_operation_running = False
        self.operation_state = OperationState.IDLE
        self._notify_listeners()
    
    def complete_operation(self, success: bool = True) -> None:
        """
        Update state when operation completes.
        
        Args:
            success: Whether the operation was successful
        """
        self.is_operation_running = False
        self.operation_state = OperationState.COMPLETED if success else OperationState.FAILED
        self._notify_listeners()
    
    def update_progress(self, current: int, total: int) -> None:
        """
        Update operation progress.
        
        Args:
            current: Current item number
            total: Total items
        """
        self.operation_progress = (current, total)
        self._notify_listeners()
    
    def reset_progress(self) -> None:
        """Reset progress to initial state."""
        self.operation_progress = (0, 0)
        self.operation_state = OperationState.IDLE
        self._notify_listeners()
    
    def clear_error(self) -> None:
        """Clear the last error."""
        self.last_error = None
        self._notify_listeners()
    
    # ===== State Query Methods =====
    
    def can_start_operation(self) -> bool:
        """
        Check if an operation can be started.
        
        Returns:
            True if connected and no operation running
        """
        return self.is_connected and not self.is_operation_running
    
    def get_progress_percentage(self) -> int:
        """
        Get progress as percentage.
        
        Returns:
            Progress percentage (0-100)
        """
        current, total = self.operation_progress
        if total <= 0:
            return 0
        return int((current / total) * 100)
    
    def get_progress_text(self) -> str:
        """
        Get progress as formatted text.
        
        Returns:
            Progress text like "5/10" or "0/0"
        """
        current, total = self.operation_progress
        return f"{current}/{total}"
    
    def has_error(self) -> bool:
        """
        Check if there's an error state.
        
        Returns:
            True if there's a last error
        """
        return self.last_error is not None
    
    def copy(self) -> 'AppState':
        """
        Create a copy of the current state.
        
        Returns:
            New AppState instance with same values
        """
        return AppState(
            is_connected=self.is_connected,
            current_email=self.current_email,
            is_operation_running=self.is_operation_running,
            operation_progress=self.operation_progress,
            connection_state=self.connection_state,
            operation_state=self.operation_state,
            last_error=self.last_error
        )


@dataclass
class UIConfig:
    """
    UI configuration data class.
    
    Stores UI-related configuration settings.
    """
    theme: str = "light"  # light, dark, system
    scaling: float = 1.0
    window_width: int = 900
    window_height: int = 700
    min_width: int = 600
    min_height: int = 500
