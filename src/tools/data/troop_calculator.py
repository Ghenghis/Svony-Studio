"""
Svony Studio - Troop Calculator
Calculate troop training costs, times, and combat statistics
"""
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum


class TroopType(Enum):
    """Troop types"""
    WORKER = "worker"
    WARRIOR = "warrior"
    SCOUT = "scout"
    PIKEMAN = "pikeman"
    SWORDSMAN = "swordsman"
    ARCHER = "archer"
    CAVALRY = "cavalry"
    CATAPHRACT = "cataphract"
    TRANSPORTER = "transporter"
    BALLISTA = "ballista"
    RAM = "ram"
    CATAPULT = "catapult"


@dataclass
class TroopStats:
    """Troop statistics"""
    name: str
    food: int
    lumber: int
    stone: int
    iron: int
    population: int
    time_seconds: int
    attack: int
    defense: int
    life: int
    speed: int
    range: int
    load: int
    upkeep: float
    tier: int
    
    def to_dict(self) -> Dict:
        return {
            "name": self.name,
            "cost": {
                "food": self.food,
                "lumber": self.lumber,
                "stone": self.stone,
                "iron": self.iron
            },
            "population": self.population,
            "time": self.time_seconds,
            "combat": {
                "attack": self.attack,
                "defense": self.defense,
                "life": self.life,
                "speed": self.speed,
                "range": self.range
            },
            "load": self.load,
            "upkeep": self.upkeep,
            "tier": self.tier
        }


# Base troop data
TROOP_DATA = {
    TroopType.WORKER: TroopStats("Worker", 50, 150, 0, 10, 1, 15, 5, 5, 20, 180, 20, 20, 0.5, 1),
    TroopType.WARRIOR: TroopStats("Warrior", 100, 50, 0, 30, 1, 20, 50, 50, 100, 200, 20, 10, 1.0, 1),
    TroopType.SCOUT: TroopStats("Scout", 100, 100, 0, 50, 2, 30, 20, 20, 50, 3000, 20, 5, 1.5, 2),
    TroopType.PIKEMAN: TroopStats("Pikeman", 250, 100, 0, 150, 1, 40, 150, 150, 200, 300, 20, 15, 2.0, 2),
    TroopType.SWORDSMAN: TroopStats("Swordsman", 200, 50, 0, 250, 1, 50, 200, 180, 250, 275, 20, 20, 2.5, 3),
    TroopType.ARCHER: TroopStats("Archer", 300, 350, 0, 100, 1, 45, 120, 50, 100, 250, 1200, 10, 2.0, 3),
    TroopType.CAVALRY: TroopStats("Cavalry", 500, 100, 0, 350, 3, 90, 250, 180, 300, 1000, 20, 30, 4.0, 4),
    TroopType.CATAPHRACT: TroopStats("Cataphract", 750, 200, 0, 500, 4, 150, 350, 350, 500, 750, 20, 45, 6.0, 5),
    TroopType.TRANSPORTER: TroopStats("Transporter", 200, 500, 0, 200, 2, 60, 10, 10, 100, 150, 20, 5000, 3.0, 2),
    TroopType.BALLISTA: TroopStats("Ballista", 900, 600, 0, 400, 6, 300, 450, 160, 320, 100, 1400, 50, 8.0, 5),
    TroopType.RAM: TroopStats("Ram", 1000, 800, 0, 500, 6, 400, 200, 300, 600, 120, 20, 60, 8.0, 5),
    TroopType.CATAPULT: TroopStats("Catapult", 1500, 1000, 500, 800, 8, 600, 600, 200, 480, 80, 1500, 75, 10.0, 6),
}


@dataclass
class TrainingResult:
    """Training calculation result"""
    troop_type: str
    quantity: int
    food: int
    lumber: int
    stone: int
    iron: int
    population: int
    time_seconds: int
    time_formatted: str
    total_attack: int
    total_defense: int
    total_life: int
    load_capacity: int
    upkeep_per_hour: float
    
    def to_dict(self) -> Dict:
        return {
            "troop": self.troop_type,
            "quantity": f"{self.quantity:,}",
            "cost": {
                "food": f"{self.food:,}",
                "lumber": f"{self.lumber:,}",
                "stone": f"{self.stone:,}",
                "iron": f"{self.iron:,}"
            },
            "population": f"{self.population:,}",
            "time": self.time_formatted,
            "combat": {
                "attack": f"{self.total_attack:,}",
                "defense": f"{self.total_defense:,}",
                "life": f"{self.total_life:,}"
            },
            "load": f"{self.load_capacity:,}",
            "upkeep": f"{self.upkeep_per_hour:,.1f}/hr"
        }


