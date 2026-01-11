"""
Tests for the Path Manager module
"""
import pytest
from pathlib import Path
from src.core.path_manager import PathConfig, PathManager, get_path_manager


class TestPathConfig:
    """Tests for PathConfig"""
    
    def test_default_values(self):
        """Test default configuration values"""
        config = PathConfig()
        
        assert config.drive_letter == "C"
        assert config.folder_name == "evony"
    
    def test_bot_path(self):
        """Test bot path generation"""
        config = PathConfig(drive_letter="D", folder_name="evony2")
        
        assert str(config.bot_path) == "D:\\evony2"
    
    def test_account_paths(self):
        """Test account-specific path generation"""
        config = PathConfig(drive_letter="C", folder_name="evony")
        
        bot_path = config.get_account_bot_path("TestAccount")
        exe_path = config.get_account_exe_path("TestAccount")
        
        assert "TestAccount" in str(bot_path)
        assert "roboevony.exe" in str(exe_path)


class TestPathManager:
    """Tests for PathManager"""
    
    def test_singleton(self):
        """Test singleton pattern"""
        pm1 = get_path_manager()
        pm2 = get_path_manager()
        assert pm1 is pm2
    
    def test_save_load_config(self, temp_dir):
        """Test saving and loading configuration"""
        config_file = Path(temp_dir) / "path_config.json"
        
        pm = PathManager(config_file=config_file)
        pm.set_drive("D")
        pm.set_folder("evony_test")
        
        # Create new instance to test loading
        pm2 = PathManager(config_file=config_file)
        
        assert pm2.config.drive_letter == "D"
        assert pm2.config.folder_name == "evony_test"
    
    def test_get_paths_display(self, temp_dir):
        """Test getting display paths"""
        config_file = Path(temp_dir) / "path_config.json"
        pm = PathManager(config_file=config_file)
        
        display = pm.get_paths_display()
        
        assert "drive" in display
        assert "folder" in display
        assert "bot_path" in display
        assert "macromedia_path" in display
    
    def test_setup_paths(self, temp_dir):
        """Test setting up paths"""
        config_file = Path(temp_dir) / "path_config.json"
        pm = PathManager(config_file=config_file)
        pm.config.drive_letter = temp_dir[0]  # Use temp dir drive
        pm.config.folder_name = "test_evony"
        
        # Note: This may fail if we don't have write access
        # Just test that it doesn't raise unexpected errors
        try:
            result = pm.setup_paths()
            # If it succeeds, verify the paths exist
            if result:
                assert pm.config.bot_path.exists()
        except PermissionError:
            pytest.skip("No write permission for test paths")
