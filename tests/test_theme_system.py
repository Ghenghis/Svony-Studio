"""
Tests for Theme System
Tests theme manager, theme switching, and theme persistence
"""
import pytest
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestTheme:
    """Tests for Theme dataclass"""
    
    def test_import(self):
        """Test that Theme can be imported"""
        from src.ui.themes.theme_manager import Theme
        theme = Theme(name="test", display_name="Test Theme")
        assert theme is not None
    
    def test_theme_attributes(self):
        """Test theme has required attributes"""
        from src.ui.themes.theme_manager import Theme
        theme = Theme(name="test", display_name="Test")
        assert hasattr(theme, "bg_primary")
        assert hasattr(theme, "fg_primary")
        assert hasattr(theme, "accent_primary")
    
    def test_theme_to_dict(self):
        """Test converting theme to dictionary"""
        from src.ui.themes.theme_manager import Theme
        theme = Theme(name="test", display_name="Test")
        d = theme.to_dict()
        assert isinstance(d, dict)
        assert d["name"] == "test"


class TestThemeManager:
    """Tests for ThemeManager"""
    
    def test_import(self):
        """Test that ThemeManager can be imported"""
        from src.ui.themes.theme_manager import ThemeManager
        manager = ThemeManager()
        assert manager is not None
    
    def test_default_theme(self):
        """Test default theme is 'dark'"""
        from src.ui.themes.theme_manager import ThemeManager
        manager = ThemeManager()
        assert manager.current_theme_name == "dark"
    
    def test_get_theme_names(self):
        """Test getting available theme names"""
        from src.ui.themes.theme_manager import ThemeManager
        manager = ThemeManager()
        names = manager.get_theme_names()
        assert isinstance(names, list)
        assert "dark" in names
        assert "cyberpunk" in names
        assert "hacker" in names
        assert "retro" in names
        assert "light" in names
    
    def test_set_theme(self):
        """Test switching themes"""
        from src.ui.themes.theme_manager import ThemeManager
        manager = ThemeManager()
        result = manager.set_theme("cyberpunk")
        assert result == True
        assert manager.current_theme_name == "cyberpunk"
    
    def test_set_invalid_theme(self):
        """Test setting invalid theme returns False"""
        from src.ui.themes.theme_manager import ThemeManager
        manager = ThemeManager()
        result = manager.set_theme("nonexistent_theme")
        assert result == False
    
    def test_get_color(self):
        """Test getting a color from current theme"""
        from src.ui.themes.theme_manager import ThemeManager
        manager = ThemeManager()
        color = manager.get_color("bg_primary")
        assert color.startswith("#")
    
    def test_theme_persistence(self):
        """Test theme preference is saved and loaded"""
        from src.ui.themes.theme_manager import ThemeManager
        with tempfile.NamedTemporaryFile(suffix=".json", delete=False) as f:
            config_path = f.name
        
        # Save preference
        manager1 = ThemeManager(config_path=config_path)
        manager1.set_theme("hacker")
        
        # Load preference
        manager2 = ThemeManager(config_path=config_path)
        assert manager2.current_theme_name == "hacker"
        
        # Cleanup
        Path(config_path).unlink(missing_ok=True)


class TestBuiltInThemes:
    """Tests for built-in themes"""
    
    def test_dark_theme(self):
        """Test dark theme exists and has correct colors"""
        from src.ui.themes.theme_manager import THEMES
        assert "dark" in THEMES
        dark = THEMES["dark"]
        assert dark.display_name == "Dark (Default)"
    
    def test_cyberpunk_theme(self):
        """Test cyberpunk theme exists"""
        from src.ui.themes.theme_manager import THEMES
        assert "cyberpunk" in THEMES
        theme = THEMES["cyberpunk"]
        assert "ff00ff" in theme.accent_primary.lower()  # Magenta
    
    def test_hacker_theme(self):
        """Test hacker theme is green"""
        from src.ui.themes.theme_manager import THEMES
        assert "hacker" in THEMES
        theme = THEMES["hacker"]
        assert "00ff00" in theme.fg_primary.lower()  # Green
    
    def test_retro_theme(self):
        """Test retro theme exists"""
        from src.ui.themes.theme_manager import THEMES
        assert "retro" in THEMES
    
    def test_light_theme(self):
        """Test light theme has light background"""
        from src.ui.themes.theme_manager import THEMES
        assert "light" in THEMES
        theme = THEMES["light"]
        # Light theme should have high value in background color
        assert theme.bg_primary.startswith("#f") or theme.bg_primary.startswith("#e")
