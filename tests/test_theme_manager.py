"""
Svony Studio - Theme Manager Tests
Tests for atomic apply, persistence, rollback, and CRUD operations.
"""
import pytest
import sys
import json
import tempfile
import shutil
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))


# =============================================================================
# FIXTURES
# =============================================================================

@pytest.fixture
def temp_themes_dir(tmp_path):
    """Create a temporary themes directory with Borg theme."""
    themes_dir = tmp_path / "themes"
    themes_dir.mkdir()
    
    # Copy Borg theme
    src_borg = Path(__file__).parent.parent / "src" / "theme" / "themes" / "borg.theme.json"
    if src_borg.exists():
        shutil.copy(src_borg, themes_dir / "borg.theme.json")
    else:
        # Create minimal Borg theme
        borg = {
            "id": "borg",
            "name": "Borg",
            "tokens": {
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
                "font.uiFamily": "Segoe UI",
                "font.monoFamily": "Consolas",
                "font.sizeScale": 1.0,
                "font.weightNormal": 400,
                "font.weightBold": 600
            }
        }
        with open(themes_dir / "borg.theme.json", 'w') as f:
            json.dump(borg, f)
    
    return themes_dir


@pytest.fixture
def temp_state_file(tmp_path):
    """Create a temporary state file."""
    return tmp_path / "theme_state.json"


@pytest.fixture
def mock_theme_manager(temp_themes_dir, temp_state_file, monkeypatch):
    """Create a ThemeManager with temporary directories."""
    from src.theme import theme_manager as tm_module
    
    # Patch directory functions
    monkeypatch.setattr(tm_module, 'get_themes_dir', lambda: temp_themes_dir)
    monkeypatch.setattr(tm_module, 'get_user_themes_dir', lambda: temp_themes_dir)
    monkeypatch.setattr(tm_module, 'get_state_file', lambda: temp_state_file)
    
    # Reset singleton
    tm_module._theme_manager = None
    
    from src.theme.theme_manager import ThemeManager
    return ThemeManager()


# =============================================================================
# THEME LOADING TESTS
# =============================================================================

class TestThemeLoading:
    """Tests for theme loading."""
    
    def test_loads_borg_theme(self, mock_theme_manager):
        """Test Borg theme is loaded."""
        assert "borg" in mock_theme_manager.get_theme_ids()
    
    def test_borg_is_builtin(self, mock_theme_manager):
        """Test Borg is marked as builtin."""
        assert mock_theme_manager.is_builtin("borg")
    
    def test_get_theme_returns_dict(self, mock_theme_manager):
        """Test get_theme returns a dictionary."""
        theme = mock_theme_manager.get_theme("borg")
        assert isinstance(theme, dict)
        assert "tokens" in theme
    
    def test_get_nonexistent_theme(self, mock_theme_manager):
        """Test getting nonexistent theme returns None."""
        theme = mock_theme_manager.get_theme("nonexistent")
        assert theme is None


# =============================================================================
# ATOMIC APPLY TESTS
# =============================================================================

class TestAtomicApply:
    """Tests for atomic theme application."""
    
    def test_apply_valid_theme(self, mock_theme_manager):
        """Test applying a valid theme succeeds."""
        result = mock_theme_manager.apply_theme("borg")
        assert result is True
        assert mock_theme_manager.get_current_theme_id() == "borg"
    
    def test_apply_invalid_theme_fails(self, mock_theme_manager):
        """Test applying invalid theme returns False."""
        result = mock_theme_manager.apply_theme("nonexistent")
        assert result is False
    
    def test_apply_updates_current_tokens(self, mock_theme_manager):
        """Test applying theme updates current tokens."""
        mock_theme_manager.apply_theme("borg")
        tokens = mock_theme_manager.get_current_tokens()
        assert "app.bg" in tokens
        assert tokens["app.bg"] == "#0a0a0a"
    
    def test_apply_notifies_listeners(self, mock_theme_manager):
        """Test applying theme notifies listeners."""
        callback = MagicMock()
        mock_theme_manager.add_listener(callback)
        
        mock_theme_manager.apply_theme("borg")
        
        assert callback.called
        callback.assert_called_once()
    
    def test_remove_listener(self, mock_theme_manager):
        """Test removing listener stops notifications."""
        callback = MagicMock()
        mock_theme_manager.add_listener(callback)
        mock_theme_manager.remove_listener(callback)
        
        mock_theme_manager.apply_theme("borg")
        
        assert not callback.called


