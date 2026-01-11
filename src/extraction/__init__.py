"""
Svony Studio Extraction Module
==============================

Full data extraction from intercepted game traffic:
- Game State (resources, troops, buildings)
- Player Info (profile, alliance, heroes)
- Map Data (coordinates, NPCs, valleys)
- Command Protocols (parameters, validation)
- Security Parameters (keys, salts, tokens)
"""

from .game_state_extractor import (
    GameStateExtractor,
    GameState,
    ResourceData,
    TroopData,
    BuildingData,
    get_game_state_extractor,
)
from .protocol_analyzer import (
    ProtocolAnalyzer,
    CommandDefinition,
    ValidationRule,
    get_protocol_analyzer,
)
from .security_extractor import (
    SecurityExtractor,
    SecurityParams,
    KeyRotationEvent,
    get_security_extractor,
)
from .game_logic import (
    GameLogicEngine,
    TroopStats,
    BuildingStats,
    NPCData,
    TroopTier,
    CombatType,
    get_game_logic,
)

__all__ = [
    # Game State
    "GameStateExtractor",
    "GameState",
    "ResourceData",
    "TroopData",
    "BuildingData",
    "get_game_state_extractor",
    # Protocol Analyzer
    "ProtocolAnalyzer",
    "CommandDefinition",
    "ValidationRule",
    "get_protocol_analyzer",
    # Security
    "SecurityExtractor",
    "SecurityParams",
    "KeyRotationEvent",
    "get_security_extractor",
    # Game Logic
    "GameLogicEngine",
    "TroopStats",
    "BuildingStats",
    "NPCData",
    "TroopTier",
    "CombatType",
    "get_game_logic",
]
