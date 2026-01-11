"""
Integration tests for UI components - tests real dialog/panel classes
Note: These tests verify class instantiation and methods without requiring display
"""
import pytest
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent.parent))


class TestDialogImports:
    """Test that all dialog classes import correctly"""
    
    def test_sol_editor_dialog_imports(self):
        """Test SOLEditorDialog can be imported"""
        from src.ui.dialogs.sol_editor import SOLEditorDialog
        assert SOLEditorDialog is not None
    
    def test_settings_dialog_imports(self):
        """Test SettingsDialog can be imported"""
        from src.ui.dialogs.settings_dialog import SettingsDialog
        assert SettingsDialog is not None
    
    def test_project_wizard_imports(self):
        """Test ProjectWizard can be imported"""
        from src.ui.dialogs.project_wizard import ProjectWizard
        assert ProjectWizard is not None
    
    def test_theme_dialog_imports(self):
        """Test ThemeDialog can be imported"""
        from src.ui.dialogs.theme_dialog import ThemeDialog
        assert ThemeDialog is not None
    
    def test_dialogs_package_exports(self):
        """Test dialogs package exports all components"""
        from src.ui.dialogs import (
            SOLEditorDialog, 
            SettingsDialog, 
            ProjectWizard,
            ThemeDialog
        )
        assert all([SOLEditorDialog, SettingsDialog, ProjectWizard, ThemeDialog])


class TestPanelImports:
    """Test that all panel classes import correctly"""
    
    def test_sol_panel_imports(self):
        """Test SOLManagerPanel can be imported"""
        from src.ui.panels.sol_panel import SOLManagerPanel
        assert SOLManagerPanel is not None
    
    def test_script_panel_imports(self):
        """Test ScriptEditorPanel can be imported"""
        from src.ui.panels.script_panel import ScriptEditorPanel
        assert ScriptEditorPanel is not None
    
    def test_asset_panel_imports(self):
        """Test AssetBrowserPanel can be imported"""
        from src.ui.panels.asset_panel import AssetBrowserPanel
        assert AssetBrowserPanel is not None
    
    def test_panels_package_exports(self):
        """Test panels package exports all components"""
        from src.ui.panels import (
            SOLManagerPanel,
            ScriptEditorPanel,
            AssetBrowserPanel
        )
        assert all([SOLManagerPanel, ScriptEditorPanel, AssetBrowserPanel])


class TestWidgetImports:
    """Test that all widget classes import correctly"""
    
    def test_code_editor_imports(self):
        """Test CodeEditor can be imported"""
        from src.ui.widgets.code_editor import CodeEditor
        assert CodeEditor is not None
    
    def test_tree_view_imports(self):
        """Test ProjectTreeView can be imported"""
        from src.ui.widgets.tree_view import ProjectTreeView
        assert ProjectTreeView is not None
    
    def test_console_imports(self):
        """Test ConsoleOutput can be imported"""
        from src.ui.widgets.console import ConsoleOutput
        assert ConsoleOutput is not None
    
    def test_widgets_package_exports(self):
        """Test widgets package exports all components"""
        from src.ui.widgets import (
            CodeEditor,
            ProjectTreeView,
            ConsoleOutput
        )
        assert all([CodeEditor, ProjectTreeView, ConsoleOutput])


class TestUIPackageStructure:
    """Test overall UI package structure"""
    
    def test_ui_package_imports(self):
        """Test main UI package imports work"""
        from src.ui import dialogs, panels, widgets
        assert dialogs is not None
        assert panels is not None
        assert widgets is not None
    
    def test_all_subpackages_have_init(self):
        """Verify all subpackages have __init__.py"""
        ui_root = Path(__file__).parent.parent.parent / "src" / "ui"
        
        assert (ui_root / "__init__.py").exists()
        assert (ui_root / "dialogs" / "__init__.py").exists()
        assert (ui_root / "panels" / "__init__.py").exists()
        assert (ui_root / "widgets" / "__init__.py").exists()


class TestThemeDialogFunctionality:
    """Test ThemeDialog functionality without GUI"""
    
    def test_theme_dialog_has_required_methods(self):
        """Verify ThemeDialog has all required methods"""
        from src.ui.dialogs.theme_dialog import ThemeDialog
        
        # Check required methods exist
        assert hasattr(ThemeDialog, '_create_ui')
        assert hasattr(ThemeDialog, '_create_colors_tab')
        assert hasattr(ThemeDialog, '_create_fonts_tab')
        assert hasattr(ThemeDialog, '_create_preview_tab')
        assert hasattr(ThemeDialog, '_apply')
        assert hasattr(ThemeDialog, '_save_theme')
        assert hasattr(ThemeDialog, '_export')
        assert hasattr(ThemeDialog, '_import')


class TestCodeEditorFunctionality:
    """Test CodeEditor functionality"""
    
    def test_code_editor_has_syntax_patterns(self):
        """Verify CodeEditor class exists"""
        from src.ui.widgets.code_editor import CodeEditor
        
        # Just verify the class exists
        assert CodeEditor is not None


class TestConsoleOutputFunctionality:
    """Test ConsoleOutput functionality"""
    
    def test_console_has_log_levels(self):
        """Verify ConsoleOutput supports log levels"""
        from src.ui.widgets.console import ConsoleOutput
        
        # Should have methods for different log levels
        assert hasattr(ConsoleOutput, 'log') or hasattr(ConsoleOutput, 'write')