class TroopCalculator:
    """
    Calculate troop training costs, times, and combat power.
    Includes bonuses from research, heroes, and items.
    """
    
    def __init__(self):
        self.research_bonuses = {
            "military_science": 0,  # Training time reduction %
            "iron_working": 0,      # Attack bonus %
            "medicine": 0,          # Life bonus %
            "horseback_riding": 0,  # Cavalry speed bonus %
            "archery": 0,           # Archer bonus %
        }
        
        self.hero_bonuses = {
            "attack": 0,
            "defense": 0,
            "politics": 0,  # Training speed
            "intelligence": 0,
        }
        
        self.item_bonuses = {
            "training_speed": 0,  # %
            "resource_discount": 0,  # %
        }
    
    def get_troop_stats(self, troop_type: TroopType) -> TroopStats:
        """Get base stats for a troop type"""
        return TROOP_DATA.get(troop_type)
    
    def calculate_training(self, troop_type: TroopType, quantity: int,
                          apply_bonuses: bool = True) -> TrainingResult:
        """
        Calculate resources and time needed to train troops.
        
        Args:
            troop_type: Type of troop to train
            quantity: Number of troops
            apply_bonuses: Whether to apply research/hero bonuses
        
        Returns:
            TrainingResult with all calculations
        """
        stats = TROOP_DATA.get(troop_type)
        if not stats:
            raise ValueError(f"Unknown troop type: {troop_type}")
        
        # Base calculations
        food = stats.food * quantity
        lumber = stats.lumber * quantity
        stone = stats.stone * quantity
        iron = stats.iron * quantity
        population = stats.population * quantity
        time_seconds = stats.time_seconds * quantity
        
        # Apply bonuses
        if apply_bonuses:
            # Resource discount
            discount = self.item_bonuses["resource_discount"] / 100
            food = int(food * (1 - discount))
            lumber = int(lumber * (1 - discount))
            stone = int(stone * (1 - discount))
            iron = int(iron * (1 - discount))
            
            # Training time reduction
            time_reduction = (self.research_bonuses["military_science"] + 
                            self.item_bonuses["training_speed"]) / 100
            time_seconds = int(time_seconds * (1 - time_reduction))
            
            # Hero politics bonus (rough estimate)
            if self.hero_bonuses["politics"] > 0:
                time_seconds = int(time_seconds * (1 - self.hero_bonuses["politics"] / 1000))
        
        # Combat stats
        attack_bonus = 1 + (self.research_bonuses["iron_working"] / 100)
        life_bonus = 1 + (self.research_bonuses["medicine"] / 100)
        
        total_attack = int(stats.attack * quantity * attack_bonus)
        total_defense = int(stats.defense * quantity)
        total_life = int(stats.life * quantity * life_bonus)
        load_capacity = stats.load * quantity
        upkeep = stats.upkeep * quantity
        
        # Format time
        hours = time_seconds // 3600
        minutes = (time_seconds % 3600) // 60
        seconds = time_seconds % 60
        
        if hours > 24:
            days = hours // 24
            hours = hours % 24
            time_formatted = f"{days}d {hours:02d}h {minutes:02d}m"
        else:
            time_formatted = f"{hours:02d}h {minutes:02d}m {seconds:02d}s"
        
        return TrainingResult(
            troop_type=stats.name,
            quantity=quantity,
            food=food,
            lumber=lumber,
            stone=stone,
            iron=iron,
            population=population,
            time_seconds=time_seconds,
            time_formatted=time_formatted,
            total_attack=total_attack,
            total_defense=total_defense,
            total_life=total_life,
            load_capacity=load_capacity,
            upkeep_per_hour=upkeep
        )
    
    def calculate_army(self, army: Dict[TroopType, int]) -> Dict:
        """
        Calculate combined stats for a full army.
        
        Args:
            army: Dictionary of troop types and quantities
        
        Returns:
            Combined army statistics
        """
        total_troops = 0
        total_food = 0
        total_lumber = 0
        total_stone = 0
        total_iron = 0
        total_pop = 0
        total_attack = 0
        total_defense = 0
        total_life = 0
        total_load = 0
        total_upkeep = 0
        slowest_speed = float('inf')
        
        for troop_type, quantity in army.items():
            if quantity <= 0:
                continue
            
            result = self.calculate_training(troop_type, quantity)
            stats = TROOP_DATA[troop_type]
            
            total_troops += quantity
            total_food += result.food
            total_lumber += result.lumber
            total_stone += result.stone
            total_iron += result.iron
            total_pop += result.population
            total_attack += result.total_attack
            total_defense += result.total_defense
            total_life += result.total_life
            total_load += result.load_capacity
            total_upkeep += result.upkeep_per_hour
            
            slowest_speed = min(slowest_speed, stats.speed)
        
        return {
            "total_troops": total_troops,
            "cost": {
                "food": total_food,
                "lumber": total_lumber,
                "stone": total_stone,
                "iron": total_iron,
                "total": total_food + total_lumber + total_stone + total_iron
            },
            "population": total_pop,
            "combat": {
                "attack": total_attack,
                "defense": total_defense,
                "life": total_life,
                "power": total_attack + total_defense + total_life
            },
            "load_capacity": total_load,
            "march_speed": slowest_speed,
            "upkeep_per_hour": total_upkeep
        }
    
    def set_research_bonus(self, research: str, level: int):
        """Set research bonus level"""
        # Each level typically gives ~5% bonus
        if research in self.research_bonuses:
            self.research_bonuses[research] = level * 5
    
    def set_hero_stats(self, attack: int = 0, defense: int = 0, 
                      politics: int = 0, intelligence: int = 0):
        """Set hero bonus stats"""
        self.hero_bonuses["attack"] = attack
        self.hero_bonuses["defense"] = defense
        self.hero_bonuses["politics"] = politics
        self.hero_bonuses["intelligence"] = intelligence
    
    def compare_troops(self, troop_a: TroopType, troop_b: TroopType) -> Dict:
        """Compare two troop types"""
        stats_a = TROOP_DATA[troop_a]
        stats_b = TROOP_DATA[troop_b]
        
        return {
            "troop_a": stats_a.to_dict(),
            "troop_b": stats_b.to_dict(),
            "comparison": {
                "attack": stats_a.attack - stats_b.attack,
                "defense": stats_a.defense - stats_b.defense,
                "life": stats_a.life - stats_b.life,
                "speed": stats_a.speed - stats_b.speed,
                "cost_efficiency": (stats_a.attack + stats_a.defense) / (stats_a.food + stats_a.lumber + stats_a.iron) -
                                 (stats_b.attack + stats_b.defense) / (stats_b.food + stats_b.lumber + stats_b.iron)
            }
        }
    
    def get_recommended_composition(self, purpose: str = "attack") -> Dict[TroopType, float]:
        """Get recommended troop composition for a purpose"""
        compositions = {
            "attack": {
                TroopType.ARCHER: 0.60,
                TroopType.CAVALRY: 0.20,
                TroopType.CATAPHRACT: 0.10,
                TroopType.CATAPULT: 0.10,
            },
            "defense": {
                TroopType.ARCHER: 0.50,
                TroopType.PIKEMAN: 0.30,
                TroopType.SWORDSMAN: 0.20,
            },
            "farming": {
                TroopType.ARCHER: 0.80,
                TroopType.CAVALRY: 0.15,
                TroopType.SCOUT: 0.05,
            },
            "transport": {
                TroopType.TRANSPORTER: 1.0,
            },
            "glitch_wave": {
                TroopType.CATAPULT: 1.0,  # 33K catas per wave
            }
        }
        
        return compositions.get(purpose, compositions["attack"])
    
    def calculate_upkeep_sustainability(self, army: Dict[TroopType, int], 
                                        food_production: int) -> Dict:
        """Calculate if food production can sustain army"""
        army_stats = self.calculate_army(army)
        upkeep = army_stats["upkeep_per_hour"]
        
        surplus = food_production - upkeep
        hours_sustainable = float('inf') if surplus >= 0 else abs(1000000 / surplus)
        
        return {
            "production_per_hour": food_production,
            "upkeep_per_hour": upkeep,
            "surplus_per_hour": surplus,
            "sustainable": surplus >= 0,
            "hours_until_starvation": hours_sustainable if surplus < 0 else None
        }
