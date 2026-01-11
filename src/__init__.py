"""
Svony Studio - Main Package
============================

Comprehensive development environment for Evony Age II 
client and bot modification.

"Resistance is Futile" - Borg

Modules:
    core    - Core business logic and utilities
    evony   - Evony-specific functionality
    ui      - User interface components
"""

__version__ = "1.0.0"
__author__ = "Borg"
__description__ = "Evony Age II - Client & Bot Development Environment"

# Re-export core modules for convenience
from .core import (
    Config,
    SvonyProject,
    SOLManager,
    FFDecWrapper,
    SWFToolsWrapper,
    get_path_manager,
    get_bot_launcher,
    get_search_engine,
    get_patcher,
    get_build_system,
)

# Re-export evony modules
from .evony import (
    get_class_browser,
    get_protocol,
    get_script_editor,
)

# Borg toolkit and evony_hub are available as submodules
# Usage: from src.borg.exploits import ExploitType
# Usage: from src.evony_hub.glitch_calculator import GlitchCalculator

__all__ = [
    # Version info
    '__version__',
    '__author__',
    '__description__',
    # Core
    'Config',
    'SvonyProject',
    'SOLManager',
    'FFDecWrapper',
    'SWFToolsWrapper',
    'get_path_manager',
    'get_bot_launcher',
    'get_search_engine',
    'get_patcher',
    'get_build_system',
    # Evony
    'get_class_browser',
    'get_protocol',
    'get_script_editor',
]
