# Evony RE Hub - Automated Organization & Indexing System
"""
Complete reverse engineering resource hub for Evony.
Auto-organizes, indexes, and discovers related resources.

Modules:
- borg_toolkit: Complete protocol commands and exploit registry
- glitch_calculator: Integer overflow and glitch threshold calculations
- protocol_exploiter: AMF protocol manipulation
- exploit_discovery: AI-powered exploit pattern detection
"""

__version__ = "1.0.0"
__author__ = "Evony RE Team"

from pathlib import Path

HUB_ROOT = Path(__file__).parent
SVONY_ROOT = HUB_ROOT.parent.parent  # D:\svony_studio

# Lazy imports - only load when accessed
def __getattr__(name):
    if name == "BorgToolkit":
        from .borg_toolkit import BorgToolkit
        return BorgToolkit
    elif name == "ENCRYPTION_KEYS":
        from .borg_toolkit import ENCRYPTION_KEYS
        return ENCRYPTION_KEYS
    elif name == "PROTOCOL_COMMANDS":
        from .borg_toolkit import PROTOCOL_COMMANDS
        return PROTOCOL_COMMANDS
    elif name == "GlitchCalculator":
        from .glitch_calculator import GlitchCalculator
        return GlitchCalculator
    elif name == "GlitchThreshold":
        from .glitch_calculator import GlitchThreshold
        return GlitchThreshold
    elif name == "OverflowCalculation":
        from .glitch_calculator import OverflowCalculation
        return OverflowCalculation
    raise AttributeError(f"module 'evony_hub' has no attribute '{name}'")
