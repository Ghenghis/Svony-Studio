"""
Svony Studio - Theme Manager
Manages UI themes and provides theme switching functionality
"""
from typing import Dict, Optional, Callable, List
from dataclasses import dataclass, field
import json
from pathlib import Path


@dataclass
class Theme:
    """Theme definition with all color settings"""
    name: str
    display_name: str
    
    # Main colors
    bg_primary: str = "#1a1a2e"
    bg_secondary: str = "#16213e"
    bg_tertiary: str = "#0f0f23"
    
    # Text colors
    fg_primary: str = "#eee"
    fg_secondary: str = "#aaa"
    fg_muted: str = "#666"
    
    # Accent colors
    accent_primary: str = "#e94560"
    accent_secondary: str = "#0f3460"
    accent_hover: str = "#ff6b6b"
    
    # Status colors
    success: str = "#00ff88"
    warning: str = "#ffaa00"
    error: str = "#ff4444"
    info: str = "#4488ff"
    
    # UI element colors
    button_bg: str = "#e94560"
    button_fg: str = "#fff"
    button_hover: str = "#ff6b6b"
    
    input_bg: str = "#0f0f23"
    input_fg: str = "#eee"
    input_border: str = "#333"
    
    border_color: str = "#333"
    highlight: str = "#e94560"
    selection: str = "#3a3a5e"
    
    # Tree/list colors
    tree_bg: str = "#0f0f23"
    tree_fg: str = "#eee"
    tree_selected: str = "#e94560"
    
    # Tab colors
    tab_bg: str = "#16213e"
    tab_active: str = "#e94560"
    tab_fg: str = "#eee"
    
    # Console colors
    console_bg: str = "#0a0a14"
    console_fg: str = "#0f0"
    
    # Font settings
    font_family: str = "Consolas"
    font_size: int = 10
    
    def to_dict(self) -> Dict:
        return {
            "name": self.name,
            "display_name": self.display_name,
            "bg_primary": self.bg_primary,
            "bg_secondary": self.bg_secondary,
            "bg_tertiary": self.bg_tertiary,
            "fg_primary": self.fg_primary,
            "fg_secondary": self.fg_secondary,
            "accent_primary": self.accent_primary,
            "accent_secondary": self.accent_secondary,
            "success": self.success,
            "warning": self.warning,
            "error": self.error,
        }
    
    def get_ttk_style(self) -> Dict:
        """Get ttk style configuration"""
        return {
            "TFrame": {"background": self.bg_primary},
            "TLabel": {"background": self.bg_primary, "foreground": self.fg_primary},
            "TButton": {"background": self.button_bg, "foreground": self.button_fg},
            "TEntry": {"fieldbackground": self.input_bg, "foreground": self.input_fg},
            "TNotebook": {"background": self.bg_secondary},
            "TNotebook.Tab": {"background": self.tab_bg, "foreground": self.tab_fg},
            "Treeview": {"background": self.tree_bg, "foreground": self.tree_fg, 
                        "fieldbackground": self.tree_bg},
            "TScrollbar": {"background": self.bg_secondary},
        }


# Built-in themes
THEMES: Dict[str, Theme] = {
    "dark": Theme(
        name="dark",
        display_name="Dark (Default)",
        bg_primary="#1a1a2e",
        bg_secondary="#16213e",
        bg_tertiary="#0f0f23",
        fg_primary="#eee",
        fg_secondary="#aaa",
        accent_primary="#e94560",
        accent_secondary="#0f3460",
        button_bg="#e94560",
        console_fg="#0f0",
    ),
    
    "cyberpunk": Theme(
        name="cyberpunk",
        display_name="Cyberpunk",
        bg_primary="#0d0221",
        bg_secondary="#1a0a2e",
        bg_tertiary="#050110",
        fg_primary="#ff00ff",
        fg_secondary="#00ffff",
        fg_muted="#8844aa",
        accent_primary="#ff00ff",
        accent_secondary="#00ffff",
        accent_hover="#ff66ff",
        success="#00ff00",
        warning="#ffff00",
        error="#ff0044",
        info="#00ccff",
        button_bg="#ff00ff",
        button_fg="#000",
        button_hover="#ff66ff",
        input_bg="#0d0221",
        input_border="#ff00ff",
        border_color="#ff00ff",
        highlight="#00ffff",
        selection="#3a0a4e",
        tree_bg="#050110",
        tree_selected="#ff00ff",
        tab_bg="#1a0a2e",
        tab_active="#ff00ff",
        console_bg="#050008",
        console_fg="#00ff00",
    ),
    
    "hacker": Theme(
        name="hacker",
        display_name="Hacker",
        bg_primary="#0a0a0a",
        bg_secondary="#111111",
        bg_tertiary="#050505",
        fg_primary="#00ff00",
        fg_secondary="#00cc00",
        fg_muted="#006600",
        accent_primary="#00ff00",
        accent_secondary="#003300",
        accent_hover="#33ff33",
        success="#00ff00",
        warning="#ffff00",
        error="#ff0000",
        info="#00ff00",
        button_bg="#003300",
        button_fg="#00ff00",
        button_hover="#004400",
        input_bg="#0a0a0a",
        input_fg="#00ff00",
        input_border="#003300",
        border_color="#003300",
        highlight="#00ff00",
        selection="#002200",
        tree_bg="#050505",
        tree_fg="#00ff00",
        tree_selected="#003300",
        tab_bg="#0a0a0a",
        tab_active="#00ff00",
        tab_fg="#00ff00",
        console_bg="#000000",
        console_fg="#00ff00",
        font_family="Courier New",
    ),
    
    "retro": Theme(
        name="retro",
        display_name="Retro",
        bg_primary="#2b1b17",
        bg_secondary="#3d2b27",
        bg_tertiary="#1a0f0c",
        fg_primary="#ffa500",
        fg_secondary="#cc8400",
        fg_muted="#996300",
        accent_primary="#ffa500",
        accent_secondary="#8b4513",
        accent_hover="#ffb732",
        success="#32cd32",
        warning="#ffd700",
        error="#dc143c",
        info="#4169e1",
        button_bg="#8b4513",
        button_fg="#ffa500",
        button_hover="#a0522d",
        input_bg="#1a0f0c",
        input_fg="#ffa500",
        input_border="#8b4513",
        border_color="#8b4513",
        highlight="#ffa500",
        selection="#4a2a17",
        tree_bg="#1a0f0c",
        tree_fg="#ffa500",
        tree_selected="#8b4513",
        tab_bg="#2b1b17",
        tab_active="#ffa500",
        tab_fg="#ffa500",
        console_bg="#0f0805",
        console_fg="#ffa500",
        font_family="Fixedsys",
    ),
    
    "light": Theme(
        name="light",
        display_name="Light",
        bg_primary="#f5f5f5",
        bg_secondary="#e8e8e8",
        bg_tertiary="#ffffff",
        fg_primary="#333333",
        fg_secondary="#666666",
        fg_muted="#999999",
        accent_primary="#0066cc",
        accent_secondary="#e6f0ff",
        accent_hover="#0080ff",
        success="#28a745",
        warning="#ffc107",
        error="#dc3545",
        info="#17a2b8",
        button_bg="#0066cc",
        button_fg="#ffffff",
        button_hover="#0080ff",
        input_bg="#ffffff",
        input_fg="#333333",
        input_border="#cccccc",
        border_color="#cccccc",
        highlight="#0066cc",
        selection="#cce5ff",
        tree_bg="#ffffff",
        tree_fg="#333333",
        tree_selected="#0066cc",
        tab_bg="#e8e8e8",
        tab_active="#0066cc",
        tab_fg="#333333",
        console_bg="#ffffff",
        console_fg="#333333",
    ),
}


