"""
Error State Module
UI error display utilities for showing inline errors, toast notifications, and error dialogs.

Requirements: 9.4
"""

import customtkinter as ctk
from typing import Optional, Callable, Any
from enum import Enum

from ..theme import (
    COLORS, FONTS, SPACING,
    get_theme_config, create_frame, create_label, create_button
)


class ErrorSeverity(Enum):
    """Error severity levels for visual styling."""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


class ErrorState:
    """
    Error state management and display utilities.
    
    Provides three methods for displaying errors:
    - show_inline_error: Display error message inline next to a widget
    - show_toast_error: Display temporary toast notification
    - show_dialog_error: Display modal error dialog
    
    Requirements: 9.4
    """
    
    # Track active inline errors for cleanup
    _inline_errors: dict[int, ctk.CTkLabel] = {}
    
    # Track active toasts for cleanup
    _active_toasts: list[ctk.CTkFrame] = []
    
    @staticmethod
    def show_inline_error(
        widget: ctk.CTkBaseClass,
        message: str,
        severity: ErrorSeverity = ErrorSeverity.ERROR,
        position: str = "below"
    ) -> ctk.CTkLabel:
        """
        Display an inline error message next to a widget.
        
        Args:
            widget: The widget to attach the error to
            message: Error message to display
            severity: Error severity for styling (INFO, WARNING, ERROR)
            position: Position relative to widget ("below", "right")
            
        Returns:
            The created error label (can be used to remove later)
            
        Requirements: 9.4
        """
        theme = get_theme_config()
        
        # Get color based on severity
        color_map = {
            ErrorSeverity.INFO: theme.colors["primary"],
            ErrorSeverity.WARNING: theme.colors["warning"],
            ErrorSeverity.ERROR: theme.colors["error"],
        }
        text_color = color_map.get(severity, theme.colors["error"])
        
        # Get icon based on severity
        icon_map = {
            ErrorSeverity.INFO: "ℹ️",
            ErrorSeverity.WARNING: "⚠️",
            ErrorSeverity.ERROR: "❌",
        }
        icon = icon_map.get(severity, "❌")
        
        # Remove existing inline error for this widget if any
        widget_id = id(widget)
        if widget_id in ErrorState._inline_errors:
            try:
                ErrorState._inline_errors[widget_id].destroy()
            except Exception:
                pass
            del ErrorState._inline_errors[widget_id]
        
        # Create error label
        parent = widget.master
        error_label = ctk.CTkLabel(
            parent,
            text=f"{icon} {message}",
            text_color=text_color,
            font=theme.fonts["body_small"],
            anchor="w"
        )
        
        # Position the error label
        try:
            widget_info = widget.grid_info()
            if widget_info:
                row = widget_info.get("row", 0)
                column = widget_info.get("column", 0)
                
                if position == "below":
                    error_label.grid(
                        row=row + 1,
                        column=column,
                        sticky="w",
                        padx=widget_info.get("padx", 0),
                        pady=(2, 0)
                    )
                elif position == "right":
                    error_label.grid(
                        row=row,
                        column=column + 1,
                        sticky="w",
                        padx=(SPACING["sm"], 0)
                    )
        except Exception:
            # Fallback: pack below
            error_label.pack(anchor="w", pady=(2, 0))
        
        # Track for cleanup
        ErrorState._inline_errors[widget_id] = error_label
        
        return error_label
    
    @staticmethod
    def clear_inline_error(widget: ctk.CTkBaseClass) -> None:
        """
        Clear inline error for a specific widget.
        
        Args:
            widget: The widget whose error should be cleared
        """
        widget_id = id(widget)
        if widget_id in ErrorState._inline_errors:
            try:
                ErrorState._inline_errors[widget_id].destroy()
            except Exception:
                pass
            del ErrorState._inline_errors[widget_id]
    
    @staticmethod
    def clear_all_inline_errors() -> None:
        """Clear all inline errors."""
        for error_label in ErrorState._inline_errors.values():
            try:
                error_label.destroy()
            except Exception:
                pass
        ErrorState._inline_errors.clear()


    @staticmethod
    def show_toast_error(
        parent: ctk.CTkBaseClass,
        message: str,
        severity: ErrorSeverity = ErrorSeverity.ERROR,
        duration: int = 3000,
        position: str = "bottom"
    ) -> ctk.CTkFrame:
        """
        Display a temporary toast notification.
        
        The toast will automatically disappear after the specified duration.
        
        Args:
            parent: Parent widget to attach toast to
            message: Message to display
            severity: Error severity for styling
            duration: Duration in milliseconds before auto-dismiss (0 = no auto-dismiss)
            position: Position on screen ("top", "bottom")
            
        Returns:
            The toast frame (can be used to dismiss early)
            
        Requirements: 9.4
        """
        theme = get_theme_config()
        
        # Get colors based on severity
        bg_color_map = {
            ErrorSeverity.INFO: theme.colors["primary_light"],
            ErrorSeverity.WARNING: theme.colors["warning_light"],
            ErrorSeverity.ERROR: theme.colors["error_light"],
        }
        text_color_map = {
            ErrorSeverity.INFO: theme.colors["primary"],
            ErrorSeverity.WARNING: "#B06000",  # Darker warning for readability
            ErrorSeverity.ERROR: theme.colors["error"],
        }
        icon_map = {
            ErrorSeverity.INFO: "ℹ️",
            ErrorSeverity.WARNING: "⚠️",
            ErrorSeverity.ERROR: "❌",
        }
        
        bg_color = bg_color_map.get(severity, theme.colors["error_light"])
        text_color = text_color_map.get(severity, theme.colors["error"])
        icon = icon_map.get(severity, "❌")
        
        # Find the root window for positioning
        root = parent.winfo_toplevel()
        
        # Create toast frame
        toast_frame = ctk.CTkFrame(
            root,
            fg_color=bg_color,
            corner_radius=theme.corner_radius["frame"],
            border_width=1,
            border_color=text_color
        )
        
        # Toast content
        content_frame = ctk.CTkFrame(toast_frame, fg_color="transparent")
        content_frame.pack(padx=SPACING["md"], pady=SPACING["sm"])
        
        # Icon and message
        toast_label = ctk.CTkLabel(
            content_frame,
            text=f"{icon} {message}",
            text_color=text_color,
            font=theme.fonts["body"],
            wraplength=400
        )
        toast_label.pack(side="left", padx=(0, SPACING["sm"]))
        
        # Close button
        close_btn = ctk.CTkButton(
            content_frame,
            text="✕",
            width=24,
            height=24,
            fg_color="transparent",
            hover_color=theme.colors["surface_tertiary"],
            text_color=text_color,
            font=theme.fonts["body_small"],
            command=lambda: ErrorState._dismiss_toast(toast_frame)
        )
        close_btn.pack(side="right")
        
        # Position the toast
        root.update_idletasks()
        toast_width = toast_frame.winfo_reqwidth()
        root_width = root.winfo_width()
        x_pos = (root_width - toast_width) // 2
        
        if position == "top":
            y_pos = SPACING["lg"]
        else:  # bottom
            root_height = root.winfo_height()
            toast_height = toast_frame.winfo_reqheight()
            y_pos = root_height - toast_height - SPACING["lg"] - 50  # Account for log panel
        
        toast_frame.place(x=x_pos, y=y_pos)
        
        # Track active toast
        ErrorState._active_toasts.append(toast_frame)
        
        # Auto-dismiss after duration
        if duration > 0:
            root.after(duration, lambda: ErrorState._dismiss_toast(toast_frame))
        
        return toast_frame
    
    @staticmethod
    def _dismiss_toast(toast_frame: ctk.CTkFrame) -> None:
        """
        Dismiss a toast notification.
        
        Args:
            toast_frame: The toast frame to dismiss
        """
        try:
            if toast_frame in ErrorState._active_toasts:
                ErrorState._active_toasts.remove(toast_frame)
            toast_frame.destroy()
        except Exception:
            pass
    
    @staticmethod
    def dismiss_all_toasts() -> None:
        """Dismiss all active toast notifications."""
        for toast in ErrorState._active_toasts[:]:  # Copy list to avoid modification during iteration
            try:
                toast.destroy()
            except Exception:
                pass
        ErrorState._active_toasts.clear()


    @staticmethod
    def show_dialog_error(
        parent: ctk.CTkBaseClass,
        title: str,
        message: str,
        severity: ErrorSeverity = ErrorSeverity.ERROR,
        details: Optional[str] = None,
        on_close: Optional[Callable[[], None]] = None
    ) -> "ErrorDialog":
        """
        Display a modal error dialog.
        
        Args:
            parent: Parent widget
            title: Dialog title
            message: Main error message
            severity: Error severity for styling
            details: Optional detailed error information (expandable)
            on_close: Optional callback when dialog is closed
            
        Returns:
            The ErrorDialog instance
            
        Requirements: 9.4
        """
        dialog = ErrorDialog(
            parent=parent,
            title=title,
            message=message,
            severity=severity,
            details=details,
            on_close=on_close
        )
        return dialog


