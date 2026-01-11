"""
Svony Studio - City Manager
Manage multiple cities with automated building, resource collection, and upgrades
"""
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import threading
import time


class BuildingType(Enum):
    """Building types"""
    TOWN_HALL = "townHall"
    COTTAGE = "cottage"
    BARRACKS = "barracks"
    STABLE = "stable"
    WORKSHOP = "workshop"
    FORGE = "forge"
    ACADEMY = "academy"
    INN = "inn"
    FEASTING_HALL = "feastingHall"
    EMBASSY = "embassy"
    MARKETPLACE = "marketplace"
    WAREHOUSE = "warehouse"
    RALLY_SPOT = "rallySpot"
    BEACON_TOWER = "beaconTower"
    RELIEF_STATION = "reliefStation"
    WALLS = "walls"
    FARM = "farm"
    SAWMILL = "sawmill"
    QUARRY = "quarry"
    IRONMINE = "ironmine"


@dataclass
class Building:
    """Represents a building in a city"""
    id: str
    type: str
    level: int
    position: int
    is_upgrading: bool = False
    upgrade_end_time: Optional[datetime] = None
    
    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "type": self.type,
            "level": self.level,
            "position": self.position,
            "upgrading": self.is_upgrading,
            "upgrade_end": self.upgrade_end_time.isoformat() if self.upgrade_end_time else None
        }


@dataclass
class Resources:
    """City resources"""
    food: int = 0
    lumber: int = 0
    stone: int = 0
    iron: int = 0
    gold: int = 0
    
    def to_dict(self) -> Dict:
        return {
            "food": self.food,
            "lumber": self.lumber,
            "stone": self.stone,
            "iron": self.iron,
            "gold": self.gold
        }
    
    def total(self) -> int:
        return self.food + self.lumber + self.stone + self.iron
    
    def can_afford(self, cost: 'Resources') -> bool:
        return (self.food >= cost.food and 
                self.lumber >= cost.lumber and 
                self.stone >= cost.stone and 
                self.iron >= cost.iron and
                self.gold >= cost.gold)


@dataclass
class TrainingQueue:
    """Training queue item"""
    troop_type: str
    quantity: int
    remaining: int
    end_time: datetime


@dataclass
class City:
    """Represents a game city"""
    id: str
    name: str
    x: int
    y: int
    level: int
    buildings: List[Building] = field(default_factory=list)
    resources: Resources = field(default_factory=Resources)
    population: int = 0
    max_population: int = 0
    loyalty: int = 100
    training_queues: List[TrainingQueue] = field(default_factory=list)
    is_capital: bool = False
    
    def get_building(self, building_type: str) -> Optional[Building]:
        """Get building by type"""
        for b in self.buildings:
            if b.type == building_type:
                return b
        return None
    
    def get_building_level(self, building_type: str) -> int:
        """Get building level"""
        building = self.get_building(building_type)
        return building.level if building else 0
    
    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "name": self.name,
            "coords": f"({self.x}, {self.y})",
            "level": self.level,
            "resources": self.resources.to_dict(),
            "population": f"{self.population}/{self.max_population}",
            "loyalty": self.loyalty,
            "buildings": len(self.buildings),
            "is_capital": self.is_capital
        }


