"""
Svony Studio - Preset Manager
Manage army presets, build orders, and automation configurations
"""
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime
import json
from pathlib import Path


@dataclass
class ArmyPreset:
    """Army composition preset"""
    name: str
    troops: Dict[str, int]
    hero_id: str = ""
    description: str = ""
    purpose: str = "attack"  # attack, defense, farm, transport
    
    @property
    def total_troops(self) -> int:
        return sum(self.troops.values())
    
    def to_dict(self) -> Dict:
        return {
            "name": self.name,
            "troops": self.troops,
            "hero": self.hero_id,
            "description": self.description,
            "purpose": self.purpose,
            "total": self.total_troops
        }


@dataclass
class BuildOrder:
    """Building order preset"""
    name: str
    buildings: List[Dict]  # [{"type": "barracks", "level": 10}, ...]
    description: str = ""
    
    def to_dict(self) -> Dict:
        return {
            "name": self.name,
            "buildings": self.buildings,
            "description": self.description,
            "steps": len(self.buildings)
        }


@dataclass
class AutomationConfig:
    """Automation configuration preset"""
    name: str
    enabled: bool = True
    settings: Dict[str, Any] = field(default_factory=dict)
    schedule: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict:
        return {
            "name": self.name,
            "enabled": self.enabled,
            "settings": self.settings,
            "schedule": self.schedule
        }