class ErrorDialog(ctk.CTkToplevel):
    """
    Modal error dialog for displaying error messages.
    
    Features:
    - Severity-based styling (info, warning, error)
    - Optional expandable details section
    - Modal behavior
    
    Requirements: 9.4
    """
    
    def __init__(
        self,
        parent: ctk.CTkBaseClass,
        title: str = "错误",
        message: str = "发生了一个错误",
        severity: ErrorSeverity = ErrorSeverity.ERROR,
        details: Optional[str] = None,
        on_close: Optional[Callable[[], None]] = None
    ):
        """
        Initialize error dialog.
        
        Args:
            parent: Parent window
            title: Dialog title
            message: Main error message
            severity: Error severity for styling
            details: Optional detailed error information
            on_close: Callback when dialog is closed
        """
        super().__init__(parent)
        
        self._on_close = on_close
        self._details_expanded = False
        
        theme = get_theme_config()
        
        # Get colors based on severity
        icon_map = {
            ErrorSeverity.INFO: "ℹ️",
            ErrorSeverity.WARNING: "⚠️",
            ErrorSeverity.ERROR: "❌",
        }
        color_map = {
            ErrorSeverity.INFO: theme.colors["primary"],
            ErrorSeverity.WARNING: theme.colors["warning"],
            ErrorSeverity.ERROR: theme.colors["error"],
        }
        title_map = {
            ErrorSeverity.INFO: "提示",
            ErrorSeverity.WARNING: "警告",
            ErrorSeverity.ERROR: "错误",
        }
        
        icon = icon_map.get(severity, "❌")
        accent_color = color_map.get(severity, theme.colors["error"])
        default_title = title_map.get(severity, "错误")
        
        # Window configuration
        self.title(title or default_title)
        
        # Calculate dialog size based on content
        base_height = 180
        if details:
            base_height = 220
        
        self.geometry(f"450x{base_height}")
        self.resizable(False, False)
        
        # Center on parent
        self.transient(parent)
        self.grab_set()
        
        # Configure grid
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        
        # Main frame
        main_frame = ctk.CTkFrame(self, fg_color="transparent")
        main_frame.grid(row=0, column=0, sticky="nsew", padx=SPACING["lg"], pady=SPACING["lg"])
        main_frame.grid_columnconfigure(1, weight=1)
        
        # Icon
        icon_label = ctk.CTkLabel(
            main_frame,
            text=icon,
            font=("Segoe UI", 32),
            text_color=accent_color
        )
        icon_label.grid(row=0, column=0, rowspan=2, sticky="n", padx=(0, SPACING["md"]), pady=(0, SPACING["sm"]))
        
        # Title
        title_label = ctk.CTkLabel(
            main_frame,
            text=title or default_title,
            font=theme.fonts["heading_small"],
            text_color=theme.colors["text_primary"],
            anchor="w"
        )
        title_label.grid(row=0, column=1, sticky="w", pady=(0, SPACING["xs"]))
        
        # Message
        message_label = ctk.CTkLabel(
            main_frame,
            text=message,
            font=theme.fonts["body"],
            text_color=theme.colors["text_secondary"],
            wraplength=350,
            justify="left",
            anchor="w"
        )
        message_label.grid(row=1, column=1, sticky="nw", pady=(0, SPACING["md"]))
        
        # Details section (expandable)
        self._details_frame = None
        self._details_textbox = None
        
        if details:
            details_toggle = ctk.CTkButton(
                main_frame,
                text="▶ 显示详情",
                fg_color="transparent",
                hover_color=theme.colors["surface_secondary"],
                text_color=theme.colors["text_secondary"],
                font=theme.fonts["body_small"],
                anchor="w",
                command=self._toggle_details
            )
            details_toggle.grid(row=2, column=0, columnspan=2, sticky="w", pady=(0, SPACING["sm"]))
            self._details_toggle = details_toggle
            self._details_text = details
        
        # Button frame
        button_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        button_frame.grid(row=3, column=0, columnspan=2, sticky="e", pady=(SPACING["sm"], 0))
        
        # OK button
        ok_btn = ctk.CTkButton(
            button_frame,
            text="确定",
            width=80,
            fg_color=accent_color,
            hover_color=self._darken_color(accent_color),
            text_color="#FFFFFF",
            corner_radius=theme.corner_radius["button"],
            font=theme.fonts["label"],
            command=self._on_ok_click
        )
        ok_btn.grid(row=0, column=0)
        
        # Handle window close
        self.protocol("WM_DELETE_WINDOW", self._on_ok_click)
        
        # Focus on OK button
        ok_btn.focus_set()
    
    def _toggle_details(self) -> None:
        """Toggle the details section visibility."""
        theme = get_theme_config()
        
        if self._details_expanded:
            # Collapse details
            if self._details_frame:
                self._details_frame.destroy()
                self._details_frame = None
            self._details_toggle.configure(text="▶ 显示详情")
            self.geometry(f"450x220")
            self._details_expanded = False
        else:
            # Expand details
            self._details_frame = ctk.CTkFrame(self, fg_color="transparent")
            self._details_frame.grid(row=1, column=0, sticky="nsew", padx=SPACING["lg"], pady=(0, SPACING["md"]))
            
            self._details_textbox = ctk.CTkTextbox(
                self._details_frame,
                height=100,
                font=theme.fonts["monospace"],
                fg_color=theme.colors["surface_secondary"],
                text_color=theme.colors["text_secondary"],
                corner_radius=theme.corner_radius["entry"]
            )
            self._details_textbox.pack(fill="both", expand=True)
            self._details_textbox.insert("1.0", self._details_text)
            self._details_textbox.configure(state="disabled")
            
            self._details_toggle.configure(text="▼ 隐藏详情")
            self.geometry(f"450x350")
            self._details_expanded = True
    
    def _darken_color(self, hex_color: str) -> str:
        """
        Darken a hex color for hover state.
        
        Args:
            hex_color: Hex color string (e.g., "#4285F4")
            
        Returns:
            Darkened hex color
        """
        try:
            # Remove # prefix
            hex_color = hex_color.lstrip("#")
            
            # Parse RGB values
            r = int(hex_color[0:2], 16)
            g = int(hex_color[2:4], 16)
            b = int(hex_color[4:6], 16)
            
            # Darken by 15%
            factor = 0.85
            r = int(r * factor)
            g = int(g * factor)
            b = int(b * factor)
            
            return f"#{r:02x}{g:02x}{b:02x}"
        except Exception:
            return hex_color
    
    def _on_ok_click(self) -> None:
        """Handle OK button click."""
        if self._on_close:
            self._on_close()
        self.destroy()
