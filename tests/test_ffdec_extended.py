"""
Unit tests for FFDecExtended class.
"""

import os
import sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from core.ffdec_extended import (
    FFDecExtended,
    CompressionMethod,
    DeobfuscationLevel,
    ExportFormat,
    SWFInfo,
    AS3Class,
)


class TestFFDecExtendedInit:
    """Tests for FFDecExtended initialization."""

    def test_instantiation(self):
        """Test FFDecExtended can be instantiated"""
        ffdec = FFDecExtended()
        assert ffdec is not None

    def test_ffdec_path_attribute(self):
        """Test ffdec_path attribute exists"""
        ffdec = FFDecExtended()
        assert hasattr(ffdec, 'ffdec_path')

    def test_is_available_property(self):
        """Test is_available property exists"""
        ffdec = FFDecExtended()
        assert hasattr(ffdec, 'is_available')
        assert isinstance(ffdec.is_available, bool)


class TestEnums:
    """Tests for enum definitions."""

    def test_compression_method_values(self):
        """Test CompressionMethod enum values"""
        assert CompressionMethod.NONE is not None
        assert CompressionMethod.ZLIB is not None
        assert CompressionMethod.LZMA is not None

    def test_deobfuscation_level_exists(self):
        """Test DeobfuscationLevel enum exists"""
        assert DeobfuscationLevel is not None

    def test_export_format_values(self):
        """Test ExportFormat enum values"""
        assert ExportFormat.AS is not None


class TestDataClasses:
    """Tests for dataclass definitions."""

    def test_swf_info_exists(self):
        """Test SWFInfo dataclass exists"""
        assert SWFInfo is not None

    def test_as3_class_exists(self):
        """Test AS3Class dataclass exists"""
        assert AS3Class is not None

