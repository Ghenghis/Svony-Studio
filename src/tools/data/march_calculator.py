"""
Svony Studio - March Calculator
Calculate march times, distances, and optimal routes
"""
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import math


@dataclass
class Coordinates:
    """Map coordinates"""
    x: int
    y: int
    
    def __str__(self) -> str:
        return f"({self.x}, {self.y})"
    
    def distance_to(self, other: 'Coordinates') -> float:
        """Calculate distance to another coordinate"""
        return math.sqrt((other.x - self.x) ** 2 + (other.y - self.y) ** 2)


@dataclass
class MarchRoute:
    """March route information"""
    start: Coordinates
    end: Coordinates
    distance: float
    base_time_seconds: int
    adjusted_time_seconds: int
    speed_used: int
    
    @property
    def time_formatted(self) -> str:
        seconds = self.adjusted_time_seconds
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        secs = seconds % 60
        
        if hours > 0:
            return f"{hours}h {minutes:02d}m {secs:02d}s"
        elif minutes > 0:
            return f"{minutes}m {secs:02d}s"
        return f"{secs}s"
    
    def to_dict(self) -> Dict:
        return {
            "start": str(self.start),
            "end": str(self.end),
            "distance": round(self.distance, 2),
            "time": self.time_formatted,
            "time_seconds": self.adjusted_time_seconds,
            "speed": self.speed_used
        }


# Troop speeds
TROOP_SPEEDS = {
    "worker": 180,
    "warrior": 200,
    "scout": 3000,
    "pikeman": 300,
    "swordsman": 275,
    "archer": 250,
    "cavalry": 1000,
    "cataphract": 750,
    "transporter": 150,
    "ballista": 100,
    "ram": 120,
    "catapult": 80,
}


