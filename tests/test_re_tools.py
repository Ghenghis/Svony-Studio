"""
Tests for Reverse Engineering Tools
Tests ABC browser, SWF structure analyzer, class hierarchy, and deobfuscator
"""
import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestABCBrowser:
    """Tests for ABCBrowser"""
    
    def test_import(self):
        """Test that ABCBrowser can be imported"""
        from src.tools.reverse_engineering.abc_browser import ABCBrowser
        browser = ABCBrowser()
        assert browser is not None


class TestSWFStructureAnalyzer:
    """Tests for SWFStructureAnalyzer"""
    
    def test_import(self):
        """Test that SWFStructureAnalyzer can be imported"""
        from src.tools.reverse_engineering.swf_structure import SWFStructureAnalyzer
        analyzer = SWFStructureAnalyzer()
        assert analyzer is not None


class TestClassHierarchyAnalyzer:
    """Tests for ClassHierarchyAnalyzer"""
    
    def test_import(self):
        """Test that ClassHierarchyAnalyzer can be imported"""
        from src.tools.reverse_engineering.class_hierarchy import ClassHierarchyAnalyzer
        analyzer = ClassHierarchyAnalyzer()
        assert analyzer is not None
    
    def test_add_class(self):
        """Test adding a class to hierarchy"""
        from src.tools.reverse_engineering.class_hierarchy import ClassHierarchyAnalyzer
        analyzer = ClassHierarchyAnalyzer()
        analyzer.add_class("com.test.MyClass", "com.test.BaseClass")
        # Should not raise


class TestScriptExtractor:
    """Tests for ScriptExtractor"""
    
    def test_import(self):
        """Test that ScriptExtractor can be imported"""
        from src.tools.reverse_engineering.script_extractor import ScriptExtractor
        extractor = ScriptExtractor()
        assert extractor is not None


class TestDeobfuscator:
    """Tests for Deobfuscator"""
    
    def test_import(self):
        """Test that Deobfuscator can be imported"""
        from src.tools.reverse_engineering.deobfuscator import Deobfuscator
        deob = Deobfuscator()
        assert deob is not None