class PresetManager:
    """
    Manage presets for armies, builds, and automation.
    Provides save/load, quick access, and organization.
    """
    
    # Default presets
    DEFAULT_ARMY_PRESETS = {
        "npc_farm_5": ArmyPreset(
            name="NPC Farm Level 5",
            troops={"archer": 5000, "cavalry": 1000},
            purpose="farm",
            description="Efficient NPC level 5 farming composition"
        ),
        "npc_farm_10": ArmyPreset(
            name="NPC Farm Level 10",
            troops={"archer": 100000, "cavalry": 5000, "catapult": 1000},
            purpose="farm",
            description="NPC level 10 farming with scouts"
        ),
        "valley_glitch": ArmyPreset(
            name="Valley Glitch Wave",
            troops={"catapult": 33000},
            purpose="attack",
            description="33k catas for valley glitching"
        ),
        "scout_bomb": ArmyPreset(
            name="Scout Bomb",
            troops={"scout": 100000},
            purpose="attack",
            description="Scout bomb for gate clearing"
        ),
        "transport_max": ArmyPreset(
            name="Max Transport",
            troops={"transporter": 100000},
            purpose="transport",
            description="Maximum resource transport"
        ),
    }
    
    DEFAULT_BUILD_ORDERS = {
        "rush_th9": BuildOrder(
            name="Rush TH9",
            buildings=[
                {"type": "townHall", "level": 5},
                {"type": "barracks", "level": 5},
                {"type": "academy", "level": 5},
                {"type": "townHall", "level": 9},
            ],
            description="Rush to Town Hall 9 for advanced troops"
        ),
        "economy_focus": BuildOrder(
            name="Economy Focus",
            buildings=[
                {"type": "farm", "level": 10},
                {"type": "sawmill", "level": 10},
                {"type": "quarry", "level": 10},
                {"type": "ironmine", "level": 10},
                {"type": "warehouse", "level": 10},
            ],
            description="Max out all resource buildings"
        ),
    }
    
    def __init__(self, config_dir: str = None):
        self.config_dir = Path(config_dir) if config_dir else Path(".")
        
        self.army_presets: Dict[str, ArmyPreset] = {}
        self.build_orders: Dict[str, BuildOrder] = {}
        self.automation_configs: Dict[str, AutomationConfig] = {}
        
        # Load defaults
        self._load_defaults()
    
    def _load_defaults(self):
        """Load default presets"""
        for key, preset in self.DEFAULT_ARMY_PRESETS.items():
            self.army_presets[key] = preset
        
        for key, order in self.DEFAULT_BUILD_ORDERS.items():
            self.build_orders[key] = order
    
    # Army Presets
    def add_army_preset(self, key: str, preset: ArmyPreset):
        """Add army preset"""
        self.army_presets[key] = preset
    
    def create_army_preset(self, key: str, name: str, troops: Dict[str, int],
                          hero_id: str = "", purpose: str = "attack",
                          description: str = "") -> ArmyPreset:
        """Create and add army preset"""
        preset = ArmyPreset(
            name=name,
            troops=troops,
            hero_id=hero_id,
            purpose=purpose,
            description=description
        )
        self.army_presets[key] = preset
        return preset
    
    def get_army_preset(self, key: str) -> Optional[ArmyPreset]:
        """Get army preset by key"""
        return self.army_presets.get(key)
    
    def get_army_presets_by_purpose(self, purpose: str) -> List[ArmyPreset]:
        """Get presets filtered by purpose"""
        return [p for p in self.army_presets.values() if p.purpose == purpose]
    
    def remove_army_preset(self, key: str):
        """Remove army preset"""
        if key in self.army_presets:
            del self.army_presets[key]
    
    # Build Orders
    def add_build_order(self, key: str, order: BuildOrder):
        """Add build order"""
        self.build_orders[key] = order
    
    def create_build_order(self, key: str, name: str, 
                           buildings: List[Dict],
                           description: str = "") -> BuildOrder:
        """Create and add build order"""
        order = BuildOrder(
            name=name,
            buildings=buildings,
            description=description
        )
        self.build_orders[key] = order
        return order
    
    def get_build_order(self, key: str) -> Optional[BuildOrder]:
        """Get build order by key"""
        return self.build_orders.get(key)
    
    def remove_build_order(self, key: str):
        """Remove build order"""
        if key in self.build_orders:
            del self.build_orders[key]
    
    # Automation Configs
    def add_automation_config(self, key: str, config: AutomationConfig):
        """Add automation config"""
        self.automation_configs[key] = config
    
    def create_automation_config(self, key: str, name: str,
                                  settings: Dict = None,
                                  schedule: Dict = None) -> AutomationConfig:
        """Create and add automation config"""
        config = AutomationConfig(
            name=name,
            settings=settings or {},
            schedule=schedule or {}
        )
        self.automation_configs[key] = config
        return config
    
    def get_automation_config(self, key: str) -> Optional[AutomationConfig]:
        """Get automation config by key"""
        return self.automation_configs.get(key)
    
    def toggle_automation(self, key: str, enabled: bool = None) -> bool:
        """Toggle automation config enabled state"""
        config = self.automation_configs.get(key)
        if not config:
            return False
        
        if enabled is None:
            config.enabled = not config.enabled
        else:
            config.enabled = enabled
        
        return config.enabled
    
    # Save/Load
    def save(self, filepath: str = None):
        """Save all presets to file"""
        filepath = filepath or str(self.config_dir / "presets.json")
        
        data = {
            "saved_at": datetime.now().isoformat(),
            "army_presets": {k: v.to_dict() for k, v in self.army_presets.items()},
            "build_orders": {k: v.to_dict() for k, v in self.build_orders.items()},
            "automation": {k: v.to_dict() for k, v in self.automation_configs.items()}
        }
        
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)
    
    def load(self, filepath: str = None):
        """Load presets from file"""
        filepath = filepath or str(self.config_dir / "presets.json")
        path = Path(filepath)
        
        if not path.exists():
            return
        
        with open(filepath) as f:
            data = json.load(f)
        
        # Load army presets
        for key, p_data in data.get("army_presets", {}).items():
            self.army_presets[key] = ArmyPreset(
                name=p_data["name"],
                troops=p_data["troops"],
                hero_id=p_data.get("hero", ""),
                purpose=p_data.get("purpose", "attack"),
                description=p_data.get("description", "")
            )
        
        # Load build orders
        for key, o_data in data.get("build_orders", {}).items():
            self.build_orders[key] = BuildOrder(
                name=o_data["name"],
                buildings=o_data["buildings"],
                description=o_data.get("description", "")
            )
        
        # Load automation configs
        for key, c_data in data.get("automation", {}).items():
            self.automation_configs[key] = AutomationConfig(
                name=c_data["name"],
                enabled=c_data.get("enabled", True),
                settings=c_data.get("settings", {}),
                schedule=c_data.get("schedule", {})
            )
    
    def get_all_presets(self) -> Dict:
        """Get all presets summary"""
        return {
            "army_presets": list(self.army_presets.keys()),
            "build_orders": list(self.build_orders.keys()),
            "automation": list(self.automation_configs.keys())
        }
    
    def get_statistics(self) -> Dict:
        """Get preset statistics"""
        return {
            "army_presets": len(self.army_presets),
            "build_orders": len(self.build_orders),
            "automation_configs": len(self.automation_configs),
            "enabled_automations": sum(1 for c in self.automation_configs.values() if c.enabled)
        }
