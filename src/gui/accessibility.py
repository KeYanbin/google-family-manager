"""
Accessibility Module
Keyboard navigation and semantic label support for UI components.

This module provides utilities for implementing accessibility features:
- Keyboard navigation with Tab order management
- Focus indicator styling
- Semantic labels for screen reader compatibility

Requirements: 10.1, 10.3, 10.4
"""

import customtkinter as ctk
from typing import List, Optional, Dict, Any, Callable
from .theme import get_theme_config, COLORS


# ===== Focus Indicator Styles =====

def get_focus_style() -> Dict[str, Any]:
    """
    Get focus indicator style configuration.
    
    Returns a style dict that can be applied to widgets when focused.
    
    Requirements: 10.3
    """
    theme = get_theme_config()
    return {
        "border_color": theme.colors["primary"],
        "border_width": 2,
    }


def get_unfocus_style() -> Dict[str, Any]:
    """
    Get unfocused style configuration.
    
    Returns a style dict to restore when widget loses focus.
    """
    theme = get_theme_config()
    return {
        "border_color": theme.colors["border"],
        "border_width": 1,
    }


# ===== Keyboard Navigation Manager =====

class KeyboardNavigationManager:
    """
    Manages keyboard navigation between major UI sections.
    
    Features:
    - Tab order management for major sections
    - Focus cycling with Tab/Shift+Tab
    - Visual focus indicators
    - Section skip navigation
    
    Requirements: 10.1, 10.3
    """
    
    def __init__(self, root: ctk.CTk):
        """
        Initialize keyboard navigation manager.
        
        Args:
            root: Root CTk window
        """
        self._root = root
        self._sections: List[ctk.CTkBaseClass] = []
        self._section_names: Dict[ctk.CTkBaseClass, str] = {}
        self._current_index = 0
        self._enabled = True
        
        # Bind global keyboard events
        self._bind_keyboard_events()
    
    def _bind_keyboard_events(self) -> None:
        """Bind keyboard navigation events to root window."""
        # Note: We use F6 for section navigation to avoid conflicts with
        # standard Tab behavior within widgets
        self._root.bind("<F6>", self._on_next_section)
        self._root.bind("<Shift-F6>", self._on_prev_section)
        
        # Also support Ctrl+Tab for section navigation
        self._root.bind("<Control-Tab>", self._on_next_section)
        self._root.bind("<Control-Shift-Tab>", self._on_prev_section)
    
    def register_section(
        self,
        widget: ctk.CTkBaseClass,
        name: str,
        focusable_child: Optional[ctk.CTkBaseClass] = None
    ) -> None:
        """
        Register a major UI section for keyboard navigation.
        
        Args:
            widget: The section widget (frame/panel)
            name: Accessible name for the section
            focusable_child: Optional specific child widget to focus
        """
        if widget not in self._sections:
            self._sections.append(widget)
            self._section_names[widget] = name
            
            # Store focusable child reference
            if focusable_child:
                widget._focusable_child = focusable_child
            
            # Bind focus events for visual indicators
            self._setup_focus_indicators(widget)
    
    def unregister_section(self, widget: ctk.CTkBaseClass) -> None:
        """
        Unregister a section from keyboard navigation.
        
        Args:
            widget: The section widget to remove
        """
        if widget in self._sections:
            self._sections.remove(widget)
            self._section_names.pop(widget, None)
    
    def _setup_focus_indicators(self, widget: ctk.CTkBaseClass) -> None:
        """
        Setup focus indicator bindings for a widget.
        
        Requirements: 10.3
        """
        def on_focus_in(event):
            self._apply_focus_style(widget)
        
        def on_focus_out(event):
            self._remove_focus_style(widget)
        
        widget.bind("<FocusIn>", on_focus_in, add="+")
        widget.bind("<FocusOut>", on_focus_out, add="+")
    
    def _apply_focus_style(self, widget: ctk.CTkBaseClass) -> None:
        """Apply focus indicator style to widget."""
        try:
            theme = get_theme_config()
            # Only apply to widgets that support border configuration
            if hasattr(widget, 'configure'):
                widget.configure(
                    border_color=theme.colors["primary"],
                    border_width=2
                )
        except Exception:
            # Widget may not support these properties
            pass
    
    def _remove_focus_style(self, widget: ctk.CTkBaseClass) -> None:
        """Remove focus indicator style from widget."""
        try:
            theme = get_theme_config()
            if hasattr(widget, 'configure'):
                widget.configure(
                    border_color=theme.colors["border"],
                    border_width=1
                )
        except Exception:
            pass
    
    def _on_next_section(self, event=None) -> str:
        """
        Navigate to next section.
        
        Requirements: 10.1
        """
        if not self._enabled or not self._sections:
            return "break"
        
        self._current_index = (self._current_index + 1) % len(self._sections)
        self._focus_current_section()
        return "break"
    
    def _on_prev_section(self, event=None) -> str:
        """
        Navigate to previous section.
        
        Requirements: 10.1
        """
        if not self._enabled or not self._sections:
            return "break"
        
        self._current_index = (self._current_index - 1) % len(self._sections)
        self._focus_current_section()
        return "break"
    
    def _focus_current_section(self) -> None:
        """Focus the current section."""
        if not self._sections:
            return
        
        section = self._sections[self._current_index]
        
        # Try to focus the designated focusable child first
        if hasattr(section, '_focusable_child') and section._focusable_child:
            try:
                section._focusable_child.focus_set()
                return
            except Exception:
                pass
        
        # Otherwise focus the section itself
        try:
            section.focus_set()
        except Exception:
            pass
    
    def focus_section(self, index: int) -> None:
        """
        Focus a specific section by index.
        
        Args:
            index: Section index (0-based)
        """
        if 0 <= index < len(self._sections):
            self._current_index = index
            self._focus_current_section()
    
    def focus_section_by_name(self, name: str) -> bool:
        """
        Focus a section by its accessible name.
        
        Args:
            name: Section name
            
        Returns:
            True if section was found and focused
        """
        for i, section in enumerate(self._sections):
            if self._section_names.get(section) == name:
                self._current_index = i
                self._focus_current_section()
                return True
        return False
    
    def set_enabled(self, enabled: bool) -> None:
        """Enable or disable keyboard navigation."""
        self._enabled = enabled
    
    def get_section_names(self) -> List[str]:
        """Get list of registered section names in order."""
        return [self._section_names.get(s, "") for s in self._sections]


