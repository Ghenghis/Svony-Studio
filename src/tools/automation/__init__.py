"""
Svony Studio - Automation Tools
Game automation, city management, army control, and scripting

Lazy imports to prevent startup delays.
"""

__all__ = [
    'CommandExecutor', 'CityManager', 'ArmyAutomation', 'NPCFarmer',
    'AutoBuild', 'ResourceManager', 'HeroManager',
    'EventLogger', 'SessionManager', 'PresetManager'
]

def __getattr__(name):
    """Lazy import classes"""
    if name == 'CommandExecutor':
        from .command_executor import CommandExecutor
        return CommandExecutor
    elif name == 'CityManager':
        from .city_manager import CityManager
        return CityManager
    elif name == 'ArmyAutomation':
        from .army_automation import ArmyAutomation
        return ArmyAutomation
    elif name == 'NPCFarmer':
        from .npc_farmer import NPCFarmer
        return NPCFarmer
    elif name == 'AutoBuild':
        from .auto_build import AutoBuild
        return AutoBuild
    elif name == 'ResourceManager':
        from .resource_manager import ResourceManager
        return ResourceManager
    elif name == 'HeroManager':
        from .hero_manager import HeroManager
        return HeroManager
    elif name == 'EventLogger':
        from .event_logger import EventLogger
        return EventLogger
    elif name == 'SessionManager':
        from .session_manager import SessionManager
        return SessionManager
    elif name == 'PresetManager':
        from .preset_manager import PresetManager
        return PresetManager
    raise AttributeError(f"module 'automation' has no attribute '{name}'")