class MarchCalculator:
    """
    Calculate march times and optimize routes.
    Accounts for troop speeds, research, items, and terrain.
    """
    
    # Base time per tile (seconds)
    BASE_TIME_PER_TILE = 60
    
    def __init__(self):
        # Bonuses
        self.compass_level = 0  # +5% speed per level
        self.relief_station_level = 0  # +10% speed per level
        self.hero_speed_bonus = 0  # Hero speed bonus %
        self.item_speed_bonus = 0  # Item speed bonus %
        self.alliance_speed_bonus = 0  # Alliance tech bonus %
    
    def calculate_distance(self, start: Tuple[int, int], 
                          end: Tuple[int, int]) -> float:
        """Calculate distance between two points"""
        start_coord = Coordinates(start[0], start[1])
        end_coord = Coordinates(end[0], end[1])
        return start_coord.distance_to(end_coord)
    
    def get_army_speed(self, troops: Dict[str, int]) -> int:
        """Get army speed (limited by slowest troop)"""
        if not troops:
            return 0
        
        min_speed = float('inf')
        for troop_name, count in troops.items():
            if count <= 0:
                continue
            speed = TROOP_SPEEDS.get(troop_name, 100)
            min_speed = min(min_speed, speed)
        
        return int(min_speed) if min_speed != float('inf') else 0
    
    def calculate_march_time(self, start: Tuple[int, int], end: Tuple[int, int],
                            troops: Dict[str, int] = None,
                            speed_override: int = None) -> MarchRoute:
        """
        Calculate march time between two points.
        
        Args:
            start: Starting coordinates (x, y)
            end: Ending coordinates (x, y)
            troops: Troop composition (determines speed)
            speed_override: Override calculated speed
        
        Returns:
            MarchRoute with time calculation
        """
        start_coord = Coordinates(start[0], start[1])
        end_coord = Coordinates(end[0], end[1])
        
        distance = start_coord.distance_to(end_coord)
        
        # Get speed
        if speed_override:
            speed = speed_override
        elif troops:
            speed = self.get_army_speed(troops)
        else:
            speed = 250  # Default (archer speed)
        
        # Base time calculation
        # Time = Distance * BaseTimePerTile / Speed * 100
        base_time = int(distance * self.BASE_TIME_PER_TILE * 100 / max(speed, 1))
        
        # Apply bonuses
        total_bonus = self._calculate_speed_bonus()
        adjusted_time = int(base_time / (1 + total_bonus / 100))
        
        return MarchRoute(
            start=start_coord,
            end=end_coord,
            distance=distance,
            base_time_seconds=base_time,
            adjusted_time_seconds=adjusted_time,
            speed_used=speed
        )
    
    def _calculate_speed_bonus(self) -> float:
        """Calculate total speed bonus percentage"""
        bonus = 0.0
        
        # Compass research (5% per level)
        bonus += self.compass_level * 5
        
        # Relief Station (10% per level)
        bonus += self.relief_station_level * 10
        
        # Hero bonus
        bonus += self.hero_speed_bonus
        
        # Item bonus
        bonus += self.item_speed_bonus
        
        # Alliance bonus
        bonus += self.alliance_speed_bonus
        
        return bonus
    
    def find_optimal_composition(self, start: Tuple[int, int], end: Tuple[int, int],
                                 available_troops: Dict[str, int],
                                 target_attack: int = 0) -> Dict:
        """
        Find optimal troop composition for fastest march with required attack.
        
        Args:
            start: Starting coordinates
            end: Ending coordinates
            available_troops: Available troops
            target_attack: Minimum attack power needed
        
        Returns:
            Optimal composition and march time
        """
        # Sort troops by speed (fastest first)
        sorted_troops = sorted(
            [(name, count, TROOP_SPEEDS.get(name, 100)) 
             for name, count in available_troops.items() if count > 0],
            key=lambda x: x[2],
            reverse=True
        )
        
        # Build composition from fastest troops
        composition = {}
        current_attack = 0
        
        # Troop attack values (simplified)
        TROOP_ATTACKS = {
            "scout": 20, "cavalry": 250, "cataphract": 350,
            "archer": 120, "swordsman": 200, "pikeman": 150,
            "warrior": 50, "ballista": 450, "catapult": 600,
            "ram": 200, "transporter": 10, "worker": 5
        }
        
        for name, count, speed in sorted_troops:
            if current_attack >= target_attack:
                break
            
            attack_per = TROOP_ATTACKS.get(name, 50)
            needed_attack = target_attack - current_attack
            needed_count = min(count, (needed_attack // attack_per) + 1)
            
            if needed_count > 0:
                composition[name] = needed_count
                current_attack += needed_count * attack_per
        
        # Calculate march time with this composition
        route = self.calculate_march_time(start, end, composition)
        
        return {
            "composition": composition,
            "total_troops": sum(composition.values()),
            "total_attack": current_attack,
            "march_time": route.time_formatted,
            "army_speed": route.speed_used
        }
    
    def calculate_round_trip(self, start: Tuple[int, int], end: Tuple[int, int],
                            troops: Dict[str, int] = None,
                            stay_time_seconds: int = 0) -> Dict:
        """Calculate round trip time"""
        outbound = self.calculate_march_time(start, end, troops)
        return_trip = self.calculate_march_time(end, start, troops)
        
        total_seconds = outbound.adjusted_time_seconds + return_trip.adjusted_time_seconds + stay_time_seconds
        
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        
        return {
            "outbound": outbound.to_dict(),
            "return": return_trip.to_dict(),
            "stay_time": stay_time_seconds,
            "total_time": f"{hours}h {minutes:02d}m",
            "total_seconds": total_seconds
        }
    
    def find_targets_in_range(self, center: Tuple[int, int],
                             max_time_seconds: int,
                             troops: Dict[str, int] = None) -> Dict:
        """Find how far troops can march in given time"""
        speed = self.get_army_speed(troops) if troops else 250
        bonus = self._calculate_speed_bonus()
        
        # Reverse calculation: distance = time * speed / (base_time * 100) * (1 + bonus/100)
        max_distance = (max_time_seconds * speed * (1 + bonus / 100)) / (self.BASE_TIME_PER_TILE * 100)
        
        return {
            "center": f"({center[0]}, {center[1]})",
            "max_time": f"{max_time_seconds // 60}m",
            "max_distance": round(max_distance, 2),
            "speed_used": speed,
            "bonus_applied": f"{bonus}%",
            "coverage_area": f"{round(max_distance * 2, 2)} x {round(max_distance * 2, 2)} tiles"
        }
    
    def compare_routes(self, start: Tuple[int, int],
                      destinations: List[Tuple[int, int]],
                      troops: Dict[str, int] = None) -> List[Dict]:
        """Compare march times to multiple destinations"""
        routes = []
        
        for dest in destinations:
            route = self.calculate_march_time(start, dest, troops)
            routes.append({
                "destination": str(route.end),
                "distance": round(route.distance, 2),
                "time": route.time_formatted,
                "time_seconds": route.adjusted_time_seconds
            })
        
        # Sort by time
        routes.sort(key=lambda x: x["time_seconds"])
        
        return routes
    
    def set_compass_level(self, level: int):
        """Set compass research level"""
        self.compass_level = max(0, min(10, level))
    
    def set_relief_station_level(self, level: int):
        """Set relief station level"""
        self.relief_station_level = max(0, min(10, level))
    
    def set_hero_speed(self, bonus: int):
        """Set hero speed bonus"""
        self.hero_speed_bonus = max(0, bonus)
    
    def get_settings(self) -> Dict:
        """Get current calculator settings"""
        return {
            "compass_level": self.compass_level,
            "relief_station_level": self.relief_station_level,
            "hero_speed_bonus": f"{self.hero_speed_bonus}%",
            "item_speed_bonus": f"{self.item_speed_bonus}%",
            "alliance_speed_bonus": f"{self.alliance_speed_bonus}%",
            "total_bonus": f"{self._calculate_speed_bonus()}%"
        }