# ===== Tab Order Setup =====

def setup_tab_order(widgets: List[ctk.CTkBaseClass]) -> None:
    """
    Setup Tab order for a list of widgets.
    
    Configures widgets so Tab key moves focus in the specified order.
    
    Args:
        widgets: List of widgets in desired Tab order
        
    Requirements: 10.1
    """
    for i, widget in enumerate(widgets):
        # Lift widget in stacking order to affect tab traversal
        widget.lift()
        
        # Bind Tab to move to next widget
        if i < len(widgets) - 1:
            next_widget = widgets[i + 1]
            widget.bind("<Tab>", lambda e, w=next_widget: _focus_widget(w))
        
        # Bind Shift+Tab to move to previous widget
        if i > 0:
            prev_widget = widgets[i - 1]
            widget.bind("<Shift-Tab>", lambda e, w=prev_widget: _focus_widget(w))


def _focus_widget(widget: ctk.CTkBaseClass) -> str:
    """Focus a widget and return 'break' to prevent default behavior."""
    try:
        widget.focus_set()
    except Exception:
        pass
    return "break"


# ===== Semantic Labels =====

def set_accessible_name(widget: ctk.CTkBaseClass, name: str) -> None:
    """
    Set accessible name for a widget.
    
    This sets a semantic label that can be used by screen readers
    and other assistive technologies.
    
    Args:
        widget: Widget to label
        name: Accessible name/description
        
    Requirements: 10.4
    """
    # Store accessible name as widget attribute
    widget._accessible_name = name
    
    # For Tkinter widgets, we can use the -takefocus option
    # and set a custom attribute for screen reader tools
    try:
        # Set widget name for identification
        if hasattr(widget, '_name'):
            widget._name = name
    except Exception:
        pass


def get_accessible_name(widget: ctk.CTkBaseClass) -> Optional[str]:
    """
    Get accessible name for a widget.
    
    Args:
        widget: Widget to query
        
    Returns:
        Accessible name or None if not set
    """
    return getattr(widget, '_accessible_name', None)


def set_accessible_description(widget: ctk.CTkBaseClass, description: str) -> None:
    """
    Set accessible description for a widget.
    
    Provides additional context beyond the accessible name.
    
    Args:
        widget: Widget to describe
        description: Detailed description
        
    Requirements: 10.4
    """
    widget._accessible_description = description


def get_accessible_description(widget: ctk.CTkBaseClass) -> Optional[str]:
    """
    Get accessible description for a widget.
    
    Args:
        widget: Widget to query
        
    Returns:
        Accessible description or None if not set
    """
    return getattr(widget, '_accessible_description', None)


# ===== Focus Indicator Mixin =====

class FocusIndicatorMixin:
    """
    Mixin class to add focus indicator support to widgets.
    
    Add this mixin to custom widget classes to automatically
    show/hide focus indicators.
    
    Requirements: 10.3
    """
    
    def setup_focus_indicator(self) -> None:
        """Setup focus indicator bindings."""
        self.bind("<FocusIn>", self._on_focus_in, add="+")
        self.bind("<FocusOut>", self._on_focus_out, add="+")
        self._has_focus = False
    
    def _on_focus_in(self, event=None) -> None:
        """Handle focus in event."""
        self._has_focus = True
        self._show_focus_indicator()
    
    def _on_focus_out(self, event=None) -> None:
        """Handle focus out event."""
        self._has_focus = False
        self._hide_focus_indicator()
    
    def _show_focus_indicator(self) -> None:
        """Show focus indicator - override in subclass."""
        try:
            theme = get_theme_config()
            self.configure(
                border_color=theme.colors["primary"],
                border_width=2
            )
        except Exception:
            pass
    
    def _hide_focus_indicator(self) -> None:
        """Hide focus indicator - override in subclass."""
        try:
            theme = get_theme_config()
            self.configure(
                border_color=theme.colors["border"],
                border_width=1
            )
        except Exception:
            pass
    
    def has_focus(self) -> bool:
        """Check if widget currently has focus."""
        return getattr(self, '_has_focus', False)


# ===== Utility Functions =====

def make_focusable(widget: ctk.CTkBaseClass) -> None:
    """
    Make a widget focusable via keyboard.
    
    Args:
        widget: Widget to make focusable
    """
    try:
        # Enable focus for the widget
        widget.configure(takefocus=True)
    except Exception:
        pass


def make_unfocusable(widget: ctk.CTkBaseClass) -> None:
    """
    Remove a widget from keyboard focus order.
    
    Args:
        widget: Widget to exclude from focus
    """
    try:
        widget.configure(takefocus=False)
    except Exception:
        pass


def announce_to_screen_reader(widget: ctk.CTkBaseClass, message: str) -> None:
    """
    Announce a message to screen readers.
    
    Note: This is a placeholder for future screen reader integration.
    Currently stores the message as an attribute.
    
    Args:
        widget: Context widget
        message: Message to announce
    """
    # Store for potential screen reader integration
    widget._last_announcement = message
