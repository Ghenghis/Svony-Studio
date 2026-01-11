"""
Svony Studio - UI Colors Helper
Provides easy access to theme colors for UI components.

This module provides a COLORS dict that mirrors the old hardcoded pattern
but pulls values from the theme system. This allows gradual migration.

Usage:
    from src.theme.ui_colors import get_colors
    COLORS = get_colors()  # Returns themed color dict
"""
from typing import Dict, Any, Optional
from functools import lru_cache


def get_colors() -> Dict[str, str]:
    """
    Get current theme colors mapped to legacy COLORS dict keys.
    
    This provides backward compatibility with existing UI code that uses:
        COLORS = {"bg_dark": "#...", "accent_green": "#...", ...}
    
    Returns:
        Dict mapping legacy color names to current theme values
    """
    try:
        from src.theme import get_theme_manager
        tokens = get_theme_manager().get_current_tokens()
    except Exception:
        # Fallback to Borg defaults if theme system not initialized
        tokens = _get_borg_defaults()
    
    return {
        # Backgrounds
        "bg_dark": tokens.get("app.bg", "#0a0a0a"),
        "bg_medium": tokens.get("panel.bg", "#1a1a1a"),
        "bg_light": tokens.get("panel.bg2", "#2a2a2a"),
        "bg_panel": tokens.get("panel.bg", "#121212"),
        "bg_card": tokens.get("card.bg", "#1e1e1e"),
        "bg_input": tokens.get("input.bg", "#0d0d0d"),
        
        # Accents
        "accent": tokens.get("accent.primary", "#00ff88"),
        "accent_green": tokens.get("accent.primary", "#00ff88"),
        "accent_orange": tokens.get("status.warn", "#ff9900"),
        "accent_red": tokens.get("status.error", "#ff5555"),
        "accent_blue": tokens.get("status.info", "#3399ff"),
        "accent_purple": tokens.get("accent.secondary", "#9966ff"),
        "accent_cyan": tokens.get("status.info", "#00ffff"),
        "accent_yellow": tokens.get("status.warn", "#ffff00"),
        "accent_gold": tokens.get("status.warn", "#ffd700"),
        "accent2": tokens.get("accent.secondary", "#00cc6a"),
        
        # Text
        "text": tokens.get("text.primary", "#e0e0e0"),
        "text_primary": tokens.get("text.primary", "#e0e0e0"),
        "text_secondary": tokens.get("text.secondary", "#808080"),
        "text_dim": tokens.get("text.muted", "#666666"),
        "text_muted": tokens.get("text.muted", "#666666"),
        
        # Status
        "success": tokens.get("status.success", "#00ff88"),
        "warning": tokens.get("status.warn", "#ffaa00"),
        "danger": tokens.get("status.error", "#ff4444"),
        "error": tokens.get("status.error", "#ff4444"),
        "info": tokens.get("status.info", "#00aaff"),
        "critical": tokens.get("status.error", "#ff0000"),
        
        # Status indicators
        "status_online": tokens.get("status.success", "#00cc00"),
        "status_offline": tokens.get("text.muted", "#666666"),
        "status_running": tokens.get("status.success", "#00ff00"),
        "status_paused": tokens.get("status.warn", "#ff9900"),
        "status_stopped": tokens.get("status.error", "#cc3333"),
        "status_connected": tokens.get("status.success", "#00cc00"),
        "status_connecting": tokens.get("status.warn", "#ff9900"),
        "status_disconnected": tokens.get("status.error", "#cc3333"),
        "status_scripting": tokens.get("status.warn", "#ff9900"),
        "online": tokens.get("status.success", "#00ff00"),
        "offline": tokens.get("text.muted", "#666666"),
        "busy": tokens.get("status.warn", "#ffaa00"),
        
        # Borders
        "border": tokens.get("input.border", "#2a2a2a"),
        "divider": tokens.get("divider", "#2a2a2a"),
        
        # Borg specific
        "borg_green": tokens.get("accent.primary", "#00ff88"),
        "borg_dim": tokens.get("accent.glow", "#004400"),
        
        # Command colors
        "cmd_request": tokens.get("status.success", "#00cc00"),
        "cmd_response": tokens.get("status.info", "#3399ff"),
        "cmd_error": tokens.get("status.error", "#cc3333"),
        
        # Map cell colors (specific to map panel)
        "cell_empty": "#1a2a1a",
        "cell_valley": "#2a4a2a",
        "cell_npc": "#4a2a2a",
        "cell_player": "#2a2a4a",
        "cell_own": "#3a5a3a",
        
        # Resource colors
        "Gold": "#ffd700",
        "Food": "#98fb98",
        "Wood": "#deb887",
        "Stone": "#808080",
        "Iron": "#b0c4de",
    }


