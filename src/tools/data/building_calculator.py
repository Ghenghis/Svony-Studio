"""
Svony Studio - Building Calculator
Calculate building upgrade costs, times, and benefits
"""
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import math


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
class BuildingInfo:
    """Building information"""
    name: str
    type: BuildingType
    max_level: int
    category: str  # "city", "resource", "military", "special"
    description: str
    unlocks_at_th: int  # Town Hall level required
    
    def to_dict(self) -> Dict:
        return {
            "name": self.name,
            "type": self.type.value,
            "max_level": self.max_level,
            "category": self.category,
            "description": self.description,
            "unlocks_at": self.unlocks_at_th
        }


# Building definitions
BUILDINGS = {
    BuildingType.TOWN_HALL: BuildingInfo("Town Hall", BuildingType.TOWN_HALL, 10, "city", "City center, limits all other buildings", 1),
    BuildingType.COTTAGE: BuildingInfo("Cottage", BuildingType.COTTAGE, 10, "city", "Increases population capacity", 1),
    BuildingType.BARRACKS: BuildingInfo("Barracks", BuildingType.BARRACKS, 10, "military", "Train infantry troops", 1),
    BuildingType.STABLE: BuildingInfo("Stable", BuildingType.STABLE, 10, "military", "Train cavalry troops", 4),
    BuildingType.WORKSHOP: BuildingInfo("Workshop", BuildingType.WORKSHOP, 10, "military", "Build siege weapons", 5),
    BuildingType.FORGE: BuildingInfo("Forge", BuildingType.FORGE, 10, "military", "Improve equipment quality", 5),
    BuildingType.ACADEMY: BuildingInfo("Academy", BuildingType.ACADEMY, 10, "city", "Research technologies", 2),
    BuildingType.INN: BuildingInfo("Inn", BuildingType.INN, 10, "city", "Recruit heroes", 2),
    BuildingType.FEASTING_HALL: BuildingInfo("Feasting Hall", BuildingType.FEASTING_HALL, 10, "city", "Manage heroes", 3),
    BuildingType.EMBASSY: BuildingInfo("Embassy", BuildingType.EMBASSY, 10, "city", "Alliance features", 2),
    BuildingType.MARKETPLACE: BuildingInfo("Marketplace", BuildingType.MARKETPLACE, 10, "city", "Trade resources", 3),
    BuildingType.WAREHOUSE: BuildingInfo("Warehouse", BuildingType.WAREHOUSE, 10, "city", "Protect resources from plunder", 1),
    BuildingType.RALLY_SPOT: BuildingInfo("Rally Spot", BuildingType.RALLY_SPOT, 10, "military", "Deploy armies", 1),
    BuildingType.BEACON_TOWER: BuildingInfo("Beacon Tower", BuildingType.BEACON_TOWER, 10, "special", "Early warning of attacks", 3),
    BuildingType.RELIEF_STATION: BuildingInfo("Relief Station", BuildingType.RELIEF_STATION, 10, "special", "Increase march speed", 5),
    BuildingType.WALLS: BuildingInfo("Walls", BuildingType.WALLS, 10, "military", "City defense", 1),
    BuildingType.FARM: BuildingInfo("Farm", BuildingType.FARM, 10, "resource", "Produce food", 1),
    BuildingType.SAWMILL: BuildingInfo("Sawmill", BuildingType.SAWMILL, 10, "resource", "Produce lumber", 1),
    BuildingType.QUARRY: BuildingInfo("Quarry", BuildingType.QUARRY, 10, "resource", "Produce stone", 1),
    BuildingType.IRONMINE: BuildingInfo("Ironmine", BuildingType.IRONMINE, 10, "resource", "Produce iron", 1),
}


@dataclass
class UpgradeCost:
    """Building upgrade cost"""
    building: str
    current_level: int
    target_level: int
    food: int
    lumber: int
    stone: int
    iron: int
    gold: int
    time_seconds: int
    time_formatted: str
    population_increase: int
    
    def to_dict(self) -> Dict:
        return {
            "building": self.building,
            "level": f"{self.current_level} → {self.target_level}",
            "cost": {
                "food": f"{self.food:,}",
                "lumber": f"{self.lumber:,}",
                "stone": f"{self.stone:,}",
                "iron": f"{self.iron:,}",
                "gold": f"{self.gold:,}"
            },
            "time": self.time_formatted,
            "population_increase": self.population_increase
        }


