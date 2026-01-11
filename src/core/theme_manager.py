"""
Svony Studio - Theme Manager
Comprehensive theming system with customizable colors, fonts, and UI elements
Supports multiple preset themes and user customization
"""
import json
from pathlib import Path
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field, asdict
from enum import Enum


class ThemePreset(Enum):
    """Available theme presets based on reference images"""
    BORG = "borg"                    # Black/green (current)
    BORG_DARK = "borg_dark"          # Darker green variant
    ROBOEVONY_DARK = "roboevony_dark"  # Dark blue/orange (Image 2)
    ROBOEVONY_GOLD = "roboevony_gold"  # Olive/gold/orange (Image 4)
    SOL_MANAGER = "sol_manager"       # Dark gray/orange/teal (Image 1 & 5)
    SVONY_CLASSIC = "svony_classic"   # Original svony style
    # New themes for variety (AutoEvony-style)
    CYBER_PUNK = "cyber_punk"         # Neon pink/cyan
    MIDNIGHT_BLUE = "midnight_blue"   # Deep blue/light blue
    BLOOD_MOON = "blood_moon"         # Dark red/crimson
    FOREST_NIGHT = "forest_night"     # Dark green/mint
    AMBER_ALERT = "amber_alert"       # Orange/gold warmth
    STEEL_GRAY = "steel_gray"         # Industrial gray/blue
    CUSTOM = "custom"


@dataclass
class ColorScheme:
    """Color scheme definition"""
    # Background colors
    bg_darkest: str = "#050505"
    bg_dark: str = "#0a0a0a"
    bg_medium: str = "#1a1a1a"
    bg_light: str = "#2a2a2a"
    bg_lighter: str = "#3a3a3a"
    
    # Accent colors
    accent_primary: str = "#00cc00"      # Main accent (darker green)
    accent_secondary: str = "#00ffff"    # Secondary accent
    accent_tertiary: str = "#ff6600"     # Tertiary (orange/warning)
    
    # Text colors
    text_primary: str = "#e0e0e0"
    text_secondary: str = "#808080"
    text_muted: str = "#505050"
    text_highlight: str = "#ffffff"
    
    # Semantic colors
    success: str = "#00cc00"
    warning: str = "#ff9900"
    error: str = "#ff3333"
    info: str = "#3399ff"
    
    # Button colors
    button_primary_bg: str = "#00cc00"
    button_primary_fg: str = "#000000"
    button_secondary_bg: str = "#2a2a2a"
    button_secondary_fg: str = "#e0e0e0"
    button_danger_bg: str = "#cc3333"
    button_danger_fg: str = "#ffffff"
    button_hover: str = "#00ff00"
    
    # Panel colors
    panel_header: str = "#1a1a1a"
    panel_border: str = "#00cc00"
    
    # Table/List colors
    table_header_bg: str = "#1a1a1a"
    table_row_bg: str = "#0a0a0a"
    table_row_alt_bg: str = "#151515"
    table_selected_bg: str = "#00cc00"
    table_selected_fg: str = "#000000"
    
    # Status colors
    status_online: str = "#00cc00"
    status_offline: str = "#666666"
    status_running: str = "#00cc00"
    status_stopped: str = "#cc3333"
    status_scripting: str = "#ff9900"


@dataclass
class FontSettings:
    """Font configuration"""
    family_primary: str = "Segoe UI"
    family_mono: str = "Consolas"
    family_header: str = "Segoe UI"
    
    size_tiny: int = 9
    size_small: int = 10
    size_normal: int = 11
    size_medium: int = 12
    size_large: int = 14
    size_xlarge: int = 16
    size_header: int = 18
    size_title: int = 20
    size_banner: int = 24
    
    weight_normal: str = "normal"
    weight_bold: str = "bold"


