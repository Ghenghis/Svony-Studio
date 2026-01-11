"""
Borg Agent

Individual agent in the swarm network.
Represents a single bot instance that can execute tasks.
"""

import logging
import threading
import time
import uuid
from dataclasses import dataclass, field
from enum import Enum, Flag, auto
from typing import List, Dict, Optional, Set, Callable, Any
from queue import Queue, Empty

logger = logging.getLogger(__name__)


class AgentState(Enum):
    """State of an agent"""
    OFFLINE = "offline"
    CONNECTING = "connecting"
    IDLE = "idle"
    BUSY = "busy"
    PAUSED = "paused"
    ERROR = "error"
    DISCONNECTING = "disconnecting"


class AgentCapability(Flag):
    """Capabilities an agent can have"""
    NONE = 0
    ATTACK = auto()
    DEFEND = auto()
    SCOUT = auto()
    FARM = auto()
    BUILD = auto()
    RESEARCH = auto()
    TRAIN = auto()
    TRADE = auto()
    CHAT = auto()
    ALLIANCE = auto()
    COORDINATE = auto()  # Can coordinate other agents
    LEARN = auto()  # Can participate in collective learning
    
    @classmethod
    def all_capabilities(cls) -> "AgentCapability":
        result = cls.NONE
        for cap in cls:
            if cap != cls.NONE:
                result |= cap
        return result
    
    @classmethod
    def basic_capabilities(cls) -> "AgentCapability":
        return cls.FARM | cls.BUILD | cls.RESEARCH | cls.TRAIN


@dataclass
class AgentConfig:
    """Configuration for an agent"""
    agent_id: str = ""
    name: str = ""
    account_id: str = ""
    server_id: str = ""
    capabilities: AgentCapability = AgentCapability.NONE
    priority: int = 5  # 1-10
    max_concurrent_tasks: int = 3
    heartbeat_interval_ms: int = 5000
    auto_reconnect: bool = True
    stealth_mode: bool = False
    
    def __post_init__(self):
        if not self.agent_id:
            self.agent_id = str(uuid.uuid4())[:8]
        if not self.name:
            self.name = f"Agent-{self.agent_id}"
        if self.capabilities == AgentCapability.NONE:
            self.capabilities = AgentCapability.basic_capabilities()


@dataclass
class AgentStatus:
    """Current status of an agent"""
    state: AgentState
    current_tasks: int
    completed_tasks: int
    failed_tasks: int
    last_heartbeat: float
    connected_since: float
    resources: Dict[str, int] = field(default_factory=dict)
    position: Optional[Dict[str, Any]] = None  # City/map position
    error_message: str = ""


@dataclass
class TaskResult:
    """Result of a task execution"""
    task_id: str
    success: bool
    result_data: Dict[str, Any] = field(default_factory=dict)
    error_message: str = ""
    duration_ms: int = 0
    resources_gained: Dict[str, int] = field(default_factory=dict)


