"""
Tests for Flash Asset Studio Module
"""
import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestAssetLibrary:
    """Tests for AssetLibrary"""
    
    def test_import(self):
        """Test AssetLibrary can be imported"""
        from src.flash.asset_library import AssetLibrary, get_asset_library
        assert AssetLibrary is not None
        
    def test_singleton(self):
        """Test singleton pattern"""
        from src.flash.asset_library import get_asset_library
        lib1 = get_asset_library()
        lib2 = get_asset_library()
        assert lib1 is lib2
        
    def test_asset_category(self):
        """Test AssetCategory enum"""
        from src.flash.asset_library import AssetCategory
        assert AssetCategory.BUTTON is not None
        assert AssetCategory.ICON is not None
        assert AssetCategory.SPRITE is not None
        
    def test_asset_source(self):
        """Test AssetSource enum"""
        from src.flash.asset_library import AssetSource
        assert AssetSource.EVONY_CLIENT is not None
        assert AssetSource.AUTOEVONY is not None
        
    def test_asset_info(self):
        """Test AssetInfo creation"""
        from src.flash.asset_library import AssetInfo, AssetCategory, AssetSource
        asset = AssetInfo(
            asset_id="test123",
            name="TestButton",
            category=AssetCategory.BUTTON,
            source=AssetSource.CUSTOM,
            file_path="/path/to/button.png",
        )
        assert asset.asset_id == "test123"
        assert asset.category == AssetCategory.BUTTON
        
    def test_add_and_get_asset(self):
        """Test adding and retrieving assets"""
        from src.flash.asset_library import AssetLibrary, AssetInfo, AssetCategory, AssetSource
        lib = AssetLibrary()
        
        asset = AssetInfo(
            asset_id="btn001",
            name="OrangeButton",
            category=AssetCategory.BUTTON,
            source=AssetSource.AUTOEVONY,
            file_path="/assets/btn_orange.png",
        )
        
        lib.add_asset(asset)
        retrieved = lib.get_asset("btn001")
        assert retrieved is not None
        assert retrieved.name == "OrangeButton"
        
    def test_search_assets(self):
        """Test asset search"""
        from src.flash.asset_library import AssetLibrary, AssetInfo, AssetCategory, AssetSource
        lib = AssetLibrary()
        
        lib.add_asset(AssetInfo(
            asset_id="icon1",
            name="AttackIcon",
            category=AssetCategory.ICON,
            source=AssetSource.EVONY_CLIENT,
            file_path="/assets/attack.png",
        ))
        
        results = lib.search(query="attack", category=AssetCategory.ICON)
        assert len(results) >= 1
        
    def test_get_statistics(self):
        """Test getting library statistics"""
        from src.flash.asset_library import AssetLibrary
        lib = AssetLibrary()
        stats = lib.get_statistics()
        assert "total_assets" in stats
        assert "by_category" in stats


class TestTemplateSystem:
    """Tests for TemplateManager"""
    
    def test_import(self):
        """Test TemplateManager can be imported"""
        from src.flash.template_system import TemplateManager, get_template_manager
        assert TemplateManager is not None
        
    def test_singleton(self):
        """Test singleton pattern"""
        from src.flash.template_system import get_template_manager
        tm1 = get_template_manager()
        tm2 = get_template_manager()
        assert tm1 is tm2
        
    def test_template_type(self):
        """Test TemplateType enum"""
        from src.flash.template_system import TemplateType
        assert TemplateType.BUTTON is not None
        assert TemplateType.TAB is not None
        assert TemplateType.MENU is not None
        
    def test_button_style(self):
        """Test ButtonStyle enum"""
        from src.flash.template_system import ButtonStyle
        assert ButtonStyle.ORANGE is not None
        assert ButtonStyle.BLUE is not None
        
    def test_builtin_templates_loaded(self):
        """Test that built-in templates are loaded"""
        from src.flash.template_system import TemplateManager
        tm = TemplateManager()
        templates = tm.get_all_templates()
        assert len(templates) >= 5  # At least 5 built-in templates
        
    def test_get_template(self):
        """Test getting a template by ID"""
        from src.flash.template_system import TemplateManager
        tm = TemplateManager()
        template = tm.get_template("button_standard")
        assert template is not None
        assert template.name == "Standard Button"
        
    def test_generate_button(self):
        """Test button code generation"""
        from src.flash.template_system import TemplateManager
        tm = TemplateManager()
        result = tm.generate_button(
            name="myBtn",
            label="Click Me",
            handler="onMyBtnClick"
        )
        assert result is not None
        assert "actionscript" in result
        assert "myBtn" in result["actionscript"]
        
    def test_generate_tab(self):
        """Test tab code generation"""
        from src.flash.template_system import TemplateManager
        tm = TemplateManager()
        result = tm.generate_tab(
            name="webView",
            label="Web View"
        )
        assert result is not None
        assert "webView" in result["actionscript"]
        
    def test_create_feature(self):
        """Test creating a feature from template"""
        from src.flash.template_system import TemplateManager
        tm = TemplateManager()
        result = tm.create_feature("button_standard", {
            "name": "testBtn",
            "label": "Test"
        })
        assert result is not None


