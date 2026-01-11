"""
Svony Studio - Army Automation
Automated army management, marching, attacks, and defense
"""
from typing import Dict, List, Optional, Callable, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import threading
import time
import math


class MarchType(Enum):
    """Types of army marches"""
    ATTACK = "attack"
    SCOUT = "scout"
    TRANSPORT = "transport"
    REINFORCE = "reinforce"
    RECALL = "recall"
    OCCUPY = "occupy"


class MarchStatus(Enum):
    """March status"""
    PREPARING = "preparing"
    MARCHING = "marching"
    FIGHTING = "fighting"
    RETURNING = "returning"
    ARRIVED = "arrived"
    CANCELLED = "cancelled"


@dataclass
class TroopCount:
    """Troop counts by type"""
    worker: int = 0
    warrior: int = 0
    scout: int = 0
    pikeman: int = 0
    swordsman: int = 0
    archer: int = 0
    cavalry: int = 0
    cataphract: int = 0
    transporter: int = 0
    ballista: int = 0
    ram: int = 0
    catapult: int = 0
    
    def total(self) -> int:
        return sum([
            self.worker, self.warrior, self.scout, self.pikeman,
            self.swordsman, self.archer, self.cavalry, self.cataphract,
            self.transporter, self.ballista, self.ram, self.catapult
        ])
    
    def to_dict(self) -> Dict[str, int]:
        return {
            "worker": self.worker,
            "warrior": self.warrior,
            "scout": self.scout,
            "pikeman": self.pikeman,
            "swordsman": self.swordsman,
            "archer": self.archer,
            "cavalry": self.cavalry,
            "cataphract": self.cataphract,
            "transporter": self.transporter,
            "ballista": self.ballista,
            "ram": self.ram,
            "catapult": self.catapult
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, int]) -> 'TroopCount':
        return cls(**{k: v for k, v in data.items() if hasattr(cls, k)})


@dataclass
class March:
    """Represents an army march"""
    id: str
    city_id: str
    march_type: MarchType
    status: MarchStatus
    troops: TroopCount
    hero_id: Optional[str]
    hero_name: Optional[str]
    target_x: int
    target_y: int
    start_time: datetime
    arrival_time: datetime
    return_time: Optional[datetime] = None
    resources_carried: Dict[str, int] = field(default_factory=dict)
    
    @property
    def eta_seconds(self) -> int:
        """Get ETA in seconds"""
        if self.status == MarchStatus.MARCHING:
            delta = self.arrival_time - datetime.now()
            return max(0, int(delta.total_seconds()))
        elif self.status == MarchStatus.RETURNING and self.return_time:
            delta = self.return_time - datetime.now()
            return max(0, int(delta.total_seconds()))
        return 0
    
    @property
    def eta_formatted(self) -> str:
        """Get formatted ETA"""
        seconds = self.eta_seconds
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        secs = seconds % 60
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    
    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "city": self.city_id,
            "type": self.march_type.value,
            "status": self.status.value,
            "troops": self.troops.total(),
            "hero": self.hero_name,
            "target": f"({self.target_x}, {self.target_y})",
            "eta": self.eta_formatted
        }


@dataclass
class ArmyPreset:
    """Saved army configuration preset"""
    id: str
    name: str
    troops: TroopCount
    hero_preference: Optional[str] = None
    march_type: MarchType = MarchType.ATTACK
    
    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "name": self.name,
            "troops": self.troops.to_dict(),
            "hero": self.hero_preference,
            "type": self.march_type.value
        }


