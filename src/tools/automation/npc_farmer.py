"""
Svony Studio - NPC Farmer
Automated NPC farming for resources and medals
"""
from typing import Dict, List, Optional, Callable, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import threading
import time
import random


class NPCLevel(Enum):
    """NPC city levels"""
    LEVEL_1 = 1
    LEVEL_2 = 2
    LEVEL_3 = 3
    LEVEL_4 = 4
    LEVEL_5 = 5
    LEVEL_6 = 6
    LEVEL_7 = 7
    LEVEL_8 = 8
    LEVEL_9 = 9
    LEVEL_10 = 10


@dataclass
class NPCTarget:
    """NPC target for farming"""
    x: int
    y: int
    level: int
    last_attacked: Optional[datetime] = None
    attack_count: int = 0
    total_resources: int = 0
    distance: float = 0.0
    
    def to_dict(self) -> Dict:
        return {
            "coords": f"({self.x}, {self.y})",
            "level": self.level,
            "last_attacked": self.last_attacked.isoformat() if self.last_attacked else None,
            "attack_count": self.attack_count,
            "total_resources": self.total_resources,
            "distance": round(self.distance, 2)
        }


@dataclass
class FarmingSession:
    """Farming session tracking"""
    id: str
    start_time: datetime
    end_time: Optional[datetime] = None
    attacks_sent: int = 0
    resources_gained: int = 0
    medals_gained: int = 0
    troops_lost: int = 0
    is_active: bool = True
    
    def to_dict(self) -> Dict:
        duration = (self.end_time or datetime.now()) - self.start_time
        return {
            "id": self.id,
            "duration": str(duration),
            "attacks": self.attacks_sent,
            "resources": self.resources_gained,
            "medals": self.medals_gained,
            "troops_lost": self.troops_lost,
            "active": self.is_active
        }


# Recommended troop compositions for NPC farming
NPC_COMPOSITIONS = {
    1: {"archer": 200},
    2: {"archer": 500},
    3: {"archer": 1000},
    4: {"archer": 2500, "warrior": 500},
    5: {"archer": 5000, "warrior": 1000},
    6: {"archer": 10000, "cavalry": 2000},
    7: {"archer": 20000, "cavalry": 5000},
    8: {"archer": 40000, "cataphract": 5000},
    9: {"archer": 80000, "cataphract": 10000},
    10: {"archer": 100000, "cataphract": 20000, "ballista": 5000}
}


