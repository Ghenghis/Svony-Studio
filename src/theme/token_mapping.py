"""
Svony Studio - Token to CSS Variable Mapping
Single source of truth for theme token → CSS variable mapping.

This is the ONLY file that should define the relationship between
theme tokens and CSS variables (or tkinter style equivalents).
"""
from typing import Dict, Any, Optional
import json

# =============================================================================
# TOKEN → CSS VARIABLE MAPPING (Single Source of Truth)
# =============================================================================

TOKEN_TO_CSS: Dict[str, str] = {
    # Backgrounds
    "app.bg": "--bg-app",
    "panel.bg": "--bg-panel",
    "panel.bg2": "--bg-panel2",
    "card.bg": "--bg-card",
    "input.bg": "--bg-input",
    "input.border": "--input-border",
    "divider": "--divider",
    
    # Text
    "text.primary": "--text-primary",
    "text.secondary": "--text-secondary",
    "text.muted": "--text-muted",
    "text.inverted": "--text-inverted",
    "text.accent": "--text-accent",
    "text.disabled": "--text-disabled",
    
    # Buttons
    "button.bg": "--button-bg",
    "button.bgHover": "--button-bg-hover",
    "button.bgActive": "--button-bg-active",
    "button.border": "--button-border",
    "button.text": "--button-text",
    "button.textDisabled": "--button-text-disabled",
    
    # Menus
    "menu.bg": "--menu-bg",
    "menu.text": "--menu-text",
    "menu.textHover": "--menu-text-hover",
    "menu.textActive": "--menu-text-active",
    
    # Toolbar
    "toolbar.bg": "--toolbar-bg",
    "toolbar.icon": "--toolbar-icon",
    
    # Accents
    "accent.primary": "--accent-primary",
    "accent.secondary": "--accent-secondary",
    "accent.glow": "--accent-glow",
    "accent.border": "--accent-border",
    
    # Status
    "status.success": "--status-success",
    "status.warn": "--status-warn",
    "status.error": "--status-error",
    "status.info": "--status-info",
    
    # Focus/Selection
    "focus.ring": "--focus-ring",
    "selection.bg": "--selection-bg",
    "selection.text": "--selection-text",
    
    # Fonts
    "font.uiFamily": "--font-ui",
    "font.monoFamily": "--font-mono",
    "font.sizeScale": "--font-size-scale",
    "font.weightNormal": "--font-weight-normal",
    "font.weightBold": "--font-weight-bold",
}

# Reverse mapping: CSS variable → token
CSS_TO_TOKEN: Dict[str, str] = {v: k for k, v in TOKEN_TO_CSS.items()}


# =============================================================================
# TKINTER/CUSTOMTKINTER STYLE MAPPING
# =============================================================================

def get_ctk_colors(tokens: Dict[str, Any]) -> Dict[str, Any]:
    """
    Convert theme tokens to CustomTkinter color configuration.
    Returns a dict suitable for CTk widget configuration.
    """
    return {
        # Frame/Panel colors
        "fg_color": tokens.get("panel.bg", "#121212"),
        "bg_color": tokens.get("app.bg", "#0a0a0a"),
        
        # Button colors
        "button_color": tokens.get("button.bg", "#1a1a1a"),
        "button_hover_color": tokens.get("button.bgHover", "#252525"),
        "button_text_color": tokens.get("button.text", "#e0e0e0"),
        
        # Entry/Input colors
        "entry_fg_color": tokens.get("input.bg", "#0d0d0d"),
        "entry_border_color": tokens.get("input.border", "#2a2a2a"),
        "entry_text_color": tokens.get("text.primary", "#e0e0e0"),
        
        # Text colors
        "text_color": tokens.get("text.primary", "#e0e0e0"),
        "text_color_disabled": tokens.get("text.disabled", "#4a4a4a"),
        
        # Accent/Progress colors
        "progress_color": tokens.get("accent.primary", "#00ff88"),
        "switch_progress_color": tokens.get("accent.primary", "#00ff88"),
        
        # Scrollbar
        "scrollbar_button_color": tokens.get("button.bg", "#1a1a1a"),
        "scrollbar_button_hover_color": tokens.get("button.bgHover", "#252525"),
    }


