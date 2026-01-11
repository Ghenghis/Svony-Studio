"""
Svony Studio - Auto Build
Automated building construction and upgrade management
"""
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import threading
import time


class BuildPriority(Enum):
    """Build priority levels"""
    CRITICAL = 1
    HIGH = 2
    MEDIUM = 3
    LOW = 4


@dataclass
class BuildTask:
    """Building task"""
    id: str
    city_id: str
    building_type: str
    target_level: int
    current_level: int
    position: int
    priority: BuildPriority
    status: str = "pending"  # pending, building, completed, failed
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    estimated_time: int = 0  # seconds
    
    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "city": self.city_id,
            "building": self.building_type,
            "level": f"{self.current_level} → {self.target_level}",
            "position": self.position,
            "priority": self.priority.name,
            "status": self.status,
            "eta": self._format_eta()
        }
    
    def _format_eta(self) -> str:
        if self.status != "building" or not self.started_at:
            return "-"
        
        elapsed = (datetime.now() - self.started_at).total_seconds()
        remaining = max(0, self.estimated_time - elapsed)
        
        hours = int(remaining // 3600)
        minutes = int((remaining % 3600) // 60)
        return f"{hours:02d}:{minutes:02d}"


@dataclass
class BuildQueue:
    """City build queue"""
    city_id: str
    max_slots: int = 2
    tasks: List[BuildTask] = field(default_factory=list)
    
    @property
    def active_count(self) -> int:
        return sum(1 for t in self.tasks if t.status == "building")
    
    @property
    def has_slot(self) -> bool:
        return self.active_count < self.max_slots
    
    def to_dict(self) -> Dict:
        return {
            "city": self.city_id,
            "slots": f"{self.active_count}/{self.max_slots}",
            "pending": sum(1 for t in self.tasks if t.status == "pending"),
            "tasks": [t.to_dict() for t in self.tasks[:5]]
        }


# Building upgrade order recommendations
BUILD_ORDER = {
    "rush_th": [
        ("townHall", 2), ("barracks", 2), ("cottage", 2),
        ("townHall", 3), ("academy", 3), ("warehouse", 3),
        ("townHall", 4), ("stable", 4), ("forge", 4),
        ("townHall", 5), ("workshop", 5), ("reliefStation", 5),
    ],
    "economy": [
        ("farm", 10), ("sawmill", 10), ("quarry", 10), ("ironmine", 10),
        ("cottage", 10), ("warehouse", 10), ("marketplace", 10),
    ],
    "military": [
        ("barracks", 10), ("stable", 10), ("workshop", 10),
        ("forge", 10), ("rallySpot", 10), ("walls", 10),
    ],
    "balanced": [
        ("townHall", 5), ("barracks", 5), ("farm", 5),
        ("cottage", 5), ("academy", 5), ("warehouse", 5),
    ]
}


class AutoBuild:
    """
    Automated building construction and upgrade system.
    Manages build queues across multiple cities with priority scheduling.
    """
    
    # Base build times (seconds) per building level
    BASE_TIMES = {
        1: 30, 2: 120, 3: 300, 4: 600, 5: 1200,
        6: 2400, 7: 4800, 8: 9600, 9: 19200, 10: 38400
    }
    
    def __init__(self,
                 command_executor=None,
                 on_build_start: Optional[Callable[[BuildTask], None]] = None,
                 on_build_complete: Optional[Callable[[BuildTask], None]] = None):
        self.command_executor = command_executor
        self.on_build_start = on_build_start
        self.on_build_complete = on_build_complete
        
        self.queues: Dict[str, BuildQueue] = {}
        self.completed_tasks: List[BuildTask] = []
        
        # Settings
        self.enabled = False
        self.construction_bonus = 0  # % reduction from research
        self.hero_politics = 0  # Politics stat
        self.vip_bonus = 0  # VIP bonus %
        
        # Thread
        self._build_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._task_counter = 0
    
    def start(self):
        """Start auto build manager"""
        if self._build_thread and self._build_thread.is_alive():
            return
        
        self.enabled = True
        self._stop_event.clear()
        
        self._build_thread = threading.Thread(
            target=self._build_loop,
            daemon=True
        )
        self._build_thread.start()
    
    def stop(self):
        """Stop auto build manager"""
        self.enabled = False
        self._stop_event.set()
        
        if self._build_thread:
            self._build_thread.join(timeout=5.0)
    
    def _build_loop(self):
        """Main build loop"""
        while not self._stop_event.is_set():
            for city_id, queue in self.queues.items():
                if self._stop_event.is_set():
                    break
                
                # Check completed builds
                self._check_completions(queue)
                
                # Start new builds if slots available
                if queue.has_slot:
                    self._start_next_build(queue)
            
            # Wait before next check
            self._stop_event.wait(5.0)
    
    def _check_completions(self, queue: BuildQueue):
        """Check for completed builds"""
        now = datetime.now()
        
        for task in queue.tasks:
            if task.status != "building":
                continue
            
            if task.started_at:
                elapsed = (now - task.started_at).total_seconds()
                if elapsed >= task.estimated_time:
                    task.status = "completed"
                    task.completed_at = now
                    task.current_level = task.target_level
                    
                    self.completed_tasks.append(task)
                    
                    if self.on_build_complete:
                        self.on_build_complete(task)
        
        # Remove completed from queue
        queue.tasks = [t for t in queue.tasks if t.status != "completed"]
    
    def _start_next_build(self, queue: BuildQueue):
        """Start next pending build"""
        # Sort by priority
        pending = [t for t in queue.tasks if t.status == "pending"]
        if not pending:
            return
        
        pending.sort(key=lambda t: t.priority.value)
        task = pending[0]
        
        # Calculate build time
        task.estimated_time = self._calculate_build_time(task.target_level)
        task.status = "building"
        task.started_at = datetime.now()
        
        # Send build command
        if self.command_executor:
            self.command_executor.queue_command(
                "city.upgrade" if task.current_level > 0 else "city.build",
                target=task.city_id,
                parameters={
                    "building_type": task.building_type,
                    "position": task.position
                },
                priority=10 - task.priority.value
            )
        
        if self.on_build_start:
            self.on_build_start(task)
    
    def _calculate_build_time(self, level: int) -> int:
        """Calculate build time with bonuses"""
        base_time = self.BASE_TIMES.get(level, 60)
        
        # Apply bonuses
        reduction = (self.construction_bonus + self.vip_bonus) / 100
        if self.hero_politics > 0:
            reduction += self.hero_politics / 1000
        
        return int(base_time * (1 - min(0.9, reduction)))
    
    # Public API
    def add_task(self, city_id: str, building_type: str, target_level: int,
                 current_level: int = 0, position: int = 0,
                 priority: BuildPriority = BuildPriority.MEDIUM) -> BuildTask:
        """Add a build task"""
        # Ensure queue exists
        if city_id not in self.queues:
            self.queues[city_id] = BuildQueue(city_id=city_id)
        
        self._task_counter += 1
        task_id = f"build_{int(time.time())}_{self._task_counter}"
        
        task = BuildTask(
            id=task_id,
            city_id=city_id,
            building_type=building_type,
            target_level=target_level,
            current_level=current_level,
            position=position,
            priority=priority
        )
        
        self.queues[city_id].tasks.append(task)
        return task
    
    def add_build_order(self, city_id: str, order_name: str,
                        priority: BuildPriority = BuildPriority.MEDIUM) -> List[BuildTask]:
        """Add a predefined build order"""
        order = BUILD_ORDER.get(order_name, [])
        tasks = []
        
        for building, level in order:
            task = self.add_task(
                city_id=city_id,
                building_type=building,
                target_level=level,
                priority=priority
            )
            tasks.append(task)
        
        return tasks
    
    def cancel_task(self, task_id: str) -> bool:
        """Cancel a pending task"""
        for queue in self.queues.values():
            for task in queue.tasks:
                if task.id == task_id and task.status == "pending":
                    queue.tasks.remove(task)
                    return True
        return False
    
    def clear_queue(self, city_id: str):
        """Clear all pending tasks for a city"""
        if city_id in self.queues:
            self.queues[city_id].tasks = [
                t for t in self.queues[city_id].tasks 
                if t.status == "building"
            ]
    
    def get_queue(self, city_id: str) -> Optional[BuildQueue]:
        """Get build queue for a city"""
        return self.queues.get(city_id)
    
    def get_all_queues(self) -> Dict[str, Dict]:
        """Get all build queues"""
        return {city: q.to_dict() for city, q in self.queues.items()}
    
    def get_active_builds(self) -> List[BuildTask]:
        """Get all active builds across cities"""
        active = []
        for queue in self.queues.values():
            active.extend(t for t in queue.tasks if t.status == "building")
        return active
    
    def get_pending_count(self) -> int:
        """Get total pending tasks"""
        return sum(
            sum(1 for t in q.tasks if t.status == "pending")
            for q in self.queues.values()
        )
    
    def set_construction_bonus(self, level: int):
        """Set construction research level (5% per level)"""
        self.construction_bonus = level * 5
    
    def set_hero_politics(self, politics: int):
        """Set hero politics stat"""
        self.hero_politics = politics
    
    def set_vip_bonus(self, bonus: int):
        """Set VIP construction bonus"""
        self.vip_bonus = bonus
    
    def get_stats(self) -> Dict:
        """Get build statistics"""
        return {
            "enabled": self.enabled,
            "total_queues": len(self.queues),
            "active_builds": len(self.get_active_builds()),
            "pending_tasks": self.get_pending_count(),
            "completed_total": len(self.completed_tasks),
            "bonuses": {
                "construction": f"{self.construction_bonus}%",
                "hero_politics": self.hero_politics,
                "vip": f"{self.vip_bonus}%"
            }
        }
