"""
Unit tests for EvonyTools class.
"""

import os
import sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from core.evony_tools import (
    EvonyTools,
    EvonyFileType,
    EvonyAsset,
    EvonyConfig,
)


class TestEvonyTools:
    """Tests for EvonyTools class."""

    def test_instantiation(self):
        """Test EvonyTools can be instantiated"""
        tools = EvonyTools()
        assert tools is not None
    
    def test_ffdec_attribute(self):
        """Test ffdec attribute exists"""
        tools = EvonyTools()
        assert hasattr(tools, 'ffdec')


class TestEvonyFileType:
    """Tests for EvonyFileType enum."""

    def test_main_client_value(self):
        """Test MAIN_CLIENT enum value"""
        assert EvonyFileType.MAIN_CLIENT.value == "main_client"
    
    def test_resource_pack_value(self):
        """Test RESOURCE_PACK enum value"""
        assert EvonyFileType.RESOURCE_PACK.value == "resource_pack"


class TestEvonyAsset:
    """Tests for EvonyAsset dataclass."""

    def test_dataclass_exists(self):
        """Test EvonyAsset dataclass exists"""
        assert EvonyAsset is not None


class TestEvonyConfig:
    """Tests for EvonyConfig dataclass."""

    def test_create_config(self):
        """Test creating EvonyConfig"""
        config = EvonyConfig()
        assert isinstance(config.server_urls, list)
        assert isinstance(config.version_info, dict)

