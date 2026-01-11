"""
Svony Studio Flash Module
=========================

Flash/SWF asset management, editing, and browser integration:
- Asset library for Evony client and AutoEvony resources
- Template system for creating new UI components
- Flash Browser with live editing
- FFDEC/JPEXS integration for SWF modification
"""

from .asset_library import (
    AssetLibrary,
    AssetCategory,
    AssetSource,
    AssetInfo,
    get_asset_library,
)
from .template_system import (
    TemplateManager,
    FeatureTemplate,
    TemplateType,
    get_template_manager,
)
from .swf_patcher import (
    SWFPatcher,
    PatchOperation,
    get_swf_patcher,
)

__all__ = [
    # Asset Library
    "AssetLibrary",
    "AssetCategory",
    "AssetInfo",
    "get_asset_library",
    # Templates
    "TemplateManager",
    "FeatureTemplate",
    "TemplateType",
    "get_template_manager",
    # SWF Patcher
    "SWFPatcher",
    "PatchOperation",
    "get_swf_patcher",
]
