"""
Theme Configuration Module
Google Material Design inspired theme for CustomTkinter
"""

import customtkinter as ctk
from typing import Dict, Any, Tuple, Optional
from dataclasses import dataclass, field


# ===== ThemeConfig Class =====

@dataclass
class ThemeConfig:
    """
    Centralized theme configuration class.
    Defines colors, fonts, spacing, and corner radius following Material Design principles.
    
    Requirements: 5.1, 5.2
    """
    
    # Color palette (Google Material Design)
    colors: Dict[str, str] = field(default_factory=lambda: {
        # Primary colors
        "primary": "#4285F4",           # Google Blue
        "primary_hover": "#3367D6",
        "primary_light": "#E8F0FE",

        # Status colors
        "success": "#34A853",           # Google Green
        "success_light": "#E6F4EA",
        "warning": "#FBBC05",           # Google Yellow
        "warning_light": "#FEF7E0",
        "error": "#EA4335",             # Google Red
        "error_light": "#FCE8E6",

        # Background colors - Light mode
        "surface": "#FFFFFF",
        "surface_secondary": "#F8F9FA",
        "surface_tertiary": "#F1F3F4",
        "border": "#DADCE0",

        # Background colors - Dark mode
        "surface_dark": "#202124",
        "surface_secondary_dark": "#292A2D",
        "surface_tertiary_dark": "#3C4043",
        "border_dark": "#5F6368",

        # Text colors
        "text_primary": "#202124",
        "text_secondary": "#5F6368",
        "text_disabled": "#9AA0A6",
        "text_primary_dark": "#E8EAED",
        "text_secondary_dark": "#9AA0A6",

        # Special colors
        "transparent": "transparent",
    })
    
    # Font configuration: (family, size, weight)
    fonts: Dict[str, Tuple[str, int, ...]] = field(default_factory=lambda: {
        "heading_large": ("Segoe UI", 24, "bold"),
        "heading_medium": ("Segoe UI", 18, "bold"),
        "heading_small": ("Segoe UI", 14, "bold"),
        "body": ("Segoe UI", 13),
        "body_small": ("Segoe UI", 11),
        "label": ("Segoe UI", 12),
        "monospace": ("Consolas", 12),
    })
    
    # Spacing values in pixels
    spacing: Dict[str, int] = field(default_factory=lambda: {
        "xs": 4,
        "sm": 8,
        "md": 16,
        "lg": 24,
        "xl": 32,
    })
    
    # Corner radius values in pixels
    corner_radius: Dict[str, int] = field(default_factory=lambda: {
        "button": 20,           # Pill-shaped buttons
        "button_small": 12,
        "entry": 10,
        "frame": 12,
        "card": 16,
    })
    
    def get_color(self, name: str) -> str:
        """Get a color value by name."""
        return self.colors.get(name, self.colors["text_primary"])
    
    def get_font(self, name: str) -> Tuple[str, int, ...]:
        """Get a font configuration by name."""
        return self.fonts.get(name, self.fonts["body"])
    
    def get_spacing(self, name: str) -> int:
        """Get a spacing value by name."""
        return self.spacing.get(name, self.spacing["md"])
    
    def get_corner_radius(self, name: str) -> int:
        """Get a corner radius value by name."""
        return self.corner_radius.get(name, self.corner_radius["frame"])


# Global theme instance
_theme_config: Optional[ThemeConfig] = None


def get_theme_config() -> ThemeConfig:
    """Get the global theme configuration instance."""
    global _theme_config
    if _theme_config is None:
        _theme_config = ThemeConfig()
    return _theme_config


def set_theme_config(config: ThemeConfig) -> None:
    """Set a custom theme configuration."""
    global _theme_config
    _theme_config = config


# ===== Legacy Constants (for backward compatibility) =====

# These reference the default ThemeConfig values for backward compatibility
COLORS = ThemeConfig().colors
CORNER_RADIUS = ThemeConfig().corner_radius
FONTS = ThemeConfig().fonts
SPACING = ThemeConfig().spacing


# ===== Widget Styles =====

