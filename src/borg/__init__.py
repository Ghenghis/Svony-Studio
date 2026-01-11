# BORG TOOLKIT - Enterprise Grade Evony Exploitation Framework
"""
Complete toolkit for Evony reverse engineering, protocol manipulation,
live networking, packet injection, and working cheats/exploits.

Modules:
- connection: Live server connection and packet capture
- injection: Packet injection using extracted encryption keys
- exploits: Working exploit implementations (food, troops, items)
- cheats: Automated cheat engines for resources, troops, items
- protocol: Complete protocol command registry
"""

__version__ = "2.0.0"
__author__ = "Borg Collective"

from pathlib import Path

TOOLKIT_ROOT = Path(__file__).parent.parent.parent  # D:\svony_studio
SRC_ROOT = TOOLKIT_ROOT / "src"
DOCS_ROOT = TOOLKIT_ROOT / "docs"
BORG_ROOT = Path(__file__).parent

# Lazy imports - only load when accessed
def __getattr__(name):
    if name == "PROTOCOL_COMMANDS":
        from .protocol_commands import PROTOCOL_COMMANDS
        return PROTOCOL_COMMANDS
    elif name == "ExploitType":
        from .exploits import ExploitType
        return ExploitType
    elif name == "TROOP_COSTS":
        from .exploits import TROOP_COSTS
        return TROOP_COSTS
    elif name == "OVERFLOW_THRESHOLDS":
        from .exploits import OVERFLOW_THRESHOLDS
        return OVERFLOW_THRESHOLDS
    elif name == "TROOP_UPKEEP":
        from .exploits import TROOP_UPKEEP
        return TROOP_UPKEEP
    elif name == "PacketForge":
        from .injection import PacketForge
        return PacketForge
    elif name == "INT32_MAX":
        from .injection import INT32_MAX
        return INT32_MAX
    elif name == "KEYS":
        from .injection import KEYS
        return KEYS
    raise AttributeError(f"module 'borg' has no attribute '{name}'")