class ThemeManager:
    """
    Manages UI themes for Svony Studio.
    Provides theme switching, custom theme creation, and persistence.
    """
    
    def __init__(self, config_path: str = None):
        self.config_path = Path(config_path) if config_path else None
        self.themes = THEMES.copy()
        self.current_theme_name = "dark"
        self.on_theme_change: Optional[Callable[[Theme], None]] = None
        
        # Load saved preference
        self._load_preference()
    
    @property
    def current_theme(self) -> Theme:
        """Get current active theme"""
        return self.themes.get(self.current_theme_name, self.themes["dark"])
    
    def set_theme(self, name: str) -> bool:
        """
        Set active theme by name.
        
        Args:
            name: Theme name
        
        Returns:
            True if theme was set successfully
        """
        if name not in self.themes:
            return False
        
        self.current_theme_name = name
        self._save_preference()
        
        if self.on_theme_change:
            self.on_theme_change(self.current_theme)
        
        return True
    
    def get_theme(self, name: str) -> Optional[Theme]:
        """Get theme by name"""
        return self.themes.get(name)
    
    def get_theme_names(self) -> List[str]:
        """Get list of available theme names"""
        return list(self.themes.keys())
    
    def get_theme_display_names(self) -> Dict[str, str]:
        """Get mapping of theme names to display names"""
        return {name: theme.display_name for name, theme in self.themes.items()}
    
    def add_custom_theme(self, theme: Theme) -> bool:
        """Add a custom theme"""
        if theme.name in self.themes:
            return False
        
        self.themes[theme.name] = theme
        return True
    
    def remove_custom_theme(self, name: str) -> bool:
        """Remove a custom theme (cannot remove built-in themes)"""
        if name in THEMES:
            return False
        
        if name in self.themes:
            del self.themes[name]
            if self.current_theme_name == name:
                self.set_theme("dark")
            return True
        
        return False
    
    def apply_to_widget(self, widget, style=None):
        """Apply current theme colors to a widget"""
        theme = self.current_theme
        
        try:
            widget.configure(
                bg=theme.bg_primary,
                fg=theme.fg_primary
            )
        except:
            pass
    
    def get_color(self, color_name: str) -> str:
        """Get a specific color from current theme"""
        return getattr(self.current_theme, color_name, "#fff")
    
    def _save_preference(self):
        """Save theme preference to file"""
        if not self.config_path:
            return
        
        try:
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.config_path, 'w') as f:
                json.dump({"theme": self.current_theme_name}, f)
        except:
            pass
    
    def _load_preference(self):
        """Load theme preference from file"""
        if not self.config_path or not self.config_path.exists():
            return
        
        try:
            with open(self.config_path) as f:
                data = json.load(f)
                name = data.get("theme", "dark")
                if name in self.themes:
                    self.current_theme_name = name
        except:
            pass
    
    def export_theme(self, name: str, filepath: str) -> bool:
        """Export theme to JSON file"""
        theme = self.themes.get(name)
        if not theme:
            return False
        
        try:
            with open(filepath, 'w') as f:
                json.dump(theme.to_dict(), f, indent=2)
            return True
        except:
            return False
    
    def import_theme(self, filepath: str) -> Optional[Theme]:
        """Import theme from JSON file"""
        try:
            with open(filepath) as f:
                data = json.load(f)
            
            theme = Theme(**data)
            self.themes[theme.name] = theme
            return theme
        except:
            return None