def get_button_style(variant: str = "primary") -> Dict[str, Any]:
    """
    Get button style configuration

    Args:
        variant: Button variant (primary, secondary, danger, text)

    Returns:
        Dict of style parameters for CTkButton
    """
    styles = {
        "primary": {
            "fg_color": COLORS["primary"],
            "hover_color": COLORS["primary_hover"],
            "text_color": "#FFFFFF",
            "corner_radius": CORNER_RADIUS["button"],
            "font": FONTS["label"],
        },
        "secondary": {
            "fg_color": COLORS["surface_secondary"],
            "hover_color": COLORS["surface_tertiary"],
            "text_color": COLORS["text_primary"],
            "border_width": 1,
            "border_color": COLORS["border"],
            "corner_radius": CORNER_RADIUS["button"],
            "font": FONTS["label"],
        },
        "danger": {
            "fg_color": COLORS["error"],
            "hover_color": "#C5221F",
            "text_color": "#FFFFFF",
            "corner_radius": CORNER_RADIUS["button"],
            "font": FONTS["label"],
        },
        "success": {
            "fg_color": COLORS["success"],
            "hover_color": "#2D9249",
            "text_color": "#FFFFFF",
            "corner_radius": CORNER_RADIUS["button"],
            "font": FONTS["label"],
        },
        "text": {
            "fg_color": "transparent",
            "hover_color": COLORS["primary_light"],
            "text_color": COLORS["primary"],
            "corner_radius": CORNER_RADIUS["button_small"],
            "font": FONTS["label"],
        },
    }
    return styles.get(variant, styles["primary"])


def get_entry_style() -> Dict[str, Any]:
    """Get entry field style configuration"""
    return {
        "corner_radius": CORNER_RADIUS["entry"],
        "border_width": 1,
        "border_color": COLORS["border"],
        "fg_color": COLORS["surface"],
        "text_color": COLORS["text_primary"],
        "placeholder_text_color": COLORS["text_disabled"],
        "font": FONTS["body"],
    }


def get_textbox_style() -> Dict[str, Any]:
    """Get textbox style configuration"""
    return {
        "corner_radius": CORNER_RADIUS["entry"],
        "border_width": 1,
        "border_color": COLORS["border"],
        "fg_color": COLORS["surface"],
        "text_color": COLORS["text_primary"],
        "font": FONTS["monospace"],
    }


def get_frame_style(variant: str = "default") -> Dict[str, Any]:
    """
    Get frame style configuration

    Args:
        variant: Frame variant (default, card, section)

    Returns:
        Dict of style parameters for CTkFrame
    """
    styles = {
        "default": {
            "corner_radius": 0,
            "fg_color": "transparent",
        },
        "card": {
            "corner_radius": CORNER_RADIUS["card"],
            "fg_color": COLORS["surface"],
            "border_width": 1,
            "border_color": COLORS["border"],
        },
        "section": {
            "corner_radius": CORNER_RADIUS["frame"],
            "fg_color": COLORS["surface_secondary"],
        },
    }
    return styles.get(variant, styles["default"])


def get_label_style(variant: str = "default") -> Dict[str, Any]:
    """
    Get label style configuration

    Args:
        variant: Label variant (default, heading, secondary, success, error)

    Returns:
        Dict of style parameters for CTkLabel
    """
    styles = {
        "default": {
            "text_color": COLORS["text_primary"],
            "font": FONTS["body"],
        },
        "heading": {
            "text_color": COLORS["text_primary"],
            "font": FONTS["heading_medium"],
        },
        "secondary": {
            "text_color": COLORS["text_secondary"],
            "font": FONTS["body_small"],
        },
        "success": {
            "text_color": COLORS["success"],
            "font": FONTS["body"],
        },
        "error": {
            "text_color": COLORS["error"],
            "font": FONTS["body"],
        },
        "warning": {
            "text_color": COLORS["warning"],
            "font": FONTS["body"],
        },
    }
    return styles.get(variant, styles["default"])


def get_switch_style() -> Dict[str, Any]:
    """Get switch style configuration"""
    return {
        "progress_color": COLORS["primary"],
        "button_color": COLORS["surface"],
        "button_hover_color": COLORS["surface_secondary"],
        "fg_color": COLORS["border"],
        "font": FONTS["label"],
    }


def get_progressbar_style() -> Dict[str, Any]:
    """Get progress bar style configuration"""
    return {
        "corner_radius": 4,
        "height": 8,
        "fg_color": COLORS["surface_tertiary"],
        "progress_color": COLORS["primary"],
    }


# ===== Component Factory Functions =====
# Requirements: 8.1, 8.2