class CityManager:
    """
    Manage multiple cities with automated tasks.
    Handles building, upgrading, resource collection, and queue management.
    """
    
    # Resource thresholds
    SAFE_FOOD_MAX = 485_000_000  # Food flips at 999M, stay safe
    SAFE_TROOP_MAX = 700_000_000
    
    def __init__(self, 
                 command_executor=None,
                 on_city_update: Optional[Callable[[City], None]] = None,
                 on_task_complete: Optional[Callable[[str, Dict], None]] = None):
        self.command_executor = command_executor
        self.on_city_update = on_city_update
        self.on_task_complete = on_task_complete
        
        self.cities: Dict[str, City] = {}
        self.active_city_id: Optional[str] = None
        
        # Automation settings
        self.auto_upgrade_enabled = False
        self.auto_collect_enabled = False
        self.auto_train_enabled = False
        self.upgrade_priorities: List[str] = []
        self.train_settings: Dict[str, Dict] = {}
        
        # Background thread
        self._manager_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._check_interval = 60  # Check every 60 seconds
    
    def add_city(self, city: City):
        """Add a city to manage"""
        self.cities[city.id] = city
        if not self.active_city_id:
            self.active_city_id = city.id
    
    def remove_city(self, city_id: str):
        """Remove a city from management"""
        if city_id in self.cities:
            del self.cities[city_id]
        if self.active_city_id == city_id:
            self.active_city_id = next(iter(self.cities), None)
    
    def get_city(self, city_id: str) -> Optional[City]:
        """Get city by ID"""
        return self.cities.get(city_id)
    
    def get_active_city(self) -> Optional[City]:
        """Get currently active city"""
        return self.cities.get(self.active_city_id) if self.active_city_id else None
    
    def set_active_city(self, city_id: str):
        """Set the active city"""
        if city_id in self.cities:
            self.active_city_id = city_id
    
    def get_all_cities(self) -> List[City]:
        """Get all managed cities"""
        return list(self.cities.values())
    
    def start_automation(self):
        """Start automation manager"""
        if self._manager_thread and self._manager_thread.is_alive():
            return
        
        self._stop_event.clear()
        self._manager_thread = threading.Thread(
            target=self._automation_loop,
            daemon=True
        )
        self._manager_thread.start()
    
    def stop_automation(self):
        """Stop automation manager"""
        self._stop_event.set()
        if self._manager_thread:
            self._manager_thread.join(timeout=5.0)
    
    def _automation_loop(self):
        """Main automation loop"""
        while not self._stop_event.is_set():
            for city_id, city in self.cities.items():
                if self._stop_event.is_set():
                    break
                
                try:
                    # Auto collect resources
                    if self.auto_collect_enabled:
                        self._auto_collect(city)
                    
                    # Auto upgrade buildings
                    if self.auto_upgrade_enabled:
                        self._auto_upgrade(city)
                    
                    # Auto train troops
                    if self.auto_train_enabled:
                        self._auto_train(city)
                    
                    # Check resource safety
                    self._check_resource_safety(city)
                    
                    # Callback
                    if self.on_city_update:
                        self.on_city_update(city)
                
                except Exception as e:
                    continue
            
            # Wait for next check
            self._stop_event.wait(self._check_interval)
    
    def _auto_collect(self, city: City):
        """Auto collect resources from buildings"""
        # Collect from farms, sawmills, quarries, ironmines
        resource_buildings = [
            BuildingType.FARM.value,
            BuildingType.SAWMILL.value,
            BuildingType.QUARRY.value,
            BuildingType.IRONMINE.value
        ]
        
        for building in city.buildings:
            if building.type in resource_buildings:
                if self.command_executor:
                    self.command_executor.queue_command(
                        "city.collect",
                        target=city.id,
                        parameters={"building_id": building.id},
                        priority=3
                    )
    
    def _auto_upgrade(self, city: City):
        """Auto upgrade buildings based on priority"""
        # Check if any building is already upgrading
        if any(b.is_upgrading for b in city.buildings):
            return
        
        # Find next building to upgrade
        for building_type in self.upgrade_priorities:
            building = city.get_building(building_type)
            if building and building.level < 10:  # Max level check
                if self._can_upgrade(city, building):
                    self._upgrade_building(city, building)
                    return
    
    def _auto_train(self, city: City):
        """Auto train troops based on settings"""
        settings = self.train_settings.get(city.id, {})
        if not settings:
            return
        
        # Check if training queue has space
        if len(city.training_queues) >= 2:  # Max 2 queues typically
            return
        
        for troop_type, quantity in settings.items():
            if quantity > 0:
                if self.command_executor:
                    self.command_executor.train(city.id, troop_type, quantity)
    
    def _check_resource_safety(self, city: City):
        """Check and handle resource safety limits"""
        if city.resources.food >= self.SAFE_FOOD_MAX:
            # CRITICAL: Food is near flip threshold
            # Should trigger transport or consumption
            if self.on_task_complete:
                self.on_task_complete("resource_warning", {
                    "city": city.id,
                    "type": "food_danger",
                    "amount": city.resources.food,
                    "threshold": self.SAFE_FOOD_MAX
                })
    
    def _can_upgrade(self, city: City, building: Building) -> bool:
        """Check if building can be upgraded"""
        # Get upgrade cost (simplified)
        cost = self._get_upgrade_cost(building.type, building.level + 1)
        return city.resources.can_afford(cost)
    
    def _get_upgrade_cost(self, building_type: str, level: int) -> Resources:
        """Get upgrade cost for building (simplified formula)"""
        base_cost = 100 * level
        multiplier = level ** 2
        
        return Resources(
            food=base_cost * multiplier,
            lumber=base_cost * multiplier,
            stone=int(base_cost * multiplier * 0.5),
            iron=int(base_cost * multiplier * 0.3)
        )
    
    def _upgrade_building(self, city: City, building: Building):
        """Send upgrade command"""
        if self.command_executor:
            self.command_executor.queue_command(
                "city.upgrade",
                target=city.id,
                parameters={"building_id": building.id},
                priority=4
            )
    
    # Public API methods
    def upgrade_building(self, city_id: str, building_id: str) -> bool:
        """Manually upgrade a building"""
        city = self.cities.get(city_id)
        if not city:
            return False
        
        building = next((b for b in city.buildings if b.id == building_id), None)
        if not building:
            return False
        
        if not self._can_upgrade(city, building):
            return False
        
        self._upgrade_building(city, building)
        return True
    
    def build_building(self, city_id: str, building_type: str, position: int) -> bool:
        """Build a new building"""
        city = self.cities.get(city_id)
        if not city:
            return False
        
        if self.command_executor:
            self.command_executor.build(city_id, building_type, position)
            return True
        return False
    
    def train_troops(self, city_id: str, troop_type: str, quantity: int) -> bool:
        """Train troops in a city"""
        city = self.cities.get(city_id)
        if not city:
            return False
        
        if self.command_executor:
            self.command_executor.train(city_id, troop_type, quantity)
            return True
        return False
    
    def transport_resources(self, from_city_id: str, to_city_id: str, 
                           resources: Dict[str, int]) -> bool:
        """Transport resources between cities"""
        if from_city_id not in self.cities:
            return False
        
        if self.command_executor:
            self.command_executor.transport(
                from_city_id, 
                to_city_id,
                resources
            )
            return True
        return False
    
    def set_upgrade_priorities(self, priorities: List[str]):
        """Set building upgrade priorities"""
        self.upgrade_priorities = priorities
    
    def set_train_settings(self, city_id: str, settings: Dict[str, int]):
        """Set auto-train settings for a city"""
        self.train_settings[city_id] = settings
    
    def get_city_summary(self, city_id: str) -> Dict:
        """Get summary of city status"""
        city = self.cities.get(city_id)
        if not city:
            return {}
        
        upgrading = [b for b in city.buildings if b.is_upgrading]
        
        return {
            "city": city.to_dict(),
            "total_buildings": len(city.buildings),
            "upgrading_count": len(upgrading),
            "training_queues": len(city.training_queues),
            "resource_warning": city.resources.food >= self.SAFE_FOOD_MAX * 0.9
        }
    
    def get_all_summaries(self) -> List[Dict]:
        """Get summaries for all cities"""
        return [self.get_city_summary(city_id) for city_id in self.cities]
