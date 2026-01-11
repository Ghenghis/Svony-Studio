"""
Svony Studio - Resource Manager
Automated resource management, balancing, and safety monitoring
"""
from typing import Dict, List, Optional, Callable, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import threading
import time


class ResourceType(Enum):
    """Resource types"""
    FOOD = "food"
    LUMBER = "lumber"
    STONE = "stone"
    IRON = "iron"
    GOLD = "gold"


class AlertLevel(Enum):
    """Resource alert levels"""
    NORMAL = "normal"
    WARNING = "warning"
    CRITICAL = "critical"
    DANGER = "danger"


@dataclass
class ResourceState:
    """Current resource state for a city"""
    city_id: str
    food: int = 0
    lumber: int = 0
    stone: int = 0
    iron: int = 0
    gold: int = 0
    food_production: int = 0
    lumber_production: int = 0
    stone_production: int = 0
    iron_production: int = 0
    food_consumption: int = 0
    warehouse_capacity: int = 0
    last_updated: datetime = field(default_factory=datetime.now)
    
    def get(self, resource: ResourceType) -> int:
        return getattr(self, resource.value, 0)
    
    def set(self, resource: ResourceType, value: int):
        setattr(self, resource.value, value)
    
    @property
    def total_resources(self) -> int:
        return self.food + self.lumber + self.stone + self.iron
    
    @property
    def food_net(self) -> int:
        return self.food_production - self.food_consumption
    
    def to_dict(self) -> Dict:
        return {
            "city": self.city_id,
            "resources": {
                "food": f"{self.food:,}",
                "lumber": f"{self.lumber:,}",
                "stone": f"{self.stone:,}",
                "iron": f"{self.iron:,}",
                "gold": f"{self.gold:,}"
            },
            "production": {
                "food": f"{self.food_production:,}/hr",
                "lumber": f"{self.lumber_production:,}/hr",
                "stone": f"{self.stone_production:,}/hr",
                "iron": f"{self.iron_production:,}/hr"
            },
            "food_net": f"{self.food_net:+,}/hr",
            "warehouse": f"{self.warehouse_capacity:,}"
        }


@dataclass
class TransportTask:
    """Resource transport task"""
    id: str
    from_city: str
    to_city: str
    resources: Dict[str, int]
    status: str = "pending"
    created_at: datetime = field(default_factory=datetime.now)
    eta: Optional[datetime] = None