class NPCFarmer:
    """
    Automated NPC farming system.
    Scans for NPCs, calculates optimal targets, and farms for resources/medals.
    """
    
    # Resource estimates per NPC level
    RESOURCE_PER_LEVEL = {
        1: 5000, 2: 10000, 3: 25000, 4: 50000, 5: 100000,
        6: 200000, 7: 400000, 8: 800000, 9: 1500000, 10: 3000000
    }
    
    # Medal drop rates (approximate)
    MEDAL_CHANCE = {
        5: 0.1, 6: 0.15, 7: 0.2, 8: 0.3, 9: 0.4, 10: 0.5
    }
    
    def __init__(self,
                 command_executor=None,
                 army_automation=None,
                 on_attack_sent: Optional[Callable[[NPCTarget], None]] = None,
                 on_loot_received: Optional[Callable[[Dict], None]] = None):
        self.command_executor = command_executor
        self.army_automation = army_automation
        self.on_attack_sent = on_attack_sent
        self.on_loot_received = on_loot_received
        
        self.npc_targets: Dict[Tuple[int, int], NPCTarget] = {}
        self.sessions: Dict[str, FarmingSession] = {}
        self.current_session: Optional[FarmingSession] = None
        
        # Settings
        self.target_levels: List[int] = [5, 6, 7, 8]  # Default target levels
        self.max_distance: float = 20.0  # Max distance from city
        self.min_interval: int = 300  # Min seconds between attacks on same NPC
        self.concurrent_attacks: int = 5  # Max concurrent attacks
        self.hero_id: Optional[str] = None
        self.city_x: int = 0
        self.city_y: int = 0
        
        # State
        self._farming_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._attack_queue: List[NPCTarget] = []
    
    def set_city_position(self, x: int, y: int):
        """Set the farming city position"""
        self.city_x = x
        self.city_y = y
        # Recalculate distances
        for target in self.npc_targets.values():
            target.distance = self._calculate_distance(x, y, target.x, target.y)
    
    def add_npc_target(self, x: int, y: int, level: int):
        """Add an NPC target"""
        key = (x, y)
        distance = self._calculate_distance(self.city_x, self.city_y, x, y)
        
        self.npc_targets[key] = NPCTarget(
            x=x, y=y, level=level, distance=distance
        )
    
    def remove_npc_target(self, x: int, y: int):
        """Remove an NPC target"""
        key = (x, y)
        if key in self.npc_targets:
            del self.npc_targets[key]
    
    def scan_for_npcs(self, center_x: int, center_y: int, radius: int = 20,
                      levels: List[int] = None) -> List[NPCTarget]:
        """
        Scan area for NPC targets.
        In a real implementation, this would query the game server.
        """
        levels = levels or self.target_levels
        found = []
        
        # Simulate finding NPCs (in real implementation, query server)
        # For now, generate some random NPCs for testing
        for _ in range(10):
            x = center_x + random.randint(-radius, radius)
            y = center_y + random.randint(-radius, radius)
            level = random.choice(levels)
            
            self.add_npc_target(x, y, level)
            found.append(self.npc_targets[(x, y)])
        
        return found
    
    def start_farming(self, city_id: str):
        """Start automated NPC farming"""
        if self._farming_thread and self._farming_thread.is_alive():
            return
        
        # Create session
        session_id = f"farm_{int(time.time())}"
        self.current_session = FarmingSession(
            id=session_id,
            start_time=datetime.now()
        )
        self.sessions[session_id] = self.current_session
        
        self._stop_event.clear()
        self._farming_thread = threading.Thread(
            target=self._farming_loop,
            args=(city_id,),
            daemon=True
        )
        self._farming_thread.start()
    
    def stop_farming(self):
        """Stop automated farming"""
        self._stop_event.set()
        
        if self.current_session:
            self.current_session.is_active = False
            self.current_session.end_time = datetime.now()
        
        if self._farming_thread:
            self._farming_thread.join(timeout=5.0)
    
    def _farming_loop(self, city_id: str):
        """Main farming loop"""
        while not self._stop_event.is_set():
            # Get available targets
            targets = self._get_available_targets()
            
            # Sort by efficiency (level/distance)
            targets.sort(key=lambda t: t.level / max(t.distance, 1), reverse=True)
            
            # Check concurrent attack limit
            if self.army_automation:
                active_attacks = self.army_automation.get_march_count(city_id)
                available_slots = self.concurrent_attacks - active_attacks
            else:
                available_slots = self.concurrent_attacks
            
            # Send attacks
            for target in targets[:available_slots]:
                if self._stop_event.is_set():
                    break
                
                self._attack_npc(city_id, target)
                time.sleep(1)  # Small delay between attacks
            
            # Wait before next cycle
            self._stop_event.wait(30)  # Check every 30 seconds
    
    def _get_available_targets(self) -> List[NPCTarget]:
        """Get NPCs available for attack"""
        now = datetime.now()
        available = []
        
        for target in self.npc_targets.values():
            # Check level filter
            if target.level not in self.target_levels:
                continue
            
            # Check distance
            if target.distance > self.max_distance:
                continue
            
            # Check cooldown
            if target.last_attacked:
                elapsed = (now - target.last_attacked).total_seconds()
                if elapsed < self.min_interval:
                    continue
            
            available.append(target)
        
        return available
    
    def _attack_npc(self, city_id: str, target: NPCTarget):
        """Send attack to NPC"""
        # Get recommended troop composition
        troops = NPC_COMPOSITIONS.get(target.level, {"archer": 1000})
        
        # Create troops object
        from .army_automation import TroopCount, MarchType
        troop_count = TroopCount(**troops)
        
        # Send attack
        if self.army_automation:
            self.army_automation.create_march(
                city_id=city_id,
                march_type=MarchType.ATTACK,
                target_x=target.x,
                target_y=target.y,
                troops=troop_count,
                hero_id=self.hero_id
            )
        elif self.command_executor:
            self.command_executor.attack(
                city_id, target.x, target.y, troops, self.hero_id
            )
        
        # Update target
        target.last_attacked = datetime.now()
        target.attack_count += 1
        
        # Update session
        if self.current_session:
            self.current_session.attacks_sent += 1
            # Estimate resources (actual would come from battle report)
            estimated_loot = self.RESOURCE_PER_LEVEL.get(target.level, 0)
            self.current_session.resources_gained += estimated_loot
            target.total_resources += estimated_loot
        
        # Callback
        if self.on_attack_sent:
            self.on_attack_sent(target)
    
    def _calculate_distance(self, x1: int, y1: int, x2: int, y2: int) -> float:
        """Calculate distance between coordinates"""
        import math
        return math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)
    
    # Configuration methods
    def set_target_levels(self, levels: List[int]):
        """Set which NPC levels to target"""
        self.target_levels = [l for l in levels if 1 <= l <= 10]
    
    def set_max_distance(self, distance: float):
        """Set maximum farming distance"""
        self.max_distance = distance
    
    def set_attack_interval(self, seconds: int):
        """Set minimum interval between attacks on same NPC"""
        self.min_interval = max(60, seconds)  # Minimum 60 seconds
    
    def set_concurrent_attacks(self, count: int):
        """Set max concurrent attacks"""
        self.concurrent_attacks = max(1, min(10, count))
    
    def set_hero(self, hero_id: str):
        """Set hero for farming attacks"""
        self.hero_id = hero_id
    
    # Statistics
    def get_targets(self, level: int = None) -> List[NPCTarget]:
        """Get NPC targets, optionally filtered by level"""
        targets = list(self.npc_targets.values())
        if level:
            targets = [t for t in targets if t.level == level]
        return targets
    
    def get_target_count(self) -> Dict[int, int]:
        """Get count of targets by level"""
        counts = {}
        for target in self.npc_targets.values():
            counts[target.level] = counts.get(target.level, 0) + 1
        return counts
    
    def get_session_stats(self, session_id: str = None) -> Dict:
        """Get farming session statistics"""
        session = self.sessions.get(session_id) if session_id else self.current_session
        if not session:
            return {}
        
        return session.to_dict()
    
    def get_all_stats(self) -> Dict:
        """Get overall farming statistics"""
        total_attacks = sum(s.attacks_sent for s in self.sessions.values())
        total_resources = sum(s.resources_gained for s in self.sessions.values())
        total_medals = sum(s.medals_gained for s in self.sessions.values())
        
        return {
            "total_targets": len(self.npc_targets),
            "targets_by_level": self.get_target_count(),
            "total_sessions": len(self.sessions),
            "total_attacks": total_attacks,
            "total_resources": total_resources,
            "total_medals": total_medals,
            "is_farming": self.current_session.is_active if self.current_session else False
        }
    
    def clear_targets(self):
        """Clear all NPC targets"""
        self.npc_targets.clear()
    
    def export_targets(self) -> List[Dict]:
        """Export NPC targets as list of dicts"""
        return [t.to_dict() for t in self.npc_targets.values()]
