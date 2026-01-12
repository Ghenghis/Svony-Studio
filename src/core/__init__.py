"""
Svony Studio - Core Module
==========================

Core business logic and utility modules.

Modules:
    config          - Application configuration
    project         - Project file management
    sol_manager     - SOL file parsing and management
    swf_tools       - FFDec and SWFTools wrappers
    ffdec_extended  - Extended FFDec CLI wrapper (all 5 phases)
    evony_tools     - Evony-specific analysis tools
    flash_compat    - Flash compatibility checking
    path_manager    - Bot path configuration
    bot_launcher    - Tor-based bot launching
    search          - Code search engine
    patches         - SWF patching system
    build_system    - SWF compilation pipeline
    theme_manager   - UI theme management
"""

from .config import Config
from .project import SvonyProject
from .sol_manager import SOLManager
from .swf_tools import FFDecWrapper, SWFToolsWrapper
from .ffdec_extended import (
    FFDecExtended,
    CompressionMethod,
    ExportFormat,
    DeobfuscationLevel,
    SWFTag,
    AS3Class,
    SWFInfo
)
from .evony_tools import (
    EvonyTools,
    EvonyFileType,
    EvonyAsset,
    EvonyConfig
)
from .flash_compat import FlashCompatibilityChecker
from .path_manager import PathManager, PathConfig, get_path_manager
from .bot_launcher import BotLauncher, TorNode, get_bot_launcher
from .search import CodeSearchEngine, EvonyCodeAnalyzer, get_search_engine
from .patches import SWFPatcher, QuickPatchMenu, get_patcher
from .build_system import SWFBuildSystem, BuildConfig, BuildManager, get_build_system
from .tool_launcher import ToolLauncher, ToolStatus, ToolConfig, get_tool_launcher
from .flash_version_manager import FlashVersionManager, FlashVersion, get_flash_version_manager

__all__ = [
    # Config
    'Config',
    # Project
    'SvonyProject',
    # SOL
    'SOLManager',
    # SWF Tools
    'FFDecWrapper',
    'SWFToolsWrapper',
    # FFDec Extended
    'FFDecExtended',
    'CompressionMethod',
    'ExportFormat',
    'DeobfuscationLevel',
    'SWFTag',
    'AS3Class',
    'SWFInfo',
    # Evony Tools
    'EvonyTools',
    'EvonyFileType',
    'EvonyAsset',
    'EvonyConfig',
    # Flash Compatibility
    'FlashCompatibilityChecker',
    # Path Manager
    'PathManager',
    'PathConfig',
    'get_path_manager',
    # Bot Launcher
    'BotLauncher',
    'TorNode',
    'get_bot_launcher',
    # Search
    'CodeSearchEngine',
    'EvonyCodeAnalyzer',
    'get_search_engine',
    # Patches
    'SWFPatcher',
    'QuickPatchMenu',
    'get_patcher',
    # Build System
    'SWFBuildSystem',
    'BuildConfig',
    'BuildManager',
    'get_build_system',
    # Tool Launcher
    'ToolLauncher',
    'ToolStatus',
    'ToolConfig',
    'get_tool_launcher',
    # Flash Version Manager
    'FlashVersionManager',
    'FlashVersion',
    'get_flash_version_manager',
]
