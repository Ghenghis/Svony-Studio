"""
Svony Studio - Theme Manager
Handles theme loading, validation, persistence, and atomic application.

Key features:
- Atomic theme application (all-or-nothing)
- Strict schema validation
- Automatic rollback to lastKnownGoodTheme on failure
- Persistence of custom themes and preferences
"""
import os
import json
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from datetime import datetime
import threading

from .theme_contract import (
    THEME_TOKENS,
    validate_theme,
    merge_with_defaults,
    check_contrast_warnings,
    ValidationResult,
)
from .token_mapping import (
    get_ctk_colors,
    get_ttk_style_map,
    apply_theme_to_root,
    set_resolver_tokens,
)


# =============================================================================
# THEME STORAGE
# =============================================================================

@dataclass
class ThemeState:
    """Persistent theme state."""
    currentThemeId: str = "borg"
    customThemes: Dict[str, Dict] = field(default_factory=dict)
    lastKnownGoodTheme: str = "borg"
    lastModified: str = ""


def get_themes_dir() -> Path:
    """Get the themes directory path."""
    return Path(__file__).parent / "themes"


def get_user_themes_dir() -> Path:
    """Get user themes directory in AppData."""
    appdata = os.environ.get("APPDATA", os.path.expanduser("~"))
    user_dir = Path(appdata) / "SvonyStudio" / "themes"
    user_dir.mkdir(parents=True, exist_ok=True)
    return user_dir


def get_state_file() -> Path:
    """Get theme state file path."""
    appdata = os.environ.get("APPDATA", os.path.expanduser("~"))
    state_dir = Path(appdata) / "SvonyStudio"
    state_dir.mkdir(parents=True, exist_ok=True)
    return state_dir / "theme_state.json"


# =============================================================================
# THEME MANAGER
# =============================================================================

