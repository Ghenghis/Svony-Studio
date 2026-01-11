"""
Svony Studio - Evony Protocol Analyzer
Analyzes and documents Evony client-server communication protocol
"""
import re
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from enum import Enum


class MessageDirection(Enum):
    """Direction of protocol message"""
    CLIENT_TO_SERVER = "c2s"
    SERVER_TO_CLIENT = "s2c"
    BIDIRECTIONAL = "both"


@dataclass
class ProtocolField:
    """Field in a protocol message"""
    name: str
    field_type: str
    description: str = ""
    is_optional: bool = False
    default_value: Any = None


@dataclass
class ProtocolMessage:
    """Protocol message definition"""
    command_id: int
    name: str
    direction: MessageDirection
    description: str = ""
    fields: List[ProtocolField] = field(default_factory=list)
    category: str = "general"


class EvonyProtocol:
    """
    Evony protocol message definitions
    Based on reverse engineering of client SWF
    """
    
    # Known command categories
    CATEGORIES = {
        "login": "Authentication and session",
        "city": "City management",
        "army": "Army and troops",
        "alliance": "Alliance operations",
        "map": "World map",
        "chat": "Chat system",
        "quest": "Quests and missions",
        "shop": "Item shop",
        "mail": "Mail system",
        "tech": "Technology research",
    }
    
    # Known command IDs (from protocol analysis)
    COMMANDS = {
        # Login commands
        10001: ProtocolMessage(10001, "login", MessageDirection.CLIENT_TO_SERVER,
                               "Player login request", category="login"),
        10002: ProtocolMessage(10002, "loginResponse", MessageDirection.SERVER_TO_CLIENT,
                               "Login response with session", category="login"),
        10003: ProtocolMessage(10003, "logout", MessageDirection.CLIENT_TO_SERVER,
                               "Player logout", category="login"),
        
        # City commands
        20001: ProtocolMessage(20001, "getCityInfo", MessageDirection.CLIENT_TO_SERVER,
                               "Request city information", category="city"),
        20002: ProtocolMessage(20002, "cityInfo", MessageDirection.SERVER_TO_CLIENT,
                               "City data response", category="city"),
        20010: ProtocolMessage(20010, "buildStructure", MessageDirection.CLIENT_TO_SERVER,
                               "Start building construction", category="city"),
        20011: ProtocolMessage(20011, "upgradeStructure", MessageDirection.CLIENT_TO_SERVER,
                               "Upgrade existing building", category="city"),
        20012: ProtocolMessage(20012, "demolishStructure", MessageDirection.CLIENT_TO_SERVER,
                               "Demolish building", category="city"),
        
        # Army commands
        30001: ProtocolMessage(30001, "getArmyInfo", MessageDirection.CLIENT_TO_SERVER,
                               "Request army information", category="army"),
        30002: ProtocolMessage(30002, "armyInfo", MessageDirection.SERVER_TO_CLIENT,
                               "Army data response", category="army"),
        30010: ProtocolMessage(30010, "trainTroops", MessageDirection.CLIENT_TO_SERVER,
                               "Start troop training", category="army"),
        30011: ProtocolMessage(30011, "cancelTraining", MessageDirection.CLIENT_TO_SERVER,
                               "Cancel troop training", category="army"),
        30020: ProtocolMessage(30020, "sendArmy", MessageDirection.CLIENT_TO_SERVER,
                               "Deploy army to target", category="army"),
        30021: ProtocolMessage(30021, "recallArmy", MessageDirection.CLIENT_TO_SERVER,
                               "Recall deployed army", category="army"),
        
        # Alliance commands
        40001: ProtocolMessage(40001, "getAllianceInfo", MessageDirection.CLIENT_TO_SERVER,
                               "Request alliance info", category="alliance"),
        40010: ProtocolMessage(40010, "createAlliance", MessageDirection.CLIENT_TO_SERVER,
                               "Create new alliance", category="alliance"),
        40011: ProtocolMessage(40011, "joinAlliance", MessageDirection.CLIENT_TO_SERVER,
                               "Join alliance", category="alliance"),
        40012: ProtocolMessage(40012, "leaveAlliance", MessageDirection.CLIENT_TO_SERVER,
                               "Leave alliance", category="alliance"),
        
        # Map commands
        50001: ProtocolMessage(50001, "getMapTile", MessageDirection.CLIENT_TO_SERVER,
                               "Request map tile data", category="map"),
        50002: ProtocolMessage(50002, "mapTileData", MessageDirection.SERVER_TO_CLIENT,
                               "Map tile response", category="map"),
        50010: ProtocolMessage(50010, "scout", MessageDirection.CLIENT_TO_SERVER,
                               "Scout target location", category="map"),
        
        # Chat commands
        60001: ProtocolMessage(60001, "sendChat", MessageDirection.CLIENT_TO_SERVER,
                               "Send chat message", category="chat"),
        60002: ProtocolMessage(60002, "chatMessage", MessageDirection.SERVER_TO_CLIENT,
                               "Incoming chat message", category="chat"),
    }
    
    def __init__(self):
        self.discovered_commands: Dict[int, ProtocolMessage] = {}
    
    def get_command(self, command_id: int) -> Optional[ProtocolMessage]:
        """Get command by ID"""
        return self.COMMANDS.get(command_id) or self.discovered_commands.get(command_id)
    
    def get_commands_by_category(self, category: str) -> List[ProtocolMessage]:
        """Get all commands in a category"""
        commands = []
        for cmd in self.COMMANDS.values():
            if cmd.category == category:
                commands.append(cmd)
        return commands
    
    def discover_commands_from_scripts(self, scripts_dir: str) -> List[ProtocolMessage]:
        """Discover additional commands from decompiled scripts"""
        discovered = []
        scripts_path = Path(scripts_dir)
        
        if not scripts_path.exists():
            return discovered
        
        # Patterns to find command definitions
        patterns = [
            r'sendCommand\s*\(\s*(\d+)',
            r'commandId\s*[=:]\s*(\d+)',
            r'CMD_(\w+)\s*[=:]\s*(\d+)',
            r'new\s+Command\s*\(\s*(\d+)',
        ]
        
        for as_file in scripts_path.rglob("*.as"):
            try:
                content = as_file.read_text(encoding='utf-8', errors='ignore')
                
                for pattern in patterns:
                    for match in re.finditer(pattern, content):
                        cmd_id = int(match.group(1) if pattern.startswith('CMD_') else match.group(1))
                        
                        if cmd_id not in self.COMMANDS and cmd_id not in self.discovered_commands:
                            # Try to extract name from context
                            name = self._extract_command_name(content, match.start())
                            
                            msg = ProtocolMessage(
                                command_id=cmd_id,
                                name=name or f"command_{cmd_id}",
                                direction=MessageDirection.CLIENT_TO_SERVER,
                                description=f"Discovered in {as_file.name}"
                            )
                            self.discovered_commands[cmd_id] = msg
                            discovered.append(msg)
                            
            except Exception:
                continue
        
        return discovered
    
    def _extract_command_name(self, content: str, position: int) -> Optional[str]:
        """Try to extract command name from surrounding context"""
        # Look for function name or variable name nearby
        start = max(0, position - 200)
        end = min(len(content), position + 50)
        context = content[start:end]
        
        # Try to find function name
        func_match = re.search(r'function\s+(\w+)', context)
        if func_match:
            return func_match.group(1)
        
        # Try to find variable assignment
        var_match = re.search(r'(\w+)\s*[=:]\s*$', context[:position-start])
        if var_match:
            return var_match.group(1)
        
        return None
    
    def export_documentation(self, output_file: str):
        """Export protocol documentation to markdown"""
        lines = [
            "# Evony Protocol Documentation",
            "",
            "## Overview",
            "",
            "This document describes the Evony client-server communication protocol.",
            "",
            "## Command Categories",
            "",
        ]
        
        for cat_id, cat_desc in self.CATEGORIES.items():
            lines.append(f"- **{cat_id}**: {cat_desc}")
        
        lines.extend(["", "## Commands", ""])
        
        # Group by category
        by_category: Dict[str, List[ProtocolMessage]] = {}
        for cmd in list(self.COMMANDS.values()) + list(self.discovered_commands.values()):
            if cmd.category not in by_category:
                by_category[cmd.category] = []
            by_category[cmd.category].append(cmd)
        
        for category, commands in sorted(by_category.items()):
            lines.append(f"### {category.title()}")
            lines.append("")
            lines.append("| ID | Name | Direction | Description |")
            lines.append("|---|---|---|---|")
            
            for cmd in sorted(commands, key=lambda x: x.command_id):
                direction = "C→S" if cmd.direction == MessageDirection.CLIENT_TO_SERVER else "S→C"
                lines.append(f"| {cmd.command_id} | {cmd.name} | {direction} | {cmd.description} |")
            
            lines.append("")
        
        Path(output_file).write_text('\n'.join(lines), encoding='utf-8')
    
    def get_statistics(self) -> Dict:
        """Get protocol statistics"""
        all_commands = list(self.COMMANDS.values()) + list(self.discovered_commands.values())
        
        c2s = sum(1 for c in all_commands if c.direction == MessageDirection.CLIENT_TO_SERVER)
        s2c = sum(1 for c in all_commands if c.direction == MessageDirection.SERVER_TO_CLIENT)
        
        return {
            "known_commands": len(self.COMMANDS),
            "discovered_commands": len(self.discovered_commands),
            "total_commands": len(all_commands),
            "client_to_server": c2s,
            "server_to_client": s2c,
            "categories": len(self.CATEGORIES),
        }


# Singleton
_protocol: Optional[EvonyProtocol] = None

def get_protocol() -> EvonyProtocol:
    """Get singleton protocol instance"""
    global _protocol
    if _protocol is None:
        _protocol = EvonyProtocol()
    return _protocol