@dataclass 
class UISettings:
    """UI element settings"""
    # Border radius
    corner_radius_none: int = 0
    corner_radius_small: int = 3
    corner_radius_medium: int = 6
    corner_radius_large: int = 10
    
    # Padding
    padding_tiny: int = 2
    padding_small: int = 5
    padding_medium: int = 10
    padding_large: int = 15
    padding_xlarge: int = 20
    
    # Button sizing
    button_height_small: int = 24
    button_height_medium: int = 30
    button_height_large: int = 36
    
    # Panel sizing
    sidebar_width: int = 220
    panel_min_width: int = 200
    
    # Icon sizing
    icon_size_small: int = 16
    icon_size_medium: int = 20
    icon_size_large: int = 24


@dataclass
class Theme:
    """Complete theme definition"""
    name: str
    preset: ThemePreset
    colors: ColorScheme = field(default_factory=ColorScheme)
    fonts: FontSettings = field(default_factory=FontSettings)
    ui: UISettings = field(default_factory=UISettings)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert theme to dictionary"""
        return {
            "name": self.name,
            "preset": self.preset.value,
            "colors": asdict(self.colors),
            "fonts": asdict(self.fonts),
            "ui": asdict(self.ui)
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Theme":
        """Create theme from dictionary"""
        return cls(
            name=data.get("name", "Custom"),
            preset=ThemePreset(data.get("preset", "custom")),
            colors=ColorScheme(**data.get("colors", {})),
            fonts=FontSettings(**data.get("fonts", {})),
            ui=UISettings(**data.get("ui", {}))
        )


# ============== PRESET THEMES ==============

THEME_BORG = Theme(
    name="Borg",
    preset=ThemePreset.BORG,
    colors=ColorScheme(
        bg_darkest="#050505",
        bg_dark="#0a0a0a",
        bg_medium="#1a1a1a",
        bg_light="#2a2a2a",
        accent_primary="#00ff00",
        accent_secondary="#00ffff",
        accent_tertiary="#ff6600",
        button_primary_bg="#00ff00",
        panel_border="#00ff00",
        success="#00ff00",
    )
)

THEME_BORG_DARK = Theme(
    name="Borg Dark",
    preset=ThemePreset.BORG_DARK,
    colors=ColorScheme(
        bg_darkest="#020202",
        bg_dark="#080808",
        bg_medium="#141414",
        bg_light="#222222",
        accent_primary="#00cc00",      # Darker green
        accent_secondary="#00cccc",
        accent_tertiary="#cc6600",
        button_primary_bg="#00aa00",
        button_hover="#00cc00",
        panel_border="#00aa00",
        success="#00cc00",
        table_selected_bg="#00aa00",
    )
)

THEME_ROBOEVONY_DARK = Theme(
    name="RoboEvony Dark",
    preset=ThemePreset.ROBOEVONY_DARK,
    colors=ColorScheme(
        bg_darkest="#0a0a14",
        bg_dark="#101020",
        bg_medium="#1a1a2e",
        bg_light="#252540",
        bg_lighter="#303050",
        accent_primary="#ff6600",      # Orange
        accent_secondary="#ffcc00",    # Yellow
        accent_tertiary="#00ccff",     # Cyan
        text_primary="#e0e0e0",
        text_secondary="#9090a0",
        button_primary_bg="#ff6600",
        button_primary_fg="#000000",
        button_secondary_bg="#303050",
        button_hover="#ff8833",
        panel_border="#ff6600",
        panel_header="#1a1a2e",
        success="#00cc00",
        warning="#ffcc00",
        error="#ff3333",
        table_header_bg="#1a1a2e",
        table_row_bg="#101020",
        table_row_alt_bg="#151528",
        table_selected_bg="#ff6600",
        status_running="#00cc00",
        status_scripting="#ffcc00",
    )
)

THEME_ROBOEVONY_GOLD = Theme(
    name="RoboEvony Gold",
    preset=ThemePreset.ROBOEVONY_GOLD,
    colors=ColorScheme(
        bg_darkest="#1a1a10",
        bg_dark="#252515",
        bg_medium="#353520",
        bg_light="#454530",
        bg_lighter="#555540",
        accent_primary="#ff9900",      # Gold/Orange
        accent_secondary="#ffcc33",    # Bright gold
        accent_tertiary="#00cc99",     # Teal
        text_primary="#e0e0d0",
        text_secondary="#a0a090",
        button_primary_bg="#00aa00",   # Green Run button
        button_primary_fg="#000000",
        button_secondary_bg="#454530",
        button_danger_bg="#cc3333",    # Red Stop button
        button_hover="#ffaa33",
        panel_border="#ff9900",
        panel_header="#353520",
        success="#00cc00",
        warning="#ffcc00",
        error="#ff4444",
        table_header_bg="#353520",
        table_row_bg="#252515",
        table_row_alt_bg="#2a2a1a",
        table_selected_bg="#454530",
    )
)

THEME_SOL_MANAGER = Theme(
    name="SOL Manager",
    preset=ThemePreset.SOL_MANAGER,
    colors=ColorScheme(
        bg_darkest="#0d0d0d",
        bg_dark="#141414",
        bg_medium="#1e1e1e",
        bg_light="#282828",
        bg_lighter="#333333",
        accent_primary="#ff9933",      # Orange
        accent_secondary="#00cc99",    # Teal/Cyan
        accent_tertiary="#3399ff",     # Blue
        text_primary="#e8e8e8",
        text_secondary="#888888",
        button_primary_bg="#00cc99",   # Teal buttons
        button_primary_fg="#000000",
        button_secondary_bg="#333333",
        button_danger_bg="#cc4444",
        button_hover="#00ddaa",
        panel_border="#ff9933",
        panel_header="#1e1e1e",
        success="#00cc99",
        warning="#ff9933",
        error="#cc4444",
        info="#3399ff",
        table_header_bg="#282828",
        table_row_bg="#141414",
        table_selected_bg="#00cc99",
        status_online="#00cc99",
        status_running="#00cc99",
        status_scripting="#ff9933",
    )
)

THEME_SVONY_CLASSIC = Theme(
    name="Svony Classic",
    preset=ThemePreset.SVONY_CLASSIC,
    colors=ColorScheme(
        bg_darkest="#0a0a0a",
        bg_dark="#121212",
        bg_medium="#1c1c1c",
        bg_light="#262626",
        accent_primary="#00cc00",
        accent_secondary="#00aacc",
        accent_tertiary="#cc6600",
        button_primary_bg="#00cc00",
        panel_border="#00cc00",
    )
)

# ============== NEW THEMES (6 Additional Themes) ==============

THEME_CYBER_PUNK = Theme(
    name="Cyber Punk",
    preset=ThemePreset.CYBER_PUNK,
    colors=ColorScheme(
        bg_darkest="#0a0010",
        bg_dark="#120020",
        bg_medium="#1a0030",
        bg_light="#280050",
        bg_lighter="#380070",
        accent_primary="#ff00ff",      # Neon pink/magenta
        accent_secondary="#00ffff",    # Neon cyan
        accent_tertiary="#ffff00",     # Neon yellow
        text_primary="#e0e0ff",
        text_secondary="#9090c0",
        button_primary_bg="#ff00ff",
        button_primary_fg="#000000",
        button_secondary_bg="#380070",
        button_hover="#ff66ff",
        panel_border="#ff00ff",
        panel_header="#1a0030",
        success="#00ff66",
        warning="#ffff00",
        error="#ff3366",
        table_header_bg="#1a0030",
        table_row_bg="#120020",
        table_row_alt_bg="#180028",
        table_selected_bg="#ff00ff",
        status_running="#00ff66",
        status_scripting="#ffff00",
    )
)

THEME_MIDNIGHT_BLUE = Theme(
    name="Midnight Blue",
    preset=ThemePreset.MIDNIGHT_BLUE,
    colors=ColorScheme(
        bg_darkest="#050510",
        bg_dark="#0a0a1a",
        bg_medium="#10102a",
        bg_light="#18183a",
        bg_lighter="#20204a",
        accent_primary="#0066cc",      # Deep blue
        accent_secondary="#66ccff",    # Light blue
        accent_tertiary="#ffcc00",     # Gold accent
        text_primary="#d0d8e8",
        text_secondary="#8090a8",
        button_primary_bg="#0066cc",
        button_primary_fg="#ffffff",
        button_secondary_bg="#20204a",
        button_hover="#0088ee",
        panel_border="#0066cc",
        panel_header="#10102a",
        success="#00cc66",
        warning="#ffcc00",
        error="#cc3366",
        table_header_bg="#10102a",
        table_row_bg="#0a0a1a",
        table_row_alt_bg="#0d0d22",
        table_selected_bg="#0066cc",
        status_running="#00cc66",
        status_scripting="#ffcc00",
    )
)

THEME_BLOOD_MOON = Theme(
    name="Blood Moon",
    preset=ThemePreset.BLOOD_MOON,
    colors=ColorScheme(
        bg_darkest="#0a0505",
        bg_dark="#150808",
        bg_medium="#200c0c",
        bg_light="#2a1010",
        bg_lighter="#351515",
        accent_primary="#cc0033",      # Deep red
        accent_secondary="#ff6666",    # Light red/pink
        accent_tertiary="#ffcc00",     # Gold
        text_primary="#e8d8d8",
        text_secondary="#a08888",
        button_primary_bg="#cc0033",
        button_primary_fg="#ffffff",
        button_secondary_bg="#351515",
        button_danger_bg="#ff3333",
        button_hover="#ee0044",
        panel_border="#cc0033",
        panel_header="#200c0c",
        success="#66cc66",
        warning="#ffaa00",
        error="#ff3333",
        table_header_bg="#200c0c",
        table_row_bg="#150808",
        table_row_alt_bg="#1a0a0a",
        table_selected_bg="#cc0033",
        status_running="#66cc66",
        status_scripting="#ffaa00",
    )
)

THEME_FOREST_NIGHT = Theme(
    name="Forest Night",
    preset=ThemePreset.FOREST_NIGHT,
    colors=ColorScheme(
        bg_darkest="#050a08",
        bg_dark="#081510",
        bg_medium="#0c201a",
        bg_light="#102a22",
        bg_lighter="#15352a",
        accent_primary="#00aa66",      # Forest green
        accent_secondary="#66ffaa",    # Mint green
        accent_tertiary="#aa8844",     # Wood brown
        text_primary="#d8e8e0",
        text_secondary="#88a898",
        button_primary_bg="#00aa66",
        button_primary_fg="#000000",
        button_secondary_bg="#15352a",
        button_hover="#00cc77",
        panel_border="#00aa66",
        panel_header="#0c201a",
        success="#66ff66",
        warning="#ddaa44",
        error="#cc6666",
        table_header_bg="#0c201a",
        table_row_bg="#081510",
        table_row_alt_bg="#0a1a15",
        table_selected_bg="#00aa66",
        status_running="#66ff66",
        status_scripting="#ddaa44",
    )
)

THEME_AMBER_ALERT = Theme(
    name="Amber Alert",
    preset=ThemePreset.AMBER_ALERT,
    colors=ColorScheme(
        bg_darkest="#0a0805",
        bg_dark="#151008",
        bg_medium="#201810",
        bg_light="#2a2015",
        bg_lighter="#35281a",
        accent_primary="#ffaa00",      # Amber/Orange
        accent_secondary="#ffdd66",    # Light gold
        accent_tertiary="#00aacc",     # Teal contrast
        text_primary="#e8e0d0",
        text_secondary="#a89878",
        button_primary_bg="#ffaa00",
        button_primary_fg="#000000",
        button_secondary_bg="#35281a",
        button_hover="#ffcc33",
        panel_border="#ffaa00",
        panel_header="#201810",
        success="#66cc66",
        warning="#ffcc00",
        error="#cc4444",
        table_header_bg="#201810",
        table_row_bg="#151008",
        table_row_alt_bg="#1a140a",
        table_selected_bg="#ffaa00",
        status_running="#66cc66",
        status_scripting="#ffcc00",
    )
)

THEME_STEEL_GRAY = Theme(
    name="Steel Gray",
    preset=ThemePreset.STEEL_GRAY,
    colors=ColorScheme(
        bg_darkest="#080a0c",
        bg_dark="#101418",
        bg_medium="#181c22",
        bg_light="#20262e",
        bg_lighter="#28303a",
        accent_primary="#6699aa",      # Steel blue
        accent_secondary="#99ccdd",    # Light steel
        accent_tertiary="#ffaa66",     # Warm accent
        text_primary="#d8e0e8",
        text_secondary="#889098",
        button_primary_bg="#6699aa",
        button_primary_fg="#000000",
        button_secondary_bg="#28303a",
        button_hover="#88bbcc",
        panel_border="#6699aa",
        panel_header="#181c22",
        success="#66aa88",
        warning="#ddaa66",
        error="#aa6666",
        table_header_bg="#181c22",
        table_row_bg="#101418",
        table_row_alt_bg="#14181e",
        table_selected_bg="#6699aa",
        status_running="#66aa88",
        status_scripting="#ddaa66",
    )
)

# Theme registry
PRESET_THEMES: Dict[ThemePreset, Theme] = {
    ThemePreset.BORG: THEME_BORG,
    ThemePreset.BORG_DARK: THEME_BORG_DARK,
    ThemePreset.ROBOEVONY_DARK: THEME_ROBOEVONY_DARK,
    ThemePreset.ROBOEVONY_GOLD: THEME_ROBOEVONY_GOLD,
    ThemePreset.SOL_MANAGER: THEME_SOL_MANAGER,
    ThemePreset.SVONY_CLASSIC: THEME_SVONY_CLASSIC,
    ThemePreset.CYBER_PUNK: THEME_CYBER_PUNK,
    ThemePreset.MIDNIGHT_BLUE: THEME_MIDNIGHT_BLUE,
    ThemePreset.BLOOD_MOON: THEME_BLOOD_MOON,
    ThemePreset.FOREST_NIGHT: THEME_FOREST_NIGHT,
    ThemePreset.AMBER_ALERT: THEME_AMBER_ALERT,
    ThemePreset.STEEL_GRAY: THEME_STEEL_GRAY,
}


class ThemeManager:
    """
    Manages application themes with full customization support
    """
    
    def __init__(self, config_dir: Optional[Path] = None):
        self.config_dir = config_dir or Path.home() / ".svony_studio"
        self.themes_dir = self.config_dir / "themes"
        self.themes_dir.mkdir(parents=True, exist_ok=True)
        
        self.current_theme: Theme = THEME_BORG_DARK
        self.custom_themes: Dict[str, Theme] = {}
        self._callbacks: List[callable] = []
        
        self._load_custom_themes()
    
    def _load_custom_themes(self):
        """Load custom themes from disk"""
        for theme_file in self.themes_dir.glob("*.json"):
            try:
                data = json.loads(theme_file.read_text())
                theme = Theme.from_dict(data)
                self.custom_themes[theme.name] = theme
            except Exception:
                pass
    
    def get_preset_names(self) -> List[str]:
        """Get list of preset theme names"""
        return [t.name for t in PRESET_THEMES.values()]
    
    def get_custom_names(self) -> List[str]:
        """Get list of custom theme names"""
        return list(self.custom_themes.keys())
    
    def get_all_names(self) -> List[str]:
        """Get all available theme names"""
        return self.get_preset_names() + self.get_custom_names()
    
    def set_theme(self, name: str):
        """Set active theme by name"""
        # Check presets
        for preset, theme in PRESET_THEMES.items():
            if theme.name == name:
                self.current_theme = theme
                self._notify_change()
                return
        
        # Check custom themes
        if name in self.custom_themes:
            self.current_theme = self.custom_themes[name]
            self._notify_change()
            return
        
        raise ValueError(f"Theme not found: {name}")
    
    def set_preset(self, preset: ThemePreset):
        """Set theme by preset enum"""
        if preset in PRESET_THEMES:
            self.current_theme = PRESET_THEMES[preset]
            self._notify_change()
    
    def get_color(self, key: str) -> str:
        """Get color value from current theme"""
        return getattr(self.current_theme.colors, key, "#ff00ff")
    
    def get_font(self, key: str) -> Any:
        """Get font value from current theme"""
        return getattr(self.current_theme.fonts, key, None)
    
    def get_ui(self, key: str) -> Any:
        """Get UI setting from current theme"""
        return getattr(self.current_theme.ui, key, None)
    
    def create_custom_theme(self, name: str, base_preset: ThemePreset = ThemePreset.BORG_DARK) -> Theme:
        """Create a new custom theme based on a preset"""
        base = PRESET_THEMES.get(base_preset, THEME_BORG_DARK)
        
        # Deep copy
        new_theme = Theme(
            name=name,
            preset=ThemePreset.CUSTOM,
            colors=ColorScheme(**asdict(base.colors)),
            fonts=FontSettings(**asdict(base.fonts)),
            ui=UISettings(**asdict(base.ui))
        )
        
        self.custom_themes[name] = new_theme
        return new_theme
    
    def update_color(self, key: str, value: str):
        """Update a color in current theme"""
        if hasattr(self.current_theme.colors, key):
            setattr(self.current_theme.colors, key, value)
            self._notify_change()
    
    def update_font(self, key: str, value: Any):
        """Update a font setting in current theme"""
        if hasattr(self.current_theme.fonts, key):
            setattr(self.current_theme.fonts, key, value)
            self._notify_change()
    
    def update_ui(self, key: str, value: Any):
        """Update a UI setting in current theme"""
        if hasattr(self.current_theme.ui, key):
            setattr(self.current_theme.ui, key, value)
            self._notify_change()
    
    def save_theme(self, theme: Optional[Theme] = None):
        """Save theme to disk"""
        theme = theme or self.current_theme
        if theme.preset == ThemePreset.CUSTOM or theme.name in self.custom_themes:
            path = self.themes_dir / f"{theme.name.lower().replace(' ', '_')}.json"
            path.write_text(json.dumps(theme.to_dict(), indent=2))
    
    def export_theme(self, path: str, theme: Optional[Theme] = None):
        """Export theme to file"""
        theme = theme or self.current_theme
        Path(path).write_text(json.dumps(theme.to_dict(), indent=2))
    
    def import_theme(self, path: str) -> Theme:
        """Import theme from file"""
        data = json.loads(Path(path).read_text())
        theme = Theme.from_dict(data)
        self.custom_themes[theme.name] = theme
        return theme
    
    def on_theme_change(self, callback: callable):
        """Register callback for theme changes"""
        self._callbacks.append(callback)
    
    def _notify_change(self):
        """Notify all registered callbacks of theme change"""
        for cb in self._callbacks:
            try:
                cb(self.current_theme)
            except Exception:
                pass
    
    def get_ctk_colors(self) -> Dict[str, str]:
        """Get colors formatted for CustomTkinter"""
        c = self.current_theme.colors
        return {
            "fg_color": c.bg_medium,
            "bg_color": c.bg_dark,
            "hover_color": c.button_hover,
            "border_color": c.panel_border,
            "text_color": c.text_primary,
            "text_color_disabled": c.text_muted,
        }
    
    def apply_to_widget(self, widget, widget_type: str = "frame"):
        """Apply current theme to a widget"""
        c = self.current_theme.colors
        
        if widget_type == "frame":
            widget.configure(fg_color=c.bg_medium)
        elif widget_type == "button_primary":
            widget.configure(
                fg_color=c.button_primary_bg,
                text_color=c.button_primary_fg,
                hover_color=c.button_hover
            )
        elif widget_type == "button_secondary":
            widget.configure(
                fg_color=c.button_secondary_bg,
                text_color=c.button_secondary_fg,
                hover_color=c.bg_lighter
            )
        elif widget_type == "button_danger":
            widget.configure(
                fg_color=c.button_danger_bg,
                text_color=c.button_danger_fg,
                hover_color=c.error
            )
        elif widget_type == "label":
            widget.configure(text_color=c.text_primary)
        elif widget_type == "entry":
            widget.configure(
                fg_color=c.bg_light,
                text_color=c.text_primary,
                border_color=c.panel_border
            )


# Singleton instance
_theme_manager: Optional[ThemeManager] = None

def get_theme_manager() -> ThemeManager:
    """Get singleton theme manager instance"""
    global _theme_manager
    if _theme_manager is None:
        _theme_manager = ThemeManager()
    return _theme_manager
