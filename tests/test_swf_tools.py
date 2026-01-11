"""
Tests for SWF Tools module
"""
import pytest
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from src.core.swf_tools import FFDecWrapper, SWFToolsWrapper


class TestFFDecWrapper:
    """Test FFDecWrapper class"""
    
    def test_instantiation_no_path(self):
        """Test FFDecWrapper can be instantiated without path"""
        wrapper = FFDecWrapper()
        assert wrapper is not None
    
    def test_instantiation_with_path(self):
        """Test FFDecWrapper with explicit path"""
        wrapper = FFDecWrapper("C:/ffdec/ffdec.bat")
        assert wrapper.ffdec_path == "C:/ffdec/ffdec.bat"
    
    def test_is_available_property(self):
        """Test is_available is a property that returns bool"""
        wrapper = FFDecWrapper("/nonexistent/ffdec.bat")
        # is_available is a property, not a method
        assert wrapper.is_available == False
    
    def test_java_path_attribute(self):
        """Test java_path attribute exists"""
        wrapper = FFDecWrapper()
        # java_path should be set (may be None if Java not installed)
        assert hasattr(wrapper, 'java_path')
    
    def test_ffdec_path_attribute(self):
        """Test ffdec_path attribute exists"""
        wrapper = FFDecWrapper()
        assert hasattr(wrapper, 'ffdec_path')


class TestSWFToolsWrapper:
    """Test SWFToolsWrapper class"""
    
    def test_instantiation(self):
        """Test SWFToolsWrapper can be instantiated"""
        wrapper = SWFToolsWrapper()
        assert wrapper is not None
    
    def test_instantiation_with_path(self):
        """Test SWFToolsWrapper with explicit path"""
        wrapper = SWFToolsWrapper("C:/swftools/")
        assert wrapper.tools_path == "C:/swftools/"
    
    def test_tools_path_attribute(self):
        """Test tools_path attribute exists"""
        wrapper = SWFToolsWrapper()
        assert hasattr(wrapper, 'tools_path')
    
    def test_get_swf_info(self, temp_dir):
        """Test get_swf_info method exists"""
        wrapper = SWFToolsWrapper()
        
        # Create minimal SWF file
        swf = Path(temp_dir) / "test.swf"
        swf.write_bytes(b'FWS' + b'\x00' * 100)
        
        info = wrapper.get_swf_info(str(swf))
        assert isinstance(info, dict)
        assert 'filename' in info
    
    def test_extract_strings(self, temp_dir):
        """Test extract_strings returns list"""
        wrapper = SWFToolsWrapper()
        
        swf = Path(temp_dir) / "test.swf"
        swf.write_bytes(b'FWS' + b'\x00' * 100)
        
        result = wrapper.extract_strings(str(swf))
        assert isinstance(result, list)


class TestRABCDAsmWrapper:
    """Test RABCDAsm wrapper"""
    
    def test_import(self):
        """Test RABCDAsmWrapper can be imported"""
        from src.core.swf_tools import RABCDAsmWrapper
        wrapper = RABCDAsmWrapper()
        assert wrapper is not None
    
    def test_tools_path_attribute(self):
        """Test tools_path attribute exists"""
        from src.core.swf_tools import RABCDAsmWrapper
        wrapper = RABCDAsmWrapper()
        assert hasattr(wrapper, 'tools_path')


class TestRuffleWrapper:
    """Test Ruffle wrapper"""
    
    def test_import(self):
        """Test RuffleWrapper can be imported"""
        from src.core.swf_tools import RuffleWrapper
        wrapper = RuffleWrapper()
        assert wrapper is not None
    
    def test_ruffle_path_attribute(self):
        """Test ruffle_path attribute exists"""
        from src.core.swf_tools import RuffleWrapper
        wrapper = RuffleWrapper()
        assert hasattr(wrapper, 'ruffle_path')
