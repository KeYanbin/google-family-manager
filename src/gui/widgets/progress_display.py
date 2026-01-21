"""
Progress Display Widget
Enhanced progress display with percentage, counts, and status indicators.

This module implements the progress display component as specified in the design document.

Requirements: 6.1, 6.2, 6.3
"""

import customtkinter as ctk
from typing import Optional
from enum import Enum, auto

from ..theme import (
    create_frame, create_label, create_progressbar,
    get_theme_config, SPACING
)


class ProgressState(Enum):
    """Progress display state enumeration."""
    IDLE = auto()           # Not started
    INDETERMINATE = auto()  # Running but progress unknown
    DETERMINATE = auto()    # Running with known progress
    COMPLETED = auto()      # Operation finished


class ProgressDisplay(ctk.CTkFrame):
    """
    Enhanced progress display component.
    
    Features:
    - Progress bar with percentage display (Requirement 6.1)
    - Indeterminate state support (Requirement 6.2)
    - Current/total count display (Requirement 6.3)
    - Completion status indication
    
    Requirements: 6.1, 6.2, 6.3
    """

    def __init__(
        self,
        parent,
        show_percentage: bool = True,
        show_counts: bool = True,
        height: int = 8,
        **kwargs
    ):
        """
        Initialize progress display.
        
        Args:
            parent: Parent widget
            show_percentage: Whether to show percentage label
            show_counts: Whether to show current/total counts
            height: Progress bar height in pixels
            **kwargs: Additional frame arguments
        """
        theme = get_theme_config()
        super().__init__(parent, fg_color="transparent", **kwargs)
        
        self._show_percentage = show_percentage
        self._show_counts = show_counts
        self._state = ProgressState.IDLE
        self._current = 0
        self._total = 0
        self._progress = 0.0
        
        # Configure grid
        self.grid_columnconfigure(0, weight=1)
        
        # Create UI components
        self._create_info_row()
        self._create_progress_bar(height)
        self._create_status_row()

    def _create_info_row(self) -> None:
        """Create the info row with percentage and counts."""
        info_frame = create_frame(self, variant="default")
        info_frame.grid(row=0, column=0, sticky="ew", pady=(0, SPACING["xs"]))
        
        # Percentage label (left side)
        if self._show_percentage:
            self.percentage_label = create_label(
                info_frame,
                variant="default",
                text="0%"
            )
            self.percentage_label.pack(side="left")
        
        # Count label (right side)
        if self._show_counts:
            self.count_label = create_label(
                info_frame,
                variant="secondary",
                text=""
            )
            self.count_label.pack(side="right")

    def _create_progress_bar(self, height: int) -> None:
        """Create the progress bar."""
        theme = get_theme_config()
        
        self.progress_bar = ctk.CTkProgressBar(
            self,
            corner_radius=4,
            height=height,
            fg_color=theme.colors["surface_tertiary"],
            progress_color=theme.colors["primary"]
        )
        self.progress_bar.grid(row=1, column=0, sticky="ew")
        self.progress_bar.set(0)

    def _create_status_row(self) -> None:
        """Create the status message row."""
        self.status_label = create_label(
            self,
            variant="secondary",
            text=""
        )
        self.status_label.grid(row=2, column=0, sticky="w", pady=(SPACING["xs"], 0))
        self.status_label.grid_remove()  # Hidden by default

    # ===== Public Methods =====

    def update_progress(self, current: int, total: int) -> None:
        """
        Update progress with current and total values.
        
        This method calculates the percentage and updates all display elements.
        
        Args:
            current: Current item number (0 to total)
            total: Total number of items
            
        Requirements: 6.1, 6.3
        """
        self._current = current
        self._total = total
        
        # Calculate progress
        if total > 0:
            self._progress = current / total
            self._state = ProgressState.DETERMINATE
        else:
            self._progress = 0.0
        
        # Stop indeterminate animation if running
        if self._state == ProgressState.INDETERMINATE:
            self.progress_bar.stop()
            self.progress_bar.configure(mode="determinate")
            self._state = ProgressState.DETERMINATE
        
        # Update progress bar
        self.progress_bar.set(self._progress)
        
        # Update percentage label
        if self._show_percentage:
            percent = int(self._progress * 100)
            self.percentage_label.configure(text=f"{percent}%")
        
        # Update count label
        if self._show_counts:
            self.count_label.configure(text=f"{current}/{total}")

    def set_indeterminate(self) -> None:
        """
        Set progress to indeterminate state.
        
        Use this when the operation has started but progress is not yet known.
        
        Requirements: 6.2
        """
        self._state = ProgressState.INDETERMINATE
        self._progress = 0.0
        
        # Configure for indeterminate mode
        self.progress_bar.configure(mode="indeterminate")
        self.progress_bar.start()
        
        # Update labels
        if self._show_percentage:
            self.percentage_label.configure(text="...")
        
        if self._show_counts:
            self.count_label.configure(text="准备中...")

    def set_determinate(self) -> None:
        """
        Set progress to determinate state.
        
        Call this when progress becomes known after indeterminate state.
        """
        if self._state == ProgressState.INDETERMINATE:
            self.progress_bar.stop()
            self.progress_bar.configure(mode="determinate")
            self._state = ProgressState.DETERMINATE

    def set_completed(self, success: bool = True, message: Optional[str] = None) -> None:
        """
        Set progress to completed state.
        
        Args:
            success: Whether the operation completed successfully
            message: Optional completion message
        """
        self._state = ProgressState.COMPLETED
        
        # Stop any animation
        if self.progress_bar.cget("mode") == "indeterminate":
            self.progress_bar.stop()
            self.progress_bar.configure(mode="determinate")
        
        # Set progress to 100% on success
        if success:
            self.progress_bar.set(1.0)
            if self._show_percentage:
                self.percentage_label.configure(text="100%")
        
        # Update progress bar color based on success
        theme = get_theme_config()
        if success:
            self.progress_bar.configure(progress_color=theme.colors["success"])
        else:
            self.progress_bar.configure(progress_color=theme.colors["error"])
        
        # Show status message
        if message:
            self.status_label.configure(text=message)
            self.status_label.grid()

    def reset(self) -> None:
        """Reset progress display to initial state."""
        self._state = ProgressState.IDLE
        self._current = 0
        self._total = 0
        self._progress = 0.0
        
        # Stop any animation
        if self.progress_bar.cget("mode") == "indeterminate":
            self.progress_bar.stop()
            self.progress_bar.configure(mode="determinate")
        
        # Reset progress bar
        theme = get_theme_config()
        self.progress_bar.configure(progress_color=theme.colors["primary"])
        self.progress_bar.set(0)
        
        # Reset labels
        if self._show_percentage:
            self.percentage_label.configure(text="0%")
        
        if self._show_counts:
            self.count_label.configure(text="")
        
        # Hide status
        self.status_label.grid_remove()

    def get_progress(self) -> float:
        """
        Get current progress value.
        
        Returns:
            Progress value between 0.0 and 1.0
        """
        return self._progress

    def get_counts(self) -> tuple:
        """
        Get current and total counts.
        
        Returns:
            Tuple of (current, total)
        """
        return (self._current, self._total)

    def get_state(self) -> ProgressState:
        """
        Get current progress state.
        
        Returns:
            Current ProgressState
        """
        return self._state

    def is_running(self) -> bool:
        """
        Check if progress is in a running state.
        
        Returns:
            True if indeterminate or determinate, False otherwise
        """
        return self._state in (ProgressState.INDETERMINATE, ProgressState.DETERMINATE)

    def configure(self, **kwargs) -> None:
        """
        Configure progress display properties.
        
        Supports:
        - progress_color: Color of the progress bar
        - fg_color: Background color of the progress bar
        - height: Height of the progress bar
        """
        progress_kwargs = {}
        for key in ["progress_color", "fg_color", "height", "corner_radius"]:
            if key in kwargs:
                progress_kwargs[key] = kwargs.pop(key)
        
        if progress_kwargs:
            self.progress_bar.configure(**progress_kwargs)
        
        super().configure(**kwargs)