class TestSWFPatcher:
    """Tests for SWFPatcher"""
    
    def test_import(self):
        """Test SWFPatcher can be imported"""
        from src.flash.swf_patcher import SWFPatcher, get_swf_patcher
        assert SWFPatcher is not None
        
    def test_singleton(self):
        """Test singleton pattern"""
        from src.flash.swf_patcher import get_swf_patcher
        p1 = get_swf_patcher()
        p2 = get_swf_patcher()
        assert p1 is p2
        
    def test_patch_type(self):
        """Test PatchType enum"""
        from src.flash.swf_patcher import PatchType
        assert PatchType.REPLACE_ASSET is not None
        assert PatchType.INJECT_SCRIPT is not None
        
    def test_patch_operation(self):
        """Test PatchOperation creation"""
        from src.flash.swf_patcher import PatchOperation, PatchType
        patch = PatchOperation(
            patch_id="p001",
            patch_type=PatchType.REPLACE_ASSET,
            target="123",
            data={"new_asset": "/path/to/new.png"},
            description="Replace button image"
        )
        assert patch.patch_id == "p001"
        assert patch.applied == False
        
    def test_patcher_initialization(self):
        """Test patcher initializes correctly"""
        from src.flash.swf_patcher import SWFPatcher
        patcher = SWFPatcher()
        # May or may not have FFDEC available
        assert patcher.work_dir.exists()
        
    def test_create_backup(self):
        """Test backup creation (with temp file)"""
        from src.flash.swf_patcher import SWFPatcher
        import tempfile
        import os
        
        patcher = SWFPatcher()
        
        # Create a temp file to backup
        with tempfile.NamedTemporaryFile(suffix=".swf", delete=False) as f:
            f.write(b"test swf content")
            temp_path = f.name
            
        try:
            backup = patcher.create_backup(temp_path)
            if backup:
                assert Path(backup).exists()
                # Cleanup backup
                Path(backup).unlink()
                Path(backup).parent.rmdir()
        finally:
            os.unlink(temp_path)


class TestFlashModuleIntegration:
    """Integration tests for Flash module"""
    
    def test_all_imports(self):
        """Test all Flash module exports"""
        from src.flash import (
            AssetLibrary,
            AssetCategory,
            AssetInfo,
            get_asset_library,
            TemplateManager,
            FeatureTemplate,
            TemplateType,
            get_template_manager,
            SWFPatcher,
            PatchOperation,
            get_swf_patcher,
        )
        
        assert all([
            AssetLibrary, AssetCategory, AssetInfo, get_asset_library,
            TemplateManager, FeatureTemplate, TemplateType, get_template_manager,
            SWFPatcher, PatchOperation, get_swf_patcher,
        ])
        
    def test_template_with_asset(self):
        """Test using template with asset reference"""
        from src.flash import (
            get_asset_library, get_template_manager,
            AssetInfo, AssetCategory, AssetSource
        )
        
        lib = get_asset_library()
        tm = get_template_manager()
        
        # Add an icon asset
        lib.add_asset(AssetInfo(
            asset_id="web_icon",
            name="WebViewIcon",
            category=AssetCategory.ICON,
            source=AssetSource.CUSTOM,
            file_path="/assets/web.png",
        ))
        
        # Generate a button referencing the icon
        result = tm.generate_button(
            name="webBtn",
            label="Web",
            handler="onWebClick"
        )
        
        assert result is not None
        
    def test_webview_template(self):
        """Test WebView button template specifically"""
        from src.flash import get_template_manager
        
        tm = get_template_manager()
        template = tm.get_template("button_webview")
        
        assert template is not None
        assert "WebView" in template.name
        
        result = tm.create_feature("button_webview", {
            "name": "browserBtn",
            "url": "https://evony.com",
            "width": 800,
            "height": 600
        })
        
        assert result is not None
        assert "browserBtn" in result["actionscript"]