class ArmyAutomation:
    """
    Automated army management for Evony.
    Handles marching, attacking, defending, and troop coordination.
    """
    
    # Glitch settings
    CATA_PER_WAVE = 33_000
    MAX_VALLEY_DISTANCE = 3
    OPTIMAL_VALLEY_DISTANCE = 1
    
    def __init__(self,
                 command_executor=None,
                 on_march_update: Optional[Callable[[March], None]] = None,
                 on_battle_result: Optional[Callable[[Dict], None]] = None):
        self.command_executor = command_executor
        self.on_march_update = on_march_update
        self.on_battle_result = on_battle_result
        
        self.active_marches: Dict[str, March] = {}
        self.march_history: List[March] = []
        self.presets: Dict[str, ArmyPreset] = {}
        
        # Wave attack settings for valley glitching
        self.wave_targets: List[Tuple[int, int]] = []
        self.wave_enabled = False
        self.wave_interval = 5  # seconds between waves
        
        # Background thread
        self._monitor_thread: Optional[threading.Thread] = None
        self._wave_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
    
    def start_monitoring(self):
        """Start march monitoring"""
        if self._monitor_thread and self._monitor_thread.is_alive():
            return
        
        self._stop_event.clear()
        self._monitor_thread = threading.Thread(
            target=self._monitor_loop,
            daemon=True
        )
        self._monitor_thread.start()
    
    def stop_monitoring(self):
        """Stop march monitoring"""
        self._stop_event.set()
        if self._monitor_thread:
            self._monitor_thread.join(timeout=5.0)
        if self._wave_thread:
            self._wave_thread.join(timeout=5.0)
    
    def _monitor_loop(self):
        """Monitor active marches"""
        while not self._stop_event.is_set():
            now = datetime.now()
            
            for march_id, march in list(self.active_marches.items()):
                if march.status == MarchStatus.MARCHING:
                    if now >= march.arrival_time:
                        march.status = MarchStatus.FIGHTING
                        if self.on_march_update:
                            self.on_march_update(march)
                
                elif march.status == MarchStatus.RETURNING:
                    if march.return_time and now >= march.return_time:
                        march.status = MarchStatus.ARRIVED
                        self._complete_march(march)
            
            self._stop_event.wait(1.0)
    
    def _complete_march(self, march: March):
        """Handle completed march"""
        if march.id in self.active_marches:
            del self.active_marches[march.id]
        self.march_history.append(march)
        
        if self.on_march_update:
            self.on_march_update(march)
    
    def create_march(self,
                     city_id: str,
                     march_type: MarchType,
                     target_x: int,
                     target_y: int,
                     troops: TroopCount,
                     hero_id: str = None,
                     hero_name: str = None) -> Optional[March]:
        """
        Create and send a new march.
        
        Args:
            city_id: Source city ID
            march_type: Type of march
            target_x: Target X coordinate
            target_y: Target Y coordinate
            troops: Troops to send
            hero_id: Hero ID to lead
            hero_name: Hero name
        
        Returns:
            March object or None if failed
        """
        march_id = f"march_{int(time.time())}_{len(self.active_marches)}"
        
        # Calculate travel time (simplified)
        distance = self._calculate_distance(0, 0, target_x, target_y)  # Assume city at 0,0
        travel_seconds = int(distance * 60)  # 1 minute per tile (simplified)
        
        now = datetime.now()
        arrival = now + timedelta(seconds=travel_seconds)
        
        march = March(
            id=march_id,
            city_id=city_id,
            march_type=march_type,
            status=MarchStatus.MARCHING,
            troops=troops,
            hero_id=hero_id,
            hero_name=hero_name,
            target_x=target_x,
            target_y=target_y,
            start_time=now,
            arrival_time=arrival
        )
        
        # Send command
        if self.command_executor:
            if march_type == MarchType.ATTACK:
                self.command_executor.attack(
                    city_id, target_x, target_y,
                    troops.to_dict(), hero_id
                )
            elif march_type == MarchType.SCOUT:
                self.command_executor.scout(city_id, target_x, target_y)
            elif march_type == MarchType.TRANSPORT:
                self.command_executor.transport(
                    city_id, f"{target_x},{target_y}",
                    march.resources_carried
                )
            else:
                self.command_executor.march(
                    city_id, target_x, target_y,
                    troops.to_dict(), hero_id
                )
        
        self.active_marches[march_id] = march
        
        if self.on_march_update:
            self.on_march_update(march)
        
        return march
    
    def recall_march(self, march_id: str) -> bool:
        """Recall an active march"""
        march = self.active_marches.get(march_id)
        if not march or march.status != MarchStatus.MARCHING:
            return False
        
        march.status = MarchStatus.RETURNING
        
        # Calculate return time
        elapsed = datetime.now() - march.start_time
        march.return_time = datetime.now() + elapsed
        
        if self.command_executor:
            self.command_executor.queue_command(
                "army.recall",
                target=march.city_id,
                parameters={"march_id": march_id},
                priority=9
            )
        
        return True
    
    def recall_all(self, city_id: str = None) -> int:
        """Recall all marches, optionally filtered by city"""
        recalled = 0
        for march_id, march in list(self.active_marches.items()):
            if city_id and march.city_id != city_id:
                continue
            if self.recall_march(march_id):
                recalled += 1
        return recalled
    
    # Preset management
    def save_preset(self, name: str, troops: TroopCount, 
                    hero: str = None, march_type: MarchType = MarchType.ATTACK) -> ArmyPreset:
        """Save an army preset"""
        preset_id = f"preset_{int(time.time())}"
        preset = ArmyPreset(
            id=preset_id,
            name=name,
            troops=troops,
            hero_preference=hero,
            march_type=march_type
        )
        self.presets[preset_id] = preset
        return preset
    
    def load_preset(self, preset_id: str) -> Optional[ArmyPreset]:
        """Load an army preset"""
        return self.presets.get(preset_id)
    
    def delete_preset(self, preset_id: str) -> bool:
        """Delete an army preset"""
        if preset_id in self.presets:
            del self.presets[preset_id]
            return True
        return False
    
    def deploy_preset(self, preset_id: str, city_id: str, 
                      target_x: int, target_y: int,
                      hero_id: str = None) -> Optional[March]:
        """Deploy army using a preset"""
        preset = self.presets.get(preset_id)
        if not preset:
            return None
        
        return self.create_march(
            city_id=city_id,
            march_type=preset.march_type,
            target_x=target_x,
            target_y=target_y,
            troops=preset.troops,
            hero_id=hero_id
        )
    
    # Valley glitching (amulet farming)
    def start_wave_attack(self, city_id: str, target_x: int, target_y: int,
                          hero_id: str = None, interval: float = 5.0):
        """
        Start automated wave attacks for valley glitching.
        Sends 33K catapults per wave as fast as possible.
        """
        self.wave_targets = [(target_x, target_y)]
        self.wave_enabled = True
        self.wave_interval = interval
        
        if self._wave_thread and self._wave_thread.is_alive():
            return
        
        self._wave_thread = threading.Thread(
            target=self._wave_attack_loop,
            args=(city_id, hero_id),
            daemon=True
        )
        self._wave_thread.start()
    
    def stop_wave_attack(self):
        """Stop automated wave attacks"""
        self.wave_enabled = False
    
    def _wave_attack_loop(self, city_id: str, hero_id: str):
        """Automated wave attack loop"""
        wave_count = 0
        
        while self.wave_enabled and not self._stop_event.is_set():
            for target_x, target_y in self.wave_targets:
                if not self.wave_enabled:
                    break
                
                # Create catapult wave
                troops = TroopCount(catapult=self.CATA_PER_WAVE)
                
                self.create_march(
                    city_id=city_id,
                    march_type=MarchType.ATTACK,
                    target_x=target_x,
                    target_y=target_y,
                    troops=troops,
                    hero_id=hero_id
                )
                
                wave_count += 1
                
                # Wait between waves
                time.sleep(self.wave_interval)
    
    # Utility methods
    def _calculate_distance(self, x1: int, y1: int, x2: int, y2: int) -> float:
        """Calculate distance between two coordinates"""
        return math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)
    
    def get_active_marches(self, city_id: str = None) -> List[March]:
        """Get active marches, optionally filtered by city"""
        marches = list(self.active_marches.values())
        if city_id:
            marches = [m for m in marches if m.city_id == city_id]
        return marches
    
    def get_march(self, march_id: str) -> Optional[March]:
        """Get march by ID"""
        return self.active_marches.get(march_id)
    
    def get_march_count(self, city_id: str = None) -> int:
        """Get count of active marches"""
        return len(self.get_active_marches(city_id))
    
    def get_statistics(self) -> Dict:
        """Get army statistics"""
        active = list(self.active_marches.values())
        
        return {
            "active_marches": len(active),
            "attacking": sum(1 for m in active if m.march_type == MarchType.ATTACK),
            "scouting": sum(1 for m in active if m.march_type == MarchType.SCOUT),
            "transporting": sum(1 for m in active if m.march_type == MarchType.TRANSPORT),
            "total_troops_deployed": sum(m.troops.total() for m in active),
            "presets_saved": len(self.presets),
            "wave_attack_active": self.wave_enabled,
            "history_count": len(self.march_history)
        }
