"""
Tests for the SWF Patching module
"""
import pytest
from pathlib import Path
from src.core.patches import (
    SWFPatcher, Patch, PatchType, PatchResult,
    QuickPatchMenu, get_patcher
)


class TestSWFPatcher:
    """Tests for SWFPatcher"""
    
    def test_singleton(self):
        """Test singleton pattern"""
        patcher1 = get_patcher()
        patcher2 = get_patcher()
        assert patcher1 is patcher2
    
    def test_create_backup(self, temp_dir):
        """Test backup creation"""
        test_file = Path(temp_dir) / "test.swf"
        test_file.write_bytes(b"FWS\x09\x00\x00\x00\x00test content")
        
        patcher = SWFPatcher(backup_dir=temp_dir)
        backup_path = patcher.create_backup(str(test_file))
        
        assert backup_path is not None
        assert Path(backup_path).exists()
    
    def test_patch_string(self, temp_dir):
        """Test string patching"""
        test_file = Path(temp_dir) / "test.swf"
        test_file.write_bytes(b"FWS\x09evony.com is the server")
        
        patcher = SWFPatcher()
        result = patcher.patch_string(str(test_file), "evony.com", "localhost", create_backup=False)
        
        assert result.success
        assert result.matches_found == 1
        
        # Verify content changed
        content = test_file.read_bytes()
        assert b"localhost" in content
    
    def test_patch_no_match(self, temp_dir):
        """Test patching when no match found"""
        test_file = Path(temp_dir) / "test.swf"
        test_file.write_bytes(b"FWS\x09no matching content")
        
        patcher = SWFPatcher()
        result = patcher.patch_string(str(test_file), "notfound", "replacement", create_backup=False)
        
        assert not result.success
        assert result.matches_found == 0
    
    def test_find_strings(self, temp_dir):
        """Test string extraction"""
        test_file = Path(temp_dir) / "test.swf"
        test_file.write_bytes(b"FWS\x09\x00hello world\x00test string\x00")
        
        patcher = SWFPatcher()
        strings = patcher.find_strings(str(test_file), min_length=4)
        
        assert "hello world" in strings
        assert "test string" in strings
    
    def test_find_urls(self, temp_dir):
        """Test URL extraction"""
        test_file = Path(temp_dir) / "test.swf"
        test_file.write_bytes(b"FWS\x09http://evony.com/api https://test.com/path")
        
        patcher = SWFPatcher()
        urls = patcher.find_urls(str(test_file))
        
        assert len(urls) >= 1


class TestQuickPatchMenu:
    """Tests for QuickPatchMenu"""
    
    def test_get_presets(self):
        """Test getting preset names"""
        menu = QuickPatchMenu()
        presets = menu.get_preset_names()
        
        assert len(presets) > 0
        assert "redirect_localhost" in presets
    
    def test_get_preset_info(self):
        """Test getting preset information"""
        menu = QuickPatchMenu()
        info = menu.get_preset_info("redirect_localhost")
        
        assert info is not None
        assert "name" in info
        assert "description" in info
        assert "patches" in info
    
    def test_apply_preset(self, temp_dir):
        """Test applying a preset"""
        test_file = Path(temp_dir) / "test.swf"
        test_file.write_bytes(b"FWS\x09connect to evony.com server")
        
        menu = QuickPatchMenu()
        results = menu.apply_preset(str(test_file), "redirect_localhost")
        
        assert len(results) > 0