def get_ttk_style_map(tokens: Dict[str, Any]) -> Dict[str, Dict]:
    """
    Convert theme tokens to ttk style configuration.
    Returns a dict of style names → style configurations.
    """
    return {
        "TFrame": {
            "configure": {
                "background": tokens.get("panel.bg", "#121212"),
            }
        },
        "TLabel": {
            "configure": {
                "background": tokens.get("panel.bg", "#121212"),
                "foreground": tokens.get("text.primary", "#e0e0e0"),
            }
        },
        "TButton": {
            "configure": {
                "background": tokens.get("button.bg", "#1a1a1a"),
                "foreground": tokens.get("button.text", "#e0e0e0"),
            },
            "map": {
                "background": [
                    ("active", tokens.get("button.bgActive", "#303030")),
                    ("disabled", tokens.get("button.bg", "#1a1a1a")),
                ],
                "foreground": [
                    ("disabled", tokens.get("button.textDisabled", "#4a4a4a")),
                ],
            }
        },
        "TEntry": {
            "configure": {
                "fieldbackground": tokens.get("input.bg", "#0d0d0d"),
                "foreground": tokens.get("text.primary", "#e0e0e0"),
                "bordercolor": tokens.get("input.border", "#2a2a2a"),
            }
        },
        "Treeview": {
            "configure": {
                "background": tokens.get("panel.bg", "#121212"),
                "foreground": tokens.get("text.primary", "#e0e0e0"),
                "fieldbackground": tokens.get("panel.bg", "#121212"),
            },
            "map": {
                "background": [
                    ("selected", tokens.get("selection.bg", "#00ff8833")),
                ],
                "foreground": [
                    ("selected", tokens.get("selection.text", "#ffffff")),
                ],
            }
        },
        "TNotebook": {
            "configure": {
                "background": tokens.get("panel.bg", "#121212"),
            }
        },
        "TNotebook.Tab": {
            "configure": {
                "background": tokens.get("panel.bg2", "#1a1a1a"),
                "foreground": tokens.get("text.secondary", "#a0a0a0"),
            },
            "map": {
                "background": [
                    ("selected", tokens.get("panel.bg", "#121212")),
                ],
                "foreground": [
                    ("selected", tokens.get("text.primary", "#e0e0e0")),
                ],
            }
        },
        "TScrollbar": {
            "configure": {
                "background": tokens.get("panel.bg", "#121212"),
                "troughcolor": tokens.get("app.bg", "#0a0a0a"),
            }
        },
        "TMenubutton": {
            "configure": {
                "background": tokens.get("menu.bg", "#141414"),
                "foreground": tokens.get("menu.text", "#c0c0c0"),
            }
        },
    }


# =============================================================================
# CSS GENERATION (For web-based UIs or documentation)
# =============================================================================

def get_css_variables(tokens: Dict[str, Any], selector: str = ":root") -> str:
    """
    Generate CSS variable declarations from theme tokens.
    
    Args:
        tokens: Theme token dictionary
        selector: CSS selector (default :root)
    
    Returns:
        CSS string with variable declarations
    """
    lines = [f"{selector} {{"]
    
    for token, value in tokens.items():
        if token in TOKEN_TO_CSS:
            css_var = TOKEN_TO_CSS[token]
            lines.append(f"  {css_var}: {value};")
    
    lines.append("}")
    return "\n".join(lines)


def generate_css_file(themes: Dict[str, Dict], output_path: str) -> None:
    """
    Generate a complete CSS file with all theme variables.
    
    Args:
        themes: Dict of theme_id → theme dict
        output_path: Path to write CSS file
    """
    css_parts = []
    
    # Root defaults (Borg theme)
    if "borg" in themes:
        css_parts.append("/* Borg Theme (Default) */")
        css_parts.append(get_css_variables(themes["borg"].get("tokens", {}), ":root"))
        css_parts.append("")
    
    # Theme-specific overrides
    for theme_id, theme in themes.items():
        css_parts.append(f"/* {theme.get('name', theme_id)} Theme */")
        css_parts.append(get_css_variables(
            theme.get("tokens", {}),
            f'[data-theme="{theme_id}"]'
        ))
        css_parts.append("")
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write("\n".join(css_parts))


def apply_theme_to_root(root_widget, tokens: Dict[str, Any]) -> None:
    """
    Apply theme tokens to a tkinter/customtkinter root widget.
    
    Args:
        root_widget: The root Tk or CTk window
        tokens: Theme token dictionary
    """
    import tkinter as tk
    from tkinter import ttk
    
    # Configure root window background
    root_widget.configure(bg=tokens.get("app.bg", "#0a0a0a"))
    
    # Apply ttk styles
    style = ttk.Style()
    style_map = get_ttk_style_map(tokens)
    
    for style_name, config in style_map.items():
        if "configure" in config:
            style.configure(style_name, **config["configure"])
        if "map" in config:
            style.map(style_name, **config["map"])


# =============================================================================
# THEME VARIABLE RESOLVER
# =============================================================================

class ThemeResolver:
    """
    Resolves theme tokens to actual values.
    Provides a single interface for UI components to get themed values.
    """
    
    def __init__(self, tokens: Optional[Dict[str, Any]] = None):
        self._tokens = tokens or {}
        self._cache = {}
    
    def set_tokens(self, tokens: Dict[str, Any]) -> None:
        """Update the token dictionary."""
        self._tokens = tokens
        self._cache.clear()
    
    def get(self, token: str, default: Any = None) -> Any:
        """Get a token value."""
        return self._tokens.get(token, default)
    
    def color(self, token: str) -> str:
        """Get a color token value."""
        return self._tokens.get(token, "#ff00ff")  # Magenta for missing
    
    def font(self, token: str) -> str:
        """Get a font token value."""
        return self._tokens.get(token, "sans-serif")
    
    def get_ctk_button_colors(self) -> tuple:
        """Get CustomTkinter button color tuple (normal, hover)."""
        return (
            self.color("button.bg"),
            self.color("button.bgHover")
        )
    
    def get_ctk_entry_colors(self) -> tuple:
        """Get CustomTkinter entry color tuple."""
        return (
            self.color("input.bg"),
            self.color("input.border")
        )


# Global resolver instance
_resolver: Optional[ThemeResolver] = None


def get_resolver() -> ThemeResolver:
    """Get the global theme resolver."""
    global _resolver
    if _resolver is None:
        _resolver = ThemeResolver()
    return _resolver


def set_resolver_tokens(tokens: Dict[str, Any]) -> None:
    """Update the global resolver tokens."""
    get_resolver().set_tokens(tokens)