class BorgAgent:
    """
    Individual agent in the Borg swarm.
    
    Responsibilities:
    - Connect to swarm core
    - Execute assigned tasks
    - Report status and results
    - Participate in collective learning
    """
    
    def __init__(self, config: Optional[AgentConfig] = None,
                 swarm_core: Optional[Any] = None):
        self.config = config or AgentConfig()
        self.swarm_core = swarm_core
        self.state = AgentState.OFFLINE
        
        # Task management
        self._task_queue: Queue = Queue()
        self._current_tasks: Dict[str, Dict] = {}
        self._completed_count = 0
        self._failed_count = 0
        
        # Statistics
        self._connected_since: float = 0.0
        self._last_heartbeat: float = 0.0
        self._resources: Dict[str, int] = {
            "gold": 0, "food": 0, "wood": 0, "stone": 0, "iron": 0
        }
        
        # Thread management
        self._lock = threading.RLock()
        self._worker_thread: Optional[threading.Thread] = None
        self._heartbeat_thread: Optional[threading.Thread] = None
        self._running = False
        
        # Event callbacks
        self._on_task_complete: List[Callable] = []
        self._on_state_change: List[Callable] = []
        self._on_message: List[Callable] = []
        
        # Task handlers
        self._task_handlers: Dict[str, Callable] = {}
        self._register_default_handlers()
        
    def connect(self) -> bool:
        """Connect to the swarm"""
        if self.state != AgentState.OFFLINE:
            logger.warning(f"Agent {self.config.agent_id} already connected")
            return False
            
        self._set_state(AgentState.CONNECTING)
        
        # Register with swarm core
        if self.swarm_core:
            success = self.swarm_core.register_agent(
                self.config.agent_id,
                self._get_agent_info()
            )
            if not success:
                self._set_state(AgentState.ERROR)
                return False
                
        self._connected_since = time.time()
        self._running = True
        
        # Start worker thread
        self._worker_thread = threading.Thread(
            target=self._worker_loop,
            daemon=True,
            name=f"Agent-{self.config.agent_id}-Worker"
        )
        self._worker_thread.start()
        
        # Start heartbeat thread
        self._heartbeat_thread = threading.Thread(
            target=self._heartbeat_loop,
            daemon=True,
            name=f"Agent-{self.config.agent_id}-Heartbeat"
        )
        self._heartbeat_thread.start()
        
        self._set_state(AgentState.IDLE)
        logger.info(f"Agent {self.config.agent_id} connected")
        return True
        
    def disconnect(self) -> None:
        """Disconnect from the swarm"""
        self._set_state(AgentState.DISCONNECTING)
        self._running = False
        
        # Unregister from swarm
        if self.swarm_core:
            self.swarm_core.unregister_agent(self.config.agent_id, "normal")
            
        # Wait for threads
        if self._worker_thread and self._worker_thread.is_alive():
            self._worker_thread.join(timeout=2.0)
        if self._heartbeat_thread and self._heartbeat_thread.is_alive():
            self._heartbeat_thread.join(timeout=2.0)
            
        self._set_state(AgentState.OFFLINE)
        logger.info(f"Agent {self.config.agent_id} disconnected")
        
    def assign_task(self, task: Dict[str, Any]) -> bool:
        """Assign a task to this agent"""
        with self._lock:
            if len(self._current_tasks) >= self.config.max_concurrent_tasks:
                logger.warning(f"Agent {self.config.agent_id} at task capacity")
                return False
                
            if self.state not in (AgentState.IDLE, AgentState.BUSY):
                return False
                
        self._task_queue.put(task)
        return True
        
    def cancel_task(self, task_id: str) -> bool:
        """Cancel a task"""
        with self._lock:
            if task_id in self._current_tasks:
                self._current_tasks[task_id]["cancelled"] = True
                return True
        return False
        
    def pause(self) -> None:
        """Pause the agent"""
        self._set_state(AgentState.PAUSED)
        
    def resume(self) -> None:
        """Resume the agent"""
        if self.state == AgentState.PAUSED:
            self._set_state(AgentState.IDLE if not self._current_tasks else AgentState.BUSY)
            
    def get_status(self) -> AgentStatus:
        """Get current agent status"""
        with self._lock:
            return AgentStatus(
                state=self.state,
                current_tasks=len(self._current_tasks),
                completed_tasks=self._completed_count,
                failed_tasks=self._failed_count,
                last_heartbeat=self._last_heartbeat,
                connected_since=self._connected_since,
                resources=self._resources.copy(),
            )
            
    def has_capability(self, capability: AgentCapability) -> bool:
        """Check if agent has a capability"""
        return bool(self.config.capabilities & capability)
        
    def register_task_handler(self, task_type: str, 
                               handler: Callable[[Dict], TaskResult]) -> None:
        """Register a handler for a task type"""
        self._task_handlers[task_type] = handler
        
    def on_task_complete(self, callback: Callable[[str, TaskResult], None]) -> None:
        """Register callback for task completion"""
        self._on_task_complete.append(callback)
        
    def on_state_change(self, callback: Callable[[AgentState, AgentState], None]) -> None:
        """Register callback for state changes"""
        self._on_state_change.append(callback)
        
    def on_message(self, callback: Callable[[Dict], None]) -> None:
        """Register callback for messages"""
        self._on_message.append(callback)
        
    def receive_message(self, message: Dict[str, Any]) -> None:
        """Receive a message from the swarm"""
        for callback in self._on_message:
            try:
                callback(message)
            except Exception as e:
                logger.error(f"Message callback error: {e}")
                
    def update_resources(self, resources: Dict[str, int]) -> None:
        """Update resource counts"""
        with self._lock:
            self._resources.update(resources)
            
    def _set_state(self, new_state: AgentState) -> None:
        """Change agent state"""
        old_state = self.state
        self.state = new_state
        
        for callback in self._on_state_change:
            try:
                callback(old_state, new_state)
            except Exception as e:
                logger.error(f"State change callback error: {e}")
                
    def _get_agent_info(self) -> Dict[str, Any]:
        """Get agent info for registration"""
        return {
            "agent_id": self.config.agent_id,
            "name": self.config.name,
            "account_id": self.config.account_id,
            "server_id": self.config.server_id,
            "capabilities": self.config.capabilities.value,
            "priority": self.config.priority,
        }
        
    def _worker_loop(self) -> None:
        """Main worker loop"""
        while self._running:
            if self.state == AgentState.PAUSED:
                time.sleep(0.1)
                continue
                
            try:
                task = self._task_queue.get(timeout=0.5)
                self._execute_task(task)
            except Empty:
                continue
            except Exception as e:
                logger.error(f"Worker loop error: {e}")
                
    def _execute_task(self, task: Dict[str, Any]) -> None:
        """Execute a task"""
        task_id = task.get("task_id", str(uuid.uuid4())[:8])
        task_type = task.get("task_type", "unknown")
        
        with self._lock:
            self._current_tasks[task_id] = task
            if self.state == AgentState.IDLE:
                self._set_state(AgentState.BUSY)
                
        start_time = time.time()
        
        try:
            # Get handler for task type
            handler = self._task_handlers.get(task_type)
            
            if handler:
                result = handler(task)
            else:
                result = TaskResult(
                    task_id=task_id,
                    success=False,
                    error_message=f"No handler for task type: {task_type}"
                )
                
            result.duration_ms = int((time.time() - start_time) * 1000)
            
            # Update statistics
            with self._lock:
                if result.success:
                    self._completed_count += 1
                    # Update resources
                    for res, amount in result.resources_gained.items():
                        self._resources[res] = self._resources.get(res, 0) + amount
                else:
                    self._failed_count += 1
                    
                self._current_tasks.pop(task_id, None)
                
                if not self._current_tasks:
                    self._set_state(AgentState.IDLE)
                    
            # Notify callbacks
            for callback in self._on_task_complete:
                try:
                    callback(task_id, result)
                except Exception as e:
                    logger.error(f"Task complete callback error: {e}")
                    
        except Exception as e:
            logger.error(f"Task execution error: {e}")
            with self._lock:
                self._failed_count += 1
                self._current_tasks.pop(task_id, None)
                if not self._current_tasks:
                    self._set_state(AgentState.IDLE)
                    
    def _heartbeat_loop(self) -> None:
        """Send heartbeats to swarm"""
        while self._running:
            try:
                if self.swarm_core:
                    self.swarm_core.heartbeat(self.config.agent_id)
                self._last_heartbeat = time.time()
                time.sleep(self.config.heartbeat_interval_ms / 1000)
            except Exception as e:
                logger.error(f"Heartbeat error: {e}")
                
    def _register_default_handlers(self) -> None:
        """Register default task handlers"""
        self._task_handlers["collect"] = self._handle_collect
        self._task_handlers["build"] = self._handle_build
        self._task_handlers["train"] = self._handle_train
        self._task_handlers["scout"] = self._handle_scout
        self._task_handlers["attack"] = self._handle_attack
        self._task_handlers["noop"] = self._handle_noop
        
    def _handle_collect(self, task: Dict) -> TaskResult:
        """Handle collect task"""
        time.sleep(0.1)  # Simulate work
        return TaskResult(
            task_id=task.get("task_id", ""),
            success=True,
            resources_gained={"gold": 100, "food": 50},
        )
        
    def _handle_build(self, task: Dict) -> TaskResult:
        """Handle build task"""
        time.sleep(0.1)
        return TaskResult(
            task_id=task.get("task_id", ""),
            success=True,
            result_data={"building": task.get("target", "unknown")},
        )
        
    def _handle_train(self, task: Dict) -> TaskResult:
        """Handle train task"""
        time.sleep(0.1)
        return TaskResult(
            task_id=task.get("task_id", ""),
            success=True,
            result_data={"troops_trained": task.get("count", 10)},
        )
        
    def _handle_scout(self, task: Dict) -> TaskResult:
        """Handle scout task"""
        time.sleep(0.1)
        return TaskResult(
            task_id=task.get("task_id", ""),
            success=True,
            result_data={"intel": "target_info"},
        )
        
    def _handle_attack(self, task: Dict) -> TaskResult:
        """Handle attack task"""
        time.sleep(0.1)
        return TaskResult(
            task_id=task.get("task_id", ""),
            success=True,
            resources_gained={"gold": 500},
        )
        
    def _handle_noop(self, task: Dict) -> TaskResult:
        """Handle no-op task (for testing)"""
        return TaskResult(
            task_id=task.get("task_id", ""),
            success=True,
        )


def create_agent(name: str = "", capabilities: AgentCapability = None,
                 swarm_core: Any = None) -> BorgAgent:
    """Factory function to create an agent"""
    config = AgentConfig(
        name=name,
        capabilities=capabilities or AgentCapability.basic_capabilities()
    )
    return BorgAgent(config, swarm_core)