def create_button(
    parent: Any,
    variant: str = "primary",
    **kwargs
) -> ctk.CTkButton:
    """
    Factory function: Create a styled button.
    
    Args:
        parent: Parent widget
        variant: Button variant (primary, secondary, danger, success, text)
        **kwargs: Additional arguments passed to CTkButton
        
    Returns:
        Styled CTkButton instance
        
    Requirements: 8.1, 8.2
    """
    theme = get_theme_config()
    
    # Get base style for variant
    variant_styles = {
        "primary": {
            "fg_color": theme.colors["primary"],
            "hover_color": theme.colors["primary_hover"],
            "text_color": "#FFFFFF",
            "corner_radius": theme.corner_radius["button"],
            "font": theme.fonts["label"],
        },
        "secondary": {
            "fg_color": theme.colors["surface_secondary"],
            "hover_color": theme.colors["surface_tertiary"],
            "text_color": theme.colors["text_primary"],
            "border_width": 1,
            "border_color": theme.colors["border"],
            "corner_radius": theme.corner_radius["button"],
            "font": theme.fonts["label"],
        },
        "danger": {
            "fg_color": theme.colors["error"],
            "hover_color": "#C5221F",
            "text_color": "#FFFFFF",
            "corner_radius": theme.corner_radius["button"],
            "font": theme.fonts["label"],
        },
        "success": {
            "fg_color": theme.colors["success"],
            "hover_color": "#2D9249",
            "text_color": "#FFFFFF",
            "corner_radius": theme.corner_radius["button"],
            "font": theme.fonts["label"],
        },
        "text": {
            "fg_color": "transparent",
            "hover_color": theme.colors["primary_light"],
            "text_color": theme.colors["primary"],
            "corner_radius": theme.corner_radius["button_small"],
            "font": theme.fonts["label"],
        },
    }
    
    style = variant_styles.get(variant, variant_styles["primary"]).copy()
    # Override with any provided kwargs
    style.update(kwargs)
    
    return ctk.CTkButton(parent, **style)


def create_entry(
    parent: Any,
    **kwargs
) -> ctk.CTkEntry:
    """
    Factory function: Create a styled entry field.
    
    Args:
        parent: Parent widget
        **kwargs: Additional arguments passed to CTkEntry
        
    Returns:
        Styled CTkEntry instance
        
    Requirements: 8.1, 8.2
    """
    theme = get_theme_config()
    
    style = {
        "corner_radius": theme.corner_radius["entry"],
        "border_width": 1,
        "border_color": theme.colors["border"],
        "fg_color": theme.colors["surface"],
        "text_color": theme.colors["text_primary"],
        "placeholder_text_color": theme.colors["text_disabled"],
        "font": theme.fonts["body"],
    }
    # Override with any provided kwargs
    style.update(kwargs)
    
    return ctk.CTkEntry(parent, **style)


def create_frame(
    parent: Any,
    variant: str = "default",
    **kwargs
) -> ctk.CTkFrame:
    """
    Factory function: Create a styled frame.
    
    Args:
        parent: Parent widget
        variant: Frame variant (default, card, section)
        **kwargs: Additional arguments passed to CTkFrame
        
    Returns:
        Styled CTkFrame instance
        
    Requirements: 8.1, 8.2
    """
    theme = get_theme_config()
    
    variant_styles = {
        "default": {
            "corner_radius": 0,
            "fg_color": "transparent",
        },
        "card": {
            "corner_radius": theme.corner_radius["card"],
            "fg_color": theme.colors["surface"],
            "border_width": 1,
            "border_color": theme.colors["border"],
        },
        "section": {
            "corner_radius": theme.corner_radius["frame"],
            "fg_color": theme.colors["surface_secondary"],
        },
    }
    
    style = variant_styles.get(variant, variant_styles["default"]).copy()
    # Override with any provided kwargs
    style.update(kwargs)
    
    return ctk.CTkFrame(parent, **style)