class BuildingCalculator:
    """
    Calculate building upgrade costs, times, and benefits.
    Includes research and item bonuses.
    """
    
    # Base cost multipliers per level
    COST_BASE = {
        BuildingType.TOWN_HALL: {"food": 500, "lumber": 500, "stone": 500, "iron": 250, "time": 60},
        BuildingType.COTTAGE: {"food": 100, "lumber": 200, "stone": 50, "iron": 0, "time": 30},
        BuildingType.BARRACKS: {"food": 200, "lumber": 300, "stone": 100, "iron": 50, "time": 45},
        BuildingType.ACADEMY: {"food": 300, "lumber": 400, "stone": 200, "iron": 100, "time": 50},
        BuildingType.FARM: {"food": 50, "lumber": 150, "stone": 0, "iron": 0, "time": 20},
        BuildingType.SAWMILL: {"food": 100, "lumber": 50, "stone": 50, "iron": 0, "time": 20},
        BuildingType.QUARRY: {"food": 100, "lumber": 100, "stone": 0, "iron": 50, "time": 20},
        BuildingType.IRONMINE: {"food": 100, "lumber": 150, "stone": 50, "iron": 0, "time": 25},
    }
    
    # Default base for unlisted buildings
    DEFAULT_BASE = {"food": 200, "lumber": 250, "stone": 100, "iron": 50, "time": 40}
    
    # Population per cottage level
    POPULATION_PER_LEVEL = [0, 100, 300, 600, 1000, 1500, 2100, 2800, 3600, 4500, 5500]
    
    # Resource production per building level (per hour)
    PRODUCTION_PER_LEVEL = [0, 100, 200, 350, 550, 800, 1100, 1450, 1850, 2300, 2800]
    
    def __init__(self):
        self.construction_bonus = 0  # % from research
        self.resource_discount = 0  # % from items
        self.hero_politics = 0  # Hero politics stat
    
    def get_building_info(self, building_type: BuildingType) -> BuildingInfo:
        """Get building information"""
        return BUILDINGS.get(building_type)
    
    def calculate_upgrade_cost(self, building_type: BuildingType, 
                               current_level: int, target_level: int = None) -> UpgradeCost:
        """
        Calculate upgrade cost for a building.
        
        Args:
            building_type: Type of building
            current_level: Current level (0 for new building)
            target_level: Target level (default: current + 1)
        
        Returns:
            UpgradeCost with all calculations
        """
        if target_level is None:
            target_level = current_level + 1
        
        building_info = BUILDINGS.get(building_type)
        if not building_info:
            raise ValueError(f"Unknown building: {building_type}")
        
        if target_level > building_info.max_level:
            raise ValueError(f"Max level for {building_info.name} is {building_info.max_level}")
        
        # Get base costs
        base = self.COST_BASE.get(building_type, self.DEFAULT_BASE)
        
        # Calculate cumulative cost for upgrading from current to target
        total_food = 0
        total_lumber = 0
        total_stone = 0
        total_iron = 0
        total_time = 0
        
        for level in range(current_level + 1, target_level + 1):
            multiplier = math.pow(2.5, level - 1)
            
            total_food += int(base["food"] * multiplier)
            total_lumber += int(base["lumber"] * multiplier)
            total_stone += int(base["stone"] * multiplier)
            total_iron += int(base["iron"] * multiplier)
            total_time += int(base["time"] * multiplier)
        
        # Apply bonuses
        discount = self.resource_discount / 100
        total_food = int(total_food * (1 - discount))
        total_lumber = int(total_lumber * (1 - discount))
        total_stone = int(total_stone * (1 - discount))
        total_iron = int(total_iron * (1 - discount))
        
        time_reduction = self.construction_bonus / 100
        if self.hero_politics > 0:
            time_reduction += self.hero_politics / 1000
        total_time = int(total_time * (1 - time_reduction))
        
        # Gold cost (rough estimate)
        gold = (total_food + total_lumber + total_stone + total_iron) // 100
        
        # Format time
        time_formatted = self._format_time(total_time)
        
        # Population increase (for cottages)
        pop_increase = 0
        if building_type == BuildingType.COTTAGE:
            pop_increase = self.POPULATION_PER_LEVEL[target_level] - self.POPULATION_PER_LEVEL[current_level]
        
        return UpgradeCost(
            building=building_info.name,
            current_level=current_level,
            target_level=target_level,
            food=total_food,
            lumber=total_lumber,
            stone=total_stone,
            iron=total_iron,
            gold=gold,
            time_seconds=total_time,
            time_formatted=time_formatted,
            population_increase=pop_increase
        )
    
    def calculate_production(self, building_type: BuildingType, level: int) -> int:
        """Calculate resource production per hour"""
        if building_type not in [BuildingType.FARM, BuildingType.SAWMILL, 
                                  BuildingType.QUARRY, BuildingType.IRONMINE]:
            return 0
        
        if level < 1 or level > 10:
            return 0
        
        return self.PRODUCTION_PER_LEVEL[level]
    
    def calculate_total_production(self, buildings: Dict[BuildingType, List[int]]) -> Dict[str, int]:
        """
        Calculate total resource production from all buildings.
        
        Args:
            buildings: Dict mapping building type to list of building levels
        
        Returns:
            Production per hour for each resource
        """
        production = {"food": 0, "lumber": 0, "stone": 0, "iron": 0}
        
        resource_map = {
            BuildingType.FARM: "food",
            BuildingType.SAWMILL: "lumber",
            BuildingType.QUARRY: "stone",
            BuildingType.IRONMINE: "iron"
        }
        
        for building_type, levels in buildings.items():
            if building_type in resource_map:
                resource = resource_map[building_type]
                for level in levels:
                    production[resource] += self.calculate_production(building_type, level)
        
        return production
    
    def calculate_population(self, cottage_levels: List[int]) -> int:
        """Calculate total population from cottages"""
        total = 0
        for level in cottage_levels:
            if 1 <= level <= 10:
                total += self.POPULATION_PER_LEVEL[level]
        return total
    
    def get_optimal_build_order(self, target_th_level: int) -> List[Tuple[BuildingType, int]]:
        """Get recommended build order to reach target TH level"""
        order = []
        
        for th in range(1, target_th_level + 1):
            order.append((BuildingType.TOWN_HALL, th))
            
            # Required buildings per TH level
            if th >= 2:
                order.append((BuildingType.ACADEMY, min(th, 10)))
                order.append((BuildingType.INN, min(th, 10)))
            
            if th >= 3:
                order.append((BuildingType.FEASTING_HALL, min(th, 10)))
                order.append((BuildingType.MARKETPLACE, min(th, 10)))
            
            if th >= 4:
                order.append((BuildingType.STABLE, min(th, 10)))
            
            if th >= 5:
                order.append((BuildingType.WORKSHOP, min(th, 10)))
                order.append((BuildingType.FORGE, min(th, 10)))
            
            # Always upgrade resources
            order.append((BuildingType.FARM, min(th, 10)))
            order.append((BuildingType.SAWMILL, min(th, 10)))
            order.append((BuildingType.QUARRY, min(th, 10)))
            order.append((BuildingType.IRONMINE, min(th, 10)))
        
        return order
    
    def estimate_time_to_level(self, building_type: BuildingType, 
                               target_level: int, current_level: int = 0) -> int:
        """Estimate total time to reach target level"""
        cost = self.calculate_upgrade_cost(building_type, current_level, target_level)
        return cost.time_seconds
    
    def set_construction_bonus(self, level: int):
        """Set construction research bonus (each level = ~5%)"""
        self.construction_bonus = level * 5
    
    def set_hero_politics(self, politics: int):
        """Set hero politics stat for construction speed"""
        self.hero_politics = politics
    
    def _format_time(self, seconds: int) -> str:
        """Format seconds to human readable time"""
        if seconds < 60:
            return f"{seconds}s"
        
        minutes = seconds // 60
        if minutes < 60:
            return f"{minutes}m {seconds % 60}s"
        
        hours = minutes // 60
        minutes = minutes % 60
        
        if hours < 24:
            return f"{hours}h {minutes}m"
        
        days = hours // 24
        hours = hours % 24
        return f"{days}d {hours}h {minutes}m"
    
    def compare_buildings(self, type_a: BuildingType, type_b: BuildingType, level: int) -> Dict:
        """Compare two buildings at same level"""
        info_a = BUILDINGS[type_a]
        info_b = BUILDINGS[type_b]
        
        cost_a = self.calculate_upgrade_cost(type_a, 0, level)
        cost_b = self.calculate_upgrade_cost(type_b, 0, level)
        
        return {
            "building_a": info_a.to_dict(),
            "building_b": info_b.to_dict(),
            "cost_comparison": {
                "food_diff": cost_a.food - cost_b.food,
                "lumber_diff": cost_a.lumber - cost_b.lumber,
                "time_diff": cost_a.time_seconds - cost_b.time_seconds
            }
        }
