"""
Custom Progress Bar Widget
Enhanced progress bar with percentage display
"""

import customtkinter as ctk
from typing import Optional

from ..theme import COLORS, FONTS, SPACING, get_progressbar_style


class CustomProgressBar(ctk.CTkFrame):
    """
    Enhanced progress bar with percentage label

    Features:
    - Progress bar with percentage text
    - Optional status text
    - Smooth animation support
    """

    def __init__(
        self,
        parent,
        height: int = 24,
        show_percentage: bool = True,
        **kwargs
    ):
        """
        Initialize custom progress bar

        Args:
            parent: Parent widget
            height: Total height including label
            show_percentage: Whether to show percentage label
            **kwargs: Additional frame arguments
        """
        super().__init__(parent, fg_color="transparent", **kwargs)

        self._progress = 0.0
        self._show_percentage = show_percentage

        # Configure grid
        self.grid_columnconfigure(0, weight=1)

        # Progress bar
        self.progress_bar = ctk.CTkProgressBar(
            self,
            **get_progressbar_style()
        )
        self.progress_bar.grid(row=0, column=0, sticky="ew")
        self.progress_bar.set(0)

        # Percentage label
        if show_percentage:
            self.percentage_label = ctk.CTkLabel(
                self,
                text="0%",
                font=FONTS["body_small"],
                text_color=COLORS["text_secondary"]
            )
            self.percentage_label.grid(row=0, column=1, padx=(SPACING["sm"], 0))

    def set(self, value: float) -> None:
        """
        Set progress value

        Args:
            value: Progress value between 0.0 and 1.0
        """
        self._progress = max(0.0, min(1.0, value))
        self.progress_bar.set(self._progress)

        if self._show_percentage:
            percent = int(self._progress * 100)
            self.percentage_label.configure(text=f"{percent}%")

    def get(self) -> float:
        """Get current progress value"""
        return self._progress

    def set_determinate(self) -> None:
        """Set to determinate mode"""
        self.progress_bar.configure(mode="determinate")

    def set_indeterminate(self) -> None:
        """Set to indeterminate mode (loading animation)"""
        self.progress_bar.configure(mode="indeterminate")
        self.progress_bar.start()

    def stop_indeterminate(self) -> None:
        """Stop indeterminate animation"""
        self.progress_bar.stop()
        self.progress_bar.configure(mode="determinate")

    def reset(self) -> None:
        """Reset progress to zero"""
        self.set(0)

    def configure(self, **kwargs) -> None:
        """Configure progress bar properties"""
        progress_kwargs = {}
        for key in ["progress_color", "fg_color", "height", "corner_radius"]:
            if key in kwargs:
                progress_kwargs[key] = kwargs.pop(key)

        if progress_kwargs:
            self.progress_bar.configure(**progress_kwargs)

        super().configure(**kwargs)