# =============================================================================
# THEME CRUD TESTS
# =============================================================================

class TestThemeCRUD:
    """Tests for theme create/update/delete operations."""
    
    def test_create_theme(self, mock_theme_manager):
        """Test creating a new theme."""
        new_theme = {
            "id": "custom",
            "name": "Custom Theme",
            "tokens": {"accent.primary": "#ff00ff"}
        }
        
        theme_id = mock_theme_manager.create_theme(new_theme)
        
        assert theme_id == "custom"
        assert "custom" in mock_theme_manager.get_theme_ids()
    
    def test_create_theme_merges_defaults(self, mock_theme_manager):
        """Test created theme inherits missing tokens from Borg."""
        new_theme = {
            "id": "partial",
            "name": "Partial",
            "tokens": {"accent.primary": "#ff00ff"}
        }
        
        mock_theme_manager.create_theme(new_theme)
        theme = mock_theme_manager.get_theme("partial")
        
        # Should have inherited app.bg from Borg
        assert theme["tokens"]["app.bg"] == "#0a0a0a"
        # But have custom accent
        assert theme["tokens"]["accent.primary"] == "#ff00ff"
    
    def test_cannot_overwrite_builtin(self, mock_theme_manager):
        """Test cannot overwrite builtin theme."""
        fake_borg = {
            "id": "borg",
            "name": "Fake Borg",
            "tokens": {}
        }
        
        result = mock_theme_manager.create_theme(fake_borg)
        assert result is None
    
    def test_duplicate_theme(self, mock_theme_manager):
        """Test duplicating a theme."""
        result = mock_theme_manager.duplicate_theme("borg", "borg-copy", "Borg Copy")
        
        assert result == "borg-copy"
        assert "borg-copy" in mock_theme_manager.get_theme_ids()
        
        copy = mock_theme_manager.get_theme("borg-copy")
        assert copy["name"] == "Borg Copy"
    
    def test_update_custom_theme(self, mock_theme_manager):
        """Test updating a custom theme."""
        # Create theme first
        mock_theme_manager.create_theme({
            "id": "editable",
            "name": "Editable",
            "tokens": {}
        })
        
        # Update it
        result = mock_theme_manager.update_theme("editable", {
            "tokens": {"accent.primary": "#00ffff"}
        })
        
        assert result is True
        theme = mock_theme_manager.get_theme("editable")
        assert theme["tokens"]["accent.primary"] == "#00ffff"
    
    def test_cannot_update_builtin(self, mock_theme_manager):
        """Test cannot update builtin theme."""
        result = mock_theme_manager.update_theme("borg", {
            "tokens": {"accent.primary": "#ffffff"}
        })
        
        assert result is False
    
    def test_delete_custom_theme(self, mock_theme_manager):
        """Test deleting a custom theme."""
        mock_theme_manager.create_theme({
            "id": "deleteme",
            "name": "Delete Me",
            "tokens": {}
        })
        
        result = mock_theme_manager.delete_theme("deleteme")
        
        assert result is True
        assert "deleteme" not in mock_theme_manager.get_theme_ids()
    
    def test_cannot_delete_builtin(self, mock_theme_manager):
        """Test cannot delete builtin theme."""
        result = mock_theme_manager.delete_theme("borg")
        
        assert result is False
        assert "borg" in mock_theme_manager.get_theme_ids()
    
    def test_delete_current_switches_to_borg(self, mock_theme_manager):
        """Test deleting current theme switches to Borg."""
        mock_theme_manager.create_theme({
            "id": "current",
            "name": "Current",
            "tokens": {}
        })
        mock_theme_manager.apply_theme("current")
        
        mock_theme_manager.delete_theme("current")
        
        assert mock_theme_manager.get_current_theme_id() == "borg"