def create_label(
    parent: Any,
    variant: str = "default",
    **kwargs
) -> ctk.CTkLabel:
    """
    Factory function: Create a styled label.
    
    Args:
        parent: Parent widget
        variant: Label variant (default, heading, secondary, success, error, warning)
        **kwargs: Additional arguments passed to CTkLabel
        
    Returns:
        Styled CTkLabel instance
        
    Requirements: 8.1, 8.2
    """
    theme = get_theme_config()
    
    variant_styles = {
        "default": {
            "text_color": theme.colors["text_primary"],
            "font": theme.fonts["body"],
        },
        "heading": {
            "text_color": theme.colors["text_primary"],
            "font": theme.fonts["heading_medium"],
        },
        "heading_large": {
            "text_color": theme.colors["text_primary"],
            "font": theme.fonts["heading_large"],
        },
        "heading_small": {
            "text_color": theme.colors["text_primary"],
            "font": theme.fonts["heading_small"],
        },
        "secondary": {
            "text_color": theme.colors["text_secondary"],
            "font": theme.fonts["body_small"],
        },
        "success": {
            "text_color": theme.colors["success"],
            "font": theme.fonts["body"],
        },
        "error": {
            "text_color": theme.colors["error"],
            "font": theme.fonts["body"],
        },
        "warning": {
            "text_color": theme.colors["warning"],
            "font": theme.fonts["body"],
        },
    }
    
    style = variant_styles.get(variant, variant_styles["default"]).copy()
    # Override with any provided kwargs
    style.update(kwargs)
    
    return ctk.CTkLabel(parent, **style)


def create_textbox(
    parent: Any,
    **kwargs
) -> ctk.CTkTextbox:
    """
    Factory function: Create a styled textbox.
    
    Args:
        parent: Parent widget
        **kwargs: Additional arguments passed to CTkTextbox
        
    Returns:
        Styled CTkTextbox instance
        
    Requirements: 8.1, 8.2
    """
    theme = get_theme_config()
    
    style = {
        "corner_radius": theme.corner_radius["entry"],
        "border_width": 1,
        "border_color": theme.colors["border"],
        "fg_color": theme.colors["surface"],
        "text_color": theme.colors["text_primary"],
        "font": theme.fonts["monospace"],
    }
    # Override with any provided kwargs
    style.update(kwargs)
    
    return ctk.CTkTextbox(parent, **style)


def create_progressbar(
    parent: Any,
    **kwargs
) -> ctk.CTkProgressBar:
    """
    Factory function: Create a styled progress bar.
    
    Args:
        parent: Parent widget
        **kwargs: Additional arguments passed to CTkProgressBar
        
    Returns:
        Styled CTkProgressBar instance
        
    Requirements: 8.1, 8.2
    """
    theme = get_theme_config()
    
    style = {
        "corner_radius": 4,
        "height": 8,
        "fg_color": theme.colors["surface_tertiary"],
        "progress_color": theme.colors["primary"],
    }
    # Override with any provided kwargs
    style.update(kwargs)
    
    return ctk.CTkProgressBar(parent, **style)


# ===== Theme Setup =====

def setup_theme(mode: str = "light") -> None:
    """
    Configure CustomTkinter theme

    Args:
        mode: Theme mode ("light", "dark", or "system")
    """
    # Set appearance mode
    ctk.set_appearance_mode(mode)

    # Set default color theme
    ctk.set_default_color_theme("blue")


def apply_dpi_scaling(scale: float = 1.0) -> None:
    """
    Apply DPI scaling for high-resolution displays

    Args:
        scale: Scale factor (1.0 = 100%)
    """
    ctk.set_widget_scaling(scale)
    ctk.set_window_scaling(scale)


# ===== Utility Functions =====

def get_status_color(status: str) -> str:
    """
    Get color for a status indicator

    Args:
        status: Status type (success, warning, error, pending, processing)

    Returns:
        Color hex code
    """
    status_colors = {
        "success": COLORS["success"],
        "warning": COLORS["warning"],
        "error": COLORS["error"],
        "pending": COLORS["text_secondary"],
        "processing": COLORS["primary"],
        "connected": COLORS["success"],
        "disconnected": COLORS["error"],
    }
    return status_colors.get(status, COLORS["text_secondary"])


def get_status_icon(status: str) -> str:
    """
    Get icon/emoji for a status

    Args:
        status: Status type

    Returns:
        Status icon string
    """
    status_icons = {
        "success": "✅",
        "warning": "⚠️",
        "error": "❌",
        "pending": "⏳",
        "processing": "🔄",
        "connected": "●",
        "disconnected": "○",
        "already_member": "👥",
        "already_invited": "📨",
    }
    return status_icons.get(status, "•")