class ThemeManager:
    """
    Central theme management system.
    
    Responsibilities:
    - Load built-in and custom themes
    - Validate themes against contract
    - Apply themes atomically
    - Persist theme preferences
    - Rollback on invalid themes
    """
    
    def __init__(self):
        self._lock = threading.Lock()
        self._themes: Dict[str, Dict] = {}
        self._state = ThemeState()
        self._current_tokens: Dict[str, Any] = {}
        self._listeners: List[Callable[[Dict], None]] = []
        self._root_widget = None
        
        # Load state and themes
        self._load_state()
        self._load_builtin_themes()
        self._load_user_themes()
        
        # Ensure Borg theme is always available
        if "borg" not in self._themes:
            raise RuntimeError("Borg theme not found - theme system corrupted")
    
    # -------------------------------------------------------------------------
    # Theme Loading
    # -------------------------------------------------------------------------
    
    def _load_builtin_themes(self) -> None:
        """Load built-in themes from the themes directory."""
        themes_dir = get_themes_dir()
        if not themes_dir.exists():
            return
        
        for theme_file in themes_dir.glob("*.theme.json"):
            try:
                with open(theme_file, 'r', encoding='utf-8') as f:
                    theme = json.load(f)
                
                result = validate_theme(theme, strict=True)
                if result.valid and result.normalized_theme:
                    theme_id = result.normalized_theme["id"]
                    self._themes[theme_id] = result.normalized_theme
                    self._themes[theme_id]["_builtin"] = True
            except Exception as e:
                print(f"Warning: Failed to load theme {theme_file}: {e}")
    
    def _load_user_themes(self) -> None:
        """Load user-created themes from AppData."""
        user_dir = get_user_themes_dir()
        
        for theme_file in user_dir.glob("*.theme.json"):
            try:
                with open(theme_file, 'r', encoding='utf-8') as f:
                    theme = json.load(f)
                
                result = validate_theme(theme, strict=True)
                if result.valid and result.normalized_theme:
                    theme_id = result.normalized_theme["id"]
                    # Don't overwrite builtins
                    if theme_id not in self._themes or not self._themes[theme_id].get("_builtin"):
                        self._themes[theme_id] = result.normalized_theme
                        self._themes[theme_id]["_builtin"] = False
            except Exception as e:
                print(f"Warning: Failed to load user theme {theme_file}: {e}")
        
        # Also load from state (in-memory custom themes)
        for theme_id, theme in self._state.customThemes.items():
            if theme_id not in self._themes:
                self._themes[theme_id] = theme
                self._themes[theme_id]["_builtin"] = False
    
    def _load_state(self) -> None:
        """Load persisted theme state."""
        state_file = get_state_file()
        if state_file.exists():
            try:
                with open(state_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                self._state = ThemeState(
                    currentThemeId=data.get("currentThemeId", "borg"),
                    customThemes=data.get("customThemes", {}),
                    lastKnownGoodTheme=data.get("lastKnownGoodTheme", "borg"),
                    lastModified=data.get("lastModified", ""),
                )
            except Exception as e:
                print(f"Warning: Failed to load theme state: {e}")
                self._state = ThemeState()
    
    def _save_state(self) -> None:
        """Persist theme state."""
        state_file = get_state_file()
        try:
            self._state.lastModified = datetime.now().isoformat()
            data = {
                "currentThemeId": self._state.currentThemeId,
                "customThemes": self._state.customThemes,
                "lastKnownGoodTheme": self._state.lastKnownGoodTheme,
                "lastModified": self._state.lastModified,
            }
            with open(state_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"Warning: Failed to save theme state: {e}")
    
    # -------------------------------------------------------------------------
    # Theme Access
    # -------------------------------------------------------------------------
    
    def get_theme_ids(self) -> List[str]:
        """Get list of available theme IDs."""
        return list(self._themes.keys())
    
    def get_theme(self, theme_id: str) -> Optional[Dict]:
        """Get a theme by ID."""
        return self._themes.get(theme_id)
    
    def get_current_theme_id(self) -> str:
        """Get the current theme ID."""
        return self._state.currentThemeId
    
    def get_current_theme(self) -> Dict:
        """Get the current theme."""
        return self._themes.get(self._state.currentThemeId, self._themes["borg"])
    
    def get_current_tokens(self) -> Dict[str, Any]:
        """Get current theme tokens."""
        return self._current_tokens.copy()
    
    def get_borg_theme(self) -> Dict:
        """Get the default Borg theme."""
        return self._themes["borg"]
    
    def is_builtin(self, theme_id: str) -> bool:
        """Check if a theme is built-in."""
        theme = self._themes.get(theme_id)
        return theme.get("_builtin", False) if theme else False
    
    # -------------------------------------------------------------------------
    # Theme Validation
    # -------------------------------------------------------------------------
    
    def validate_theme(self, theme: Dict, strict: bool = True) -> ValidationResult:
        """Validate a theme against the contract."""
        return validate_theme(theme, strict)
    
    def validate_and_normalize(self, theme: Dict) -> Optional[Dict]:
        """
        Validate and normalize a theme.
        Returns normalized theme or None if invalid.
        """
        result = validate_theme(theme, strict=True)
        if result.valid:
            return result.normalized_theme
        return None
    
    # -------------------------------------------------------------------------
    # Theme Application (Atomic)
    # -------------------------------------------------------------------------
    
    def set_root_widget(self, root_widget) -> None:
        """Set the root widget for theme application."""
        self._root_widget = root_widget
    
    def add_listener(self, callback: Callable[[Dict], None]) -> None:
        """Add a theme change listener."""
        self._listeners.append(callback)
    
    def remove_listener(self, callback: Callable[[Dict], None]) -> None:
        """Remove a theme change listener."""
        if callback in self._listeners:
            self._listeners.remove(callback)
    
    def _notify_listeners(self, tokens: Dict) -> None:
        """Notify all listeners of theme change."""
        for listener in self._listeners:
            try:
                listener(tokens)
            except Exception as e:
                print(f"Warning: Theme listener error: {e}")
    
    def apply_theme(self, theme_id: str) -> bool:
        """
        Apply a theme by ID.
        
        This is an ATOMIC operation:
        - If the theme is invalid, no changes are made
        - If application fails, rollback to lastKnownGoodTheme
        
        Returns: True if successful, False otherwise
        """
        with self._lock:
            # Get the theme
            theme = self._themes.get(theme_id)
            if not theme:
                print(f"Theme not found: {theme_id}")
                return False
            
            # Validate
            result = validate_theme(theme, strict=True)
            if not result.valid:
                print(f"Theme validation failed: {result.errors}")
                return False
            
            # Store previous state for rollback
            previous_theme_id = self._state.currentThemeId
            previous_tokens = self._current_tokens.copy()
            
            try:
                # Apply tokens
                tokens = result.normalized_theme["tokens"]
                self._current_tokens = tokens
                
                # Update resolver
                set_resolver_tokens(tokens)
                
                # Apply to root widget if available
                if self._root_widget:
                    apply_theme_to_root(self._root_widget, tokens)
                
                # Notify listeners
                self._notify_listeners(tokens)
                
                # Update state
                self._state.currentThemeId = theme_id
                self._state.lastKnownGoodTheme = theme_id
                self._save_state()
                
                return True
                
            except Exception as e:
                print(f"Theme application failed: {e}")
                
                # Rollback
                self._current_tokens = previous_tokens
                set_resolver_tokens(previous_tokens)
                
                if self._root_widget and previous_tokens:
                    try:
                        apply_theme_to_root(self._root_widget, previous_tokens)
                    except:
                        pass
                
                # Revert to last known good
                self._revert_to_last_known_good()
                return False
    
    def _revert_to_last_known_good(self) -> None:
        """Revert to the last known good theme."""
        fallback_id = self._state.lastKnownGoodTheme
        if fallback_id not in self._themes:
            fallback_id = "borg"
        
        theme = self._themes[fallback_id]
        tokens = theme.get("tokens", {})
        
        self._current_tokens = tokens
        set_resolver_tokens(tokens)
        
        if self._root_widget:
            try:
                apply_theme_to_root(self._root_widget, tokens)
            except:
                pass
        
        self._state.currentThemeId = fallback_id
        self._notify_listeners(tokens)
    
    def apply_current(self) -> bool:
        """Apply the current theme (useful on startup)."""
        return self.apply_theme(self._state.currentThemeId)
    
    # -------------------------------------------------------------------------
    # Theme CRUD Operations
    # -------------------------------------------------------------------------
    
    def create_theme(self, theme: Dict) -> Optional[str]:
        """
        Create a new custom theme.
        Returns theme ID if successful, None otherwise.
        """
        # Merge with defaults to ensure completeness
        borg = self._themes["borg"]
        merged = merge_with_defaults(theme, borg)
        
        # Validate
        result = validate_theme(merged, strict=True)
        if not result.valid:
            print(f"Theme validation failed: {result.errors}")
            return None
        
        normalized = result.normalized_theme
        theme_id = normalized["id"]
        
        # Check for ID collision with builtins
        if theme_id in self._themes and self._themes[theme_id].get("_builtin"):
            print(f"Cannot overwrite builtin theme: {theme_id}")
            return None
        
        # Store
        normalized["_builtin"] = False
        self._themes[theme_id] = normalized
        self._state.customThemes[theme_id] = normalized
        
        # Save to user themes directory
        self._save_user_theme(normalized)
        self._save_state()
        
        return theme_id
    
    def update_theme(self, theme_id: str, updates: Dict) -> bool:
        """
        Update an existing custom theme.
        Cannot update builtin themes.
        """
        if theme_id not in self._themes:
            return False
        
        if self._themes[theme_id].get("_builtin"):
            print(f"Cannot modify builtin theme: {theme_id}")
            return False
        
        # Merge updates
        current = self._themes[theme_id].copy()
        current_tokens = current.get("tokens", {}).copy()
        
        if "tokens" in updates:
            current_tokens.update(updates["tokens"])
        
        current["tokens"] = current_tokens
        current["name"] = updates.get("name", current.get("name"))
        current["description"] = updates.get("description", current.get("description", ""))
        
        # Validate
        result = validate_theme(current, strict=True)
        if not result.valid:
            print(f"Theme validation failed: {result.errors}")
            return False
        
        # Store
        normalized = result.normalized_theme
        normalized["_builtin"] = False
        self._themes[theme_id] = normalized
        self._state.customThemes[theme_id] = normalized
        
        # Save
        self._save_user_theme(normalized)
        self._save_state()
        
        # Re-apply if current
        if self._state.currentThemeId == theme_id:
            self.apply_theme(theme_id)
        
        return True
    
    def duplicate_theme(self, source_id: str, new_id: str, new_name: str) -> Optional[str]:
        """Duplicate an existing theme with a new ID and name."""
        source = self._themes.get(source_id)
        if not source:
            return None
        
        new_theme = {
            "id": new_id,
            "name": new_name,
            "description": f"Based on {source.get('name', source_id)}",
            "tokens": source.get("tokens", {}).copy(),
        }
        
        return self.create_theme(new_theme)
    
    def delete_theme(self, theme_id: str) -> bool:
        """Delete a custom theme. Cannot delete builtin themes."""
        if theme_id not in self._themes:
            return False
        
        if self._themes[theme_id].get("_builtin"):
            print(f"Cannot delete builtin theme: {theme_id}")
            return False
        
        # Switch to Borg if deleting current
        if self._state.currentThemeId == theme_id:
            self.apply_theme("borg")
        
        # Remove
        del self._themes[theme_id]
        if theme_id in self._state.customThemes:
            del self._state.customThemes[theme_id]
        
        # Delete file
        user_dir = get_user_themes_dir()
        theme_file = user_dir / f"{theme_id}.theme.json"
        if theme_file.exists():
            theme_file.unlink()
        
        self._save_state()
        return True
    
    def _save_user_theme(self, theme: Dict) -> None:
        """Save a theme to the user themes directory."""
        user_dir = get_user_themes_dir()
        theme_id = theme["id"]
        theme_file = user_dir / f"{theme_id}.theme.json"
        
        # Remove internal fields before saving
        save_theme = {k: v for k, v in theme.items() if not k.startswith("_")}
        
        with open(theme_file, 'w', encoding='utf-8') as f:
            json.dump(save_theme, f, indent=2)
    
    # -------------------------------------------------------------------------
    # Import/Export
    # -------------------------------------------------------------------------
    
    def export_theme(self, theme_id: str, filepath: str) -> bool:
        """Export a theme to a JSON file."""
        theme = self._themes.get(theme_id)
        if not theme:
            return False
        
        # Remove internal fields
        export_theme = {k: v for k, v in theme.items() if not k.startswith("_")}
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(export_theme, f, indent=2)
            return True
        except Exception as e:
            print(f"Export failed: {e}")
            return False
    
    def import_theme(self, filepath: str) -> Optional[str]:
        """Import a theme from a JSON file. Returns theme ID if successful."""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                theme = json.load(f)
            return self.create_theme(theme)
        except Exception as e:
            print(f"Import failed: {e}")
            return None
    
    # -------------------------------------------------------------------------
    # Reset
    # -------------------------------------------------------------------------
    
    def reset_to_borg(self) -> bool:
        """Reset to the default Borg theme."""
        return self.apply_theme("borg")
    
    def reset_token(self, theme_id: str, token: str) -> bool:
        """Reset a single token to its Borg default value."""
        if theme_id not in self._themes:
            return False
        
        if self._themes[theme_id].get("_builtin"):
            return False
        
        borg_tokens = self._themes["borg"].get("tokens", {})
        if token not in borg_tokens:
            return False
        
        return self.update_theme(theme_id, {"tokens": {token: borg_tokens[token]}})


# =============================================================================
# SINGLETON
# =============================================================================

_theme_manager: Optional[ThemeManager] = None


def get_theme_manager() -> ThemeManager:
    """Get the global ThemeManager instance."""
    global _theme_manager
    if _theme_manager is None:
        _theme_manager = ThemeManager()
    return _theme_manager


def init_theme_system(root_widget=None) -> ThemeManager:
    """Initialize the theme system with an optional root widget."""
    manager = get_theme_manager()
    if root_widget:
        manager.set_root_widget(root_widget)
    manager.apply_current()
    return manager