# =============================================================================
# PERSISTENCE TESTS
# =============================================================================

class TestPersistence:
    """Tests for theme state persistence."""
    
    def test_saves_current_theme_id(self, mock_theme_manager, temp_state_file):
        """Test current theme ID is persisted."""
        mock_theme_manager.apply_theme("borg")
        
        assert temp_state_file.exists()
        with open(temp_state_file) as f:
            state = json.load(f)
        
        assert state["currentThemeId"] == "borg"
    
    def test_saves_last_known_good(self, mock_theme_manager, temp_state_file):
        """Test last known good theme is persisted."""
        mock_theme_manager.apply_theme("borg")
        
        with open(temp_state_file) as f:
            state = json.load(f)
        
        assert state["lastKnownGoodTheme"] == "borg"


# =============================================================================
# ROLLBACK TESTS
# =============================================================================

class TestRollback:
    """Tests for theme rollback on failure."""
    
    def test_reset_to_borg(self, mock_theme_manager):
        """Test reset_to_borg works."""
        # Create and apply custom theme
        mock_theme_manager.create_theme({
            "id": "custom",
            "name": "Custom",
            "tokens": {}
        })
        mock_theme_manager.apply_theme("custom")
        
        # Reset
        result = mock_theme_manager.reset_to_borg()
        
        assert result is True
        assert mock_theme_manager.get_current_theme_id() == "borg"
    
    def test_reset_token(self, mock_theme_manager):
        """Test resetting a single token to Borg default."""
        # Create theme with custom accent
        mock_theme_manager.create_theme({
            "id": "resetme",
            "name": "Reset Me",
            "tokens": {"accent.primary": "#ff00ff"}
        })
        
        # Reset accent to Borg default
        result = mock_theme_manager.reset_token("resetme", "accent.primary")
        
        assert result is True
        theme = mock_theme_manager.get_theme("resetme")
        assert theme["tokens"]["accent.primary"] == "#00ff88"  # Borg default


# =============================================================================
# IMPORT/EXPORT TESTS
# =============================================================================

class TestImportExport:
    """Tests for theme import/export."""
    
    def test_export_theme(self, mock_theme_manager, tmp_path):
        """Test exporting a theme to file."""
        export_path = tmp_path / "exported.json"
        
        result = mock_theme_manager.export_theme("borg", str(export_path))
        
        assert result is True
        assert export_path.exists()
        
        with open(export_path) as f:
            exported = json.load(f)
        
        assert exported["id"] == "borg"
        assert "tokens" in exported
    
    def test_import_theme(self, mock_theme_manager, tmp_path):
        """Test importing a theme from file."""
        # Create theme file
        theme_file = tmp_path / "import.json"
        theme_data = {
            "id": "imported",
            "name": "Imported Theme",
            "tokens": {"accent.primary": "#123456"}
        }
        with open(theme_file, 'w') as f:
            json.dump(theme_data, f)
        
        # Import
        theme_id = mock_theme_manager.import_theme(str(theme_file))
        
        assert theme_id == "imported"
        assert "imported" in mock_theme_manager.get_theme_ids()
    
    def test_import_invalid_file(self, mock_theme_manager, tmp_path):
        """Test importing invalid file returns None."""
        invalid_file = tmp_path / "invalid.json"
        with open(invalid_file, 'w') as f:
            f.write("not valid json")
        
        result = mock_theme_manager.import_theme(str(invalid_file))
        
        assert result is None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
