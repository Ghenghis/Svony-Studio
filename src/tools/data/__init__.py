"""
Svony Studio - Data Tools
Game data calculators and browsers

Lazy imports to prevent startup delays.
"""

__all__ = [
    'TroopCalculator', 'BuildingCalculator',
    'BattleSimulator', 'MarchCalculator', 'XMLParser'
]

def __getattr__(name):
    """Lazy import classes"""
    if name == 'TroopCalculator':
        from .troop_calculator import TroopCalculator
        return TroopCalculator
    elif name == 'BuildingCalculator':
        from .building_calculator import BuildingCalculator
        return BuildingCalculator
    elif name == 'BattleSimulator':
        from .battle_simulator import BattleSimulator
        return BattleSimulator
    elif name == 'MarchCalculator':
        from .march_calculator import MarchCalculator
        return MarchCalculator
    elif name == 'XMLParser':
        from .xml_parser import XMLParser
        return XMLParser
    raise AttributeError(f"module 'data' has no attribute '{name}'")
