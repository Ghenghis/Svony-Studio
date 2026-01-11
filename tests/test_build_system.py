"""
Tests for the Build System module
"""
import pytest
from pathlib import Path
from src.core.build_system import (
    SWFBuildSystem, BuildConfig, BuildResult, BuildStatus,
    BuildManager, get_build_system
)


class TestSWFBuildSystem:
    """Tests for SWFBuildSystem"""
    
    def test_singleton(self):
        """Test singleton pattern"""
        bs1 = get_build_system()
        bs2 = get_build_system()
        assert bs1 is bs2
    
    def test_create_config(self, temp_dir):
        """Test creating build configuration"""
        build_system = SWFBuildSystem()
        config = build_system.create_config("test_build", "/path/to/source.swf", temp_dir)
        
        assert config.name == "test_build"
        assert config.source_swf == "/path/to/source.swf"
        assert "modified.swf" in config.output_swf
    
    def test_save_load_config(self, temp_dir):
        """Test saving and loading configuration"""
        build_system = SWFBuildSystem()
        config = build_system.create_config("test", "/source.swf", temp_dir)
        config.patches = ["redirect_localhost"]
        
        config_path = str(Path(temp_dir) / "test.build.json")
        build_system.save_config(config, config_path)
        
        loaded = build_system.load_config(config_path)
        
        assert loaded.name == config.name
        assert loaded.patches == config.patches
    
    def test_get_swf_info(self, temp_dir):
        """Test getting SWF information"""
        test_file = Path(temp_dir) / "test.swf"
        # Write a minimal SWF header (FWS signature + version 9)
        test_file.write_bytes(b"FWS\x09\x00\x00\x00\x00")
        
        build_system = SWFBuildSystem()
        info = build_system.get_swf_info(str(test_file))
        
        assert info["version"] == 9
        assert info["size"] > 0
    
    def test_calculate_checksum(self, temp_dir):
        """Test checksum calculation"""
        test_file = Path(temp_dir) / "test.swf"
        test_file.write_bytes(b"test content")
        
        build_system = SWFBuildSystem()
        checksum = build_system._calculate_checksum(str(test_file))
        
        assert len(checksum) == 32  # MD5 hex length
    
    def test_validate_config_missing_source(self, temp_dir):
        """Test validation with missing source"""
        build_system = SWFBuildSystem()
        config = BuildConfig(
            name="test",
            source_swf="/nonexistent.swf",
            output_swf=str(Path(temp_dir) / "output.swf")
        )
        
        with pytest.raises(Exception):
            build_system._validate_config(config)


class TestBuildManager:
    """Tests for BuildManager"""
    
    def test_add_config(self, temp_dir):
        """Test adding configuration"""
        manager = BuildManager(temp_dir)
        config = manager.build_system.create_config("test", "/source.swf", temp_dir)
        
        manager.add_config(config)
        
        assert "test" in manager.configs
        assert (Path(temp_dir) / "builds" / "test.build.json").exists()
    
    def test_load_all_configs(self, temp_dir):
        """Test loading all configurations"""
        manager = BuildManager(temp_dir)
        
        # Create some configs
        for i in range(3):
            config = manager.build_system.create_config(f"test{i}", "/source.swf", temp_dir)
            manager.add_config(config)
        
        # Clear and reload
        manager.configs.clear()
        manager.load_all_configs()
        
        assert len(manager.configs) == 3
