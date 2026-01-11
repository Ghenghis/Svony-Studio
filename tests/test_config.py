"""
Tests for Config module
"""
import pytest
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from src.core.config import Config


class TestConfig:
    """Test Config class"""
    
    def test_default_values(self, temp_dir):
        """Test default configuration values"""
        config_path = Path(temp_dir) / "config.json"
        config = Config(str(config_path))
        
        assert config.get("appearance") == "dark"
        assert config.get("auto_scan_sols") == True
        assert config.get("max_recent") == 10
        assert config.get("editor_font") == "Consolas"
    
    def test_get_nonexistent_key(self, temp_dir):
        """Test getting non-existent key returns default"""
        config_path = Path(temp_dir) / "config.json"
        config = Config(str(config_path))
        
        result = config.get("nonexistent", "default_value")
        assert result == "default_value"
    
    def test_set_value(self, temp_dir):
        """Test setting configuration value"""
        config_path = Path(temp_dir) / "config.json"
        config = Config(str(config_path))
        
        config.set("test_key", "test_value")
        assert config.get("test_key") == "test_value"
    
    def test_save_and_load(self, temp_dir):
        """Test saving and loading configuration"""
        config_path = Path(temp_dir) / "config.json"
        config = Config(str(config_path))
        
        # Set custom values
        config.set("custom_setting", "custom_value")
        config.set("ffdec_path", "C:/ffdec/ffdec.bat")
        config.save()
        
        # Load in new instance
        config2 = Config(str(config_path))
        assert config2.get("custom_setting") == "custom_value"
        assert config2.get("ffdec_path") == "C:/ffdec/ffdec.bat"
    
    def test_add_recent_project(self, temp_dir):
        """Test adding recent projects"""
        config_path = Path(temp_dir) / "config.json"
        config = Config(str(config_path))
        
        config.add_recent_project("project1.svony")
        config.add_recent_project("project2.svony")
        
        recent = config.get_recent_projects()
        assert len(recent) == 2
        assert recent[0] == "project2.svony"  # Most recent first
        assert recent[1] == "project1.svony"
    
    def test_add_duplicate_recent_project(self, temp_dir):
        """Test adding duplicate moves to front"""
        config_path = Path(temp_dir) / "config.json"
        config = Config(str(config_path))
        
        config.add_recent_project("project1.svony")
        config.add_recent_project("project2.svony")
        config.add_recent_project("project1.svony")  # Add again
        
        recent = config.get_recent_projects()
        assert len(recent) == 2
        assert recent[0] == "project1.svony"  # Now first
    
    def test_max_recent_limit(self, temp_dir):
        """Test recent projects respects max limit"""
        config_path = Path(temp_dir) / "config.json"
        config = Config(str(config_path))
        
        # Add more than max_recent
        for i in range(15):
            config.add_recent_project(f"project{i}.svony")
        
        recent = config.get_recent_projects()
        assert len(recent) == config.get("max_recent")
    
    def test_add_recent_file(self, temp_dir):
        """Test adding recent files"""
        config_path = Path(temp_dir) / "config.json"
        config = Config(str(config_path))
        
        config.add_recent_file("test.swf")
        config.add_recent_file("another.swf")
        
        recent = config.get_recent_files()
        assert len(recent) == 2
        assert recent[0] == "another.swf"
    
    def test_config_creates_directory(self, temp_dir):
        """Test config creates parent directory if needed"""
        config_path = Path(temp_dir) / "subdir" / "config.json"
        config = Config(str(config_path))
        
        config.set("test", "value")
        config.save()
        
        assert config_path.exists()