def get_syntax_colors() -> Dict[str, str]:
    """
    Get syntax highlighting colors for code editors.
    
    Returns:
        Dict mapping syntax element names to colors
    """
    try:
        from src.theme import get_theme_manager
        tokens = get_theme_manager().get_current_tokens()
        accent = tokens.get("accent.primary", "#00ff88")
    except Exception:
        accent = "#00ff88"
    
    # Syntax colors derived from theme accent
    return {
        "keyword": "#ff79c6",
        "string": "#f1fa8c",
        "comment": "#6272a4",
        "number": "#bd93f9",
        "function": "#50fa7b",
        "class": "#8be9fd",
        "class_name": "#ffcc66",
        "operator": "#ff79c6",
    }


def get_log_colors() -> Dict[str, str]:
    """
    Get colors for console/log output levels.
    
    Returns:
        Dict mapping log level names to colors
    """
    try:
        from src.theme import get_theme_manager
        tokens = get_theme_manager().get_current_tokens()
    except Exception:
        tokens = _get_borg_defaults()
    
    return {
        "info": tokens.get("text.primary", "#e0e0e0"),
        "success": tokens.get("status.success", "#00ff00"),
        "warning": tokens.get("status.warn", "#ffff00"),
        "error": tokens.get("status.error", "#ff5555"),
        "debug": tokens.get("status.info", "#8be9fd"),
        "borg": tokens.get("accent.primary", "#00ff88"),
    }


def _get_borg_defaults() -> Dict[str, str]:
    """Get Borg theme defaults as fallback."""
    return {
        "app.bg": "#0a0a0a",
        "panel.bg": "#121212",
        "panel.bg2": "#1a1a1a",
        "card.bg": "#1e1e1e",
        "input.bg": "#0d0d0d",
        "input.border": "#2a2a2a",
        "divider": "#2a2a2a",
        "text.primary": "#e0e0e0",
        "text.secondary": "#a0a0a0",
        "text.muted": "#666666",
        "text.inverted": "#0a0a0a",
        "text.accent": "#00ff88",
        "text.disabled": "#4a4a4a",
        "button.bg": "#1a1a1a",
        "button.bgHover": "#252525",
        "button.bgActive": "#303030",
        "button.border": "#3a3a3a",
        "button.text": "#e0e0e0",
        "button.textDisabled": "#4a4a4a",
        "menu.bg": "#141414",
        "menu.text": "#c0c0c0",
        "menu.textHover": "#ffffff",
        "menu.textActive": "#00ff88",
        "toolbar.bg": "#0f0f0f",
        "toolbar.icon": "#808080",
        "accent.primary": "#00ff88",
        "accent.secondary": "#00cc6a",
        "accent.glow": "#00ff8844",
        "accent.border": "#00aa55",
        "status.success": "#00ff88",
        "status.warn": "#ffaa00",
        "status.error": "#ff4444",
        "status.info": "#00aaff",
        "focus.ring": "#00ff8880",
        "selection.bg": "#00ff8833",
        "selection.text": "#ffffff",
    }


# Convenience: Pre-built color dict for immediate use
# Note: This is evaluated at import time, so theme changes won't reflect
# Use get_colors() for dynamic theme support
COLORS = get_colors()
SYNTAX_COLORS = get_syntax_colors()
LOG_COLORS = get_log_colors()