class ResourceManager:
    """
    Automated resource management system.
    Monitors resources, prevents dangerous thresholds, and balances between cities.
    
    CRITICAL: Food flips to 0 at 999,000,000 - NEVER exceed 485,000,000!
    """
    
    # CRITICAL THRESHOLDS
    FOOD_FLIP_THRESHOLD = 999_000_000  # Game bugs at this level
    FOOD_SAFE_MAX = 485_000_000        # Safe maximum
    FOOD_WARNING = 400_000_000         # Start warning
    FOOD_CRITICAL = 450_000_000        # Critical warning
    FOOD_DANGER = 480_000_000          # Immediate action needed
    
    TROOP_SAFE_MAX = 700_000_000       # Max troops of any type
    
    def __init__(self,
                 command_executor=None,
                 on_alert: Optional[Callable[[str, AlertLevel, str], None]] = None,
                 on_auto_transport: Optional[Callable[[TransportTask], None]] = None):
        self.command_executor = command_executor
        self.on_alert = on_alert
        self.on_auto_transport = on_auto_transport
        
        self.cities: Dict[str, ResourceState] = {}
        self.transport_tasks: List[TransportTask] = []
        
        # Settings
        self.enabled = False
        self.auto_balance = False
        self.food_safety_enabled = True
        self.balance_threshold = 0.3  # Balance if diff > 30%
        
        # Destinations for emergency food transport
        self.food_dump_cities: List[str] = []
        self.food_dump_valley: Optional[Tuple[int, int]] = None
        
        # Thread
        self._monitor_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._task_counter = 0
    
    def start(self):
        """Start resource monitor"""
        if self._monitor_thread and self._monitor_thread.is_alive():
            return
        
        self.enabled = True
        self._stop_event.clear()
        
        self._monitor_thread = threading.Thread(
            target=self._monitor_loop,
            daemon=True
        )
        self._monitor_thread.start()
    
    def stop(self):
        """Stop resource monitor"""
        self.enabled = False
        self._stop_event.set()
        
        if self._monitor_thread:
            self._monitor_thread.join(timeout=5.0)
    
    def _monitor_loop(self):
        """Main monitoring loop"""
        while not self._stop_event.is_set():
            for city_id, state in self.cities.items():
                if self._stop_event.is_set():
                    break
                
                # Check food safety
                if self.food_safety_enabled:
                    self._check_food_safety(state)
                
                # Auto balance
                if self.auto_balance:
                    self._check_balance(state)
            
            # Process transport tasks
            self._process_transports()
            
            # Wait before next check
            self._stop_event.wait(10.0)
    
    def _check_food_safety(self, state: ResourceState):
        """Check food level and take action if needed"""
        food = state.food
        
        # DANGER - Immediate action required
        if food >= self.FOOD_DANGER:
            self._trigger_alert(state.city_id, AlertLevel.DANGER,
                              f"FOOD DANGER: {food:,} - MUST REDUCE IMMEDIATELY!")
            self._emergency_food_dump(state)
        
        # CRITICAL - Need to reduce soon
        elif food >= self.FOOD_CRITICAL:
            self._trigger_alert(state.city_id, AlertLevel.CRITICAL,
                              f"Food critical: {food:,} - reduce below {self.FOOD_SAFE_MAX:,}")
        
        # WARNING - Getting high
        elif food >= self.FOOD_WARNING:
            self._trigger_alert(state.city_id, AlertLevel.WARNING,
                              f"Food warning: {food:,} - monitor closely")
    
    def _emergency_food_dump(self, state: ResourceState):
        """Emergency food reduction"""
        excess = state.food - self.FOOD_SAFE_MAX
        
        if excess <= 0:
            return
        
        # Option 1: Transport to valley (for glitching)
        if self.food_dump_valley:
            max_transport = min(excess, 495_000_000)  # Max valley transport
            self._create_transport(
                state.city_id,
                f"valley_{self.food_dump_valley[0]}_{self.food_dump_valley[1]}",
                {"food": max_transport},
                is_emergency=True
            )
            return
        
        # Option 2: Transport to other cities
        if self.food_dump_cities:
            per_city = excess // len(self.food_dump_cities)
            for dest_city in self.food_dump_cities:
                if dest_city != state.city_id:
                    self._create_transport(
                        state.city_id, dest_city,
                        {"food": per_city},
                        is_emergency=True
                    )
            return
        
        # Option 3: Alert - manual intervention needed
        self._trigger_alert(state.city_id, AlertLevel.DANGER,
                          f"CANNOT AUTO-DUMP FOOD! Configure dump destinations!")
    
    def _check_balance(self, state: ResourceState):
        """Check if resources need balancing"""
        if len(self.cities) < 2:
            return
        
        # Calculate average resources
        avg = {
            "food": sum(c.food for c in self.cities.values()) // len(self.cities),
            "lumber": sum(c.lumber for c in self.cities.values()) // len(self.cities),
            "stone": sum(c.stone for c in self.cities.values()) // len(self.cities),
            "iron": sum(c.iron for c in self.cities.values()) // len(self.cities),
        }
        
        # Check each resource
        for resource in ["lumber", "stone", "iron"]:  # Not food - handled separately
            current = getattr(state, resource)
            if avg[resource] == 0:
                continue
            
            diff_ratio = abs(current - avg[resource]) / avg[resource]
            
            if diff_ratio > self.balance_threshold:
                if current > avg[resource]:
                    # This city has excess - find city that needs it
                    for dest_id, dest_state in self.cities.items():
                        if dest_id != state.city_id:
                            dest_current = getattr(dest_state, resource)
                            if dest_current < avg[resource]:
                                amount = min(
                                    current - avg[resource],
                                    avg[resource] - dest_current
                                )
                                self._create_transport(
                                    state.city_id, dest_id,
                                    {resource: amount}
                                )
                                break
    
    def _create_transport(self, from_city: str, to_city: str,
                          resources: Dict[str, int], is_emergency: bool = False):
        """Create transport task"""
        self._task_counter += 1
        task_id = f"transport_{int(time.time())}_{self._task_counter}"
        
        task = TransportTask(
            id=task_id,
            from_city=from_city,
            to_city=to_city,
            resources=resources,
            status="emergency" if is_emergency else "pending"
        )
        
        self.transport_tasks.append(task)
        
        if self.on_auto_transport:
            self.on_auto_transport(task)
        
        # Execute transport
        if self.command_executor:
            self.command_executor.transport(
                from_city, to_city, resources,
                priority=10 if is_emergency else 5
            )
    
    def _process_transports(self):
        """Process and clean up transport tasks"""
        # Remove old completed tasks
        cutoff = datetime.now() - timedelta(hours=1)
        self.transport_tasks = [
            t for t in self.transport_tasks
            if t.status != "completed" or t.created_at > cutoff
        ]
    
    def _trigger_alert(self, city_id: str, level: AlertLevel, message: str):
        """Trigger resource alert"""
        if self.on_alert:
            self.on_alert(city_id, level, message)
    
    # Public API
    def update_city(self, city_id: str, **resources):
        """Update city resource state"""
        if city_id not in self.cities:
            self.cities[city_id] = ResourceState(city_id=city_id)
        
        state = self.cities[city_id]
        for key, value in resources.items():
            if hasattr(state, key):
                setattr(state, key, value)
        state.last_updated = datetime.now()
        
        return state
    
    def get_city(self, city_id: str) -> Optional[ResourceState]:
        """Get city resource state"""
        return self.cities.get(city_id)
    
    def get_all_cities(self) -> Dict[str, Dict]:
        """Get all city states"""
        return {city: state.to_dict() for city, state in self.cities.items()}
    
    def get_total_resources(self) -> Dict[str, int]:
        """Get total resources across all cities"""
        return {
            "food": sum(c.food for c in self.cities.values()),
            "lumber": sum(c.lumber for c in self.cities.values()),
            "stone": sum(c.stone for c in self.cities.values()),
            "iron": sum(c.iron for c in self.cities.values()),
            "gold": sum(c.gold for c in self.cities.values()),
        }
    
    def get_alerts(self) -> List[Dict]:
        """Get current resource alerts"""
        alerts = []
        
        for city_id, state in self.cities.items():
            if state.food >= self.FOOD_DANGER:
                alerts.append({
                    "city": city_id,
                    "level": "DANGER",
                    "message": f"Food at {state.food:,} - FLIP IMMINENT!"
                })
            elif state.food >= self.FOOD_CRITICAL:
                alerts.append({
                    "city": city_id,
                    "level": "CRITICAL",
                    "message": f"Food at {state.food:,}"
                })
            elif state.food >= self.FOOD_WARNING:
                alerts.append({
                    "city": city_id,
                    "level": "WARNING",
                    "message": f"Food at {state.food:,}"
                })
            
            if state.food_net < 0:
                hours_until_zero = state.food / abs(state.food_net)
                if hours_until_zero < 24:
                    alerts.append({
                        "city": city_id,
                        "level": "WARNING",
                        "message": f"Food will run out in {hours_until_zero:.1f} hours"
                    })
        
        return alerts
    
    def set_food_dump_valley(self, x: int, y: int):
        """Set valley for emergency food dumps"""
        self.food_dump_valley = (x, y)
    
    def set_food_dump_cities(self, cities: List[str]):
        """Set cities for emergency food distribution"""
        self.food_dump_cities = cities
    
    def get_stats(self) -> Dict:
        """Get resource manager statistics"""
        total = self.get_total_resources()
        
        return {
            "enabled": self.enabled,
            "cities_monitored": len(self.cities),
            "auto_balance": self.auto_balance,
            "food_safety": self.food_safety_enabled,
            "total_resources": total,
            "active_alerts": len(self.get_alerts()),
            "pending_transports": sum(1 for t in self.transport_tasks if t.status == "pending"),
            "thresholds": {
                "food_safe_max": f"{self.FOOD_SAFE_MAX:,}",
                "food_warning": f"{self.FOOD_WARNING:,}",
                "food_critical": f"{self.FOOD_CRITICAL:,}",
                "food_danger": f"{self.FOOD_DANGER:,}"
            }
        }
