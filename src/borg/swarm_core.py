"""
Borg Swarm Core

Central coordination hub for the swarm network.
Manages agent registration, heartbeats, and global state.
"""

import logging
import threading
import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Optional, Set, Callable, Any
from collections import defaultdict
import json

logger = logging.getLogger(__name__)


class SwarmState(Enum):
    """State of the swarm"""
    OFFLINE = "offline"
    INITIALIZING = "initializing"
    ONLINE = "online"
    COORDINATING = "coordinating"
    EXECUTING = "executing"
    PAUSED = "paused"
    ERROR = "error"


@dataclass
class SwarmConfig:
    """Configuration for the swarm"""
    swarm_id: str = ""
    name: str = "Borg Collective"
    max_agents: int = 100
    heartbeat_interval_ms: int = 5000
    task_timeout_ms: int = 60000
    coordination_mode: str = "distributed"  # "distributed", "centralized", "hybrid"
    auto_recovery: bool = True
    encryption_enabled: bool = True
    learning_enabled: bool = True
    
    def __post_init__(self):
        if not self.swarm_id:
            self.swarm_id = str(uuid.uuid4())[:8]


@dataclass
class SwarmMetrics:
    """Metrics for the swarm"""
    total_agents: int = 0
    active_agents: int = 0
    tasks_completed: int = 0
    tasks_failed: int = 0
    tasks_pending: int = 0
    avg_task_duration_ms: float = 0.0
    total_resources_collected: Dict[str, int] = field(default_factory=dict)
    uptime_seconds: float = 0.0
    messages_sent: int = 0
    messages_received: int = 0


@dataclass
class SwarmMessage:
    """Message in the swarm network"""
    message_id: str
    sender_id: str
    recipient_id: str  # "*" for broadcast
    message_type: str
    payload: Dict[str, Any]
    timestamp: float
    priority: int = 5
    ttl: int = 60  # Time to live in seconds
    
    def to_dict(self) -> Dict:
        return {
            "message_id": self.message_id,
            "sender_id": self.sender_id,
            "recipient_id": self.recipient_id,
            "message_type": self.message_type,
            "payload": self.payload,
            "timestamp": self.timestamp,
            "priority": self.priority,
            "ttl": self.ttl,
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> "SwarmMessage":
        return cls(**data)


class SwarmCore:
    """
    Central hub for the Borg swarm network.
    
    Responsibilities:
    - Agent registration and lifecycle management
    - Message routing between agents
    - Global state coordination
    - Health monitoring and recovery
    """
    
    def __init__(self, config: Optional[SwarmConfig] = None):
        self.config = config or SwarmConfig()
        self.state = SwarmState.OFFLINE
        self.start_time: float = 0.0
        
        # Agent registry
        self._agents: Dict[str, Dict[str, Any]] = {}
        self._agent_heartbeats: Dict[str, float] = {}
        
        # Message queue
        self._message_queue: List[SwarmMessage] = []
        self._message_handlers: Dict[str, List[Callable]] = defaultdict(list)
        
        # Metrics
        self.metrics = SwarmMetrics()
        
        # Thread management
        self._lock = threading.RLock()
        self._heartbeat_thread: Optional[threading.Thread] = None
        self._running = False
        
        # Event callbacks
        self._on_agent_join: List[Callable] = []
        self._on_agent_leave: List[Callable] = []
        self._on_state_change: List[Callable] = []
        
    def start(self) -> bool:
        """Start the swarm core"""
        if self.state != SwarmState.OFFLINE:
            logger.warning("Swarm already running")
            return False
            
        self._set_state(SwarmState.INITIALIZING)
        self.start_time = time.time()
        self._running = True
        
        # Start heartbeat monitor
        self._heartbeat_thread = threading.Thread(
            target=self._heartbeat_loop,
            daemon=True,
            name="SwarmHeartbeat"
        )
        self._heartbeat_thread.start()
        
        self._set_state(SwarmState.ONLINE)
        logger.info(f"Swarm '{self.config.name}' started (ID: {self.config.swarm_id})")
        return True
        
    def stop(self) -> None:
        """Stop the swarm core"""
        self._running = False
        self._set_state(SwarmState.OFFLINE)
        
        # Notify all agents
        self.broadcast("swarm_shutdown", {})
        
        # Wait for heartbeat thread
        if self._heartbeat_thread and self._heartbeat_thread.is_alive():
            self._heartbeat_thread.join(timeout=2.0)
            
        logger.info("Swarm stopped")
        
    def register_agent(self, agent_id: str, agent_info: Dict[str, Any]) -> bool:
        """Register an agent with the swarm"""
        with self._lock:
            if len(self._agents) >= self.config.max_agents:
                logger.warning(f"Max agents ({self.config.max_agents}) reached")
                return False
                
            if agent_id in self._agents:
                logger.warning(f"Agent {agent_id} already registered")
                return False
                
            self._agents[agent_id] = {
                "info": agent_info,
                "registered_at": time.time(),
                "status": "active",
            }
            self._agent_heartbeats[agent_id] = time.time()
            self.metrics.total_agents += 1
            self.metrics.active_agents += 1
            
        # Notify listeners
        for callback in self._on_agent_join:
            try:
                callback(agent_id, agent_info)
            except Exception as e:
                logger.error(f"Agent join callback error: {e}")
                
        logger.info(f"Agent {agent_id} registered")
        return True
        
    def unregister_agent(self, agent_id: str, reason: str = "normal") -> bool:
        """Unregister an agent from the swarm"""
        with self._lock:
            if agent_id not in self._agents:
                return False
                
            agent_info = self._agents.pop(agent_id)
            self._agent_heartbeats.pop(agent_id, None)
            self.metrics.active_agents -= 1
            
        # Notify listeners
        for callback in self._on_agent_leave:
            try:
                callback(agent_id, reason)
            except Exception as e:
                logger.error(f"Agent leave callback error: {e}")
                
        logger.info(f"Agent {agent_id} unregistered: {reason}")
        return True
        
    def heartbeat(self, agent_id: str) -> bool:
        """Receive heartbeat from agent"""
        with self._lock:
            if agent_id not in self._agents:
                return False
            self._agent_heartbeats[agent_id] = time.time()
            return True
            
    def send_message(self, message: SwarmMessage) -> bool:
        """Send a message to the swarm"""
        with self._lock:
            self._message_queue.append(message)
            self.metrics.messages_sent += 1
            
        # Route message
        self._route_message(message)
        return True
        
    def broadcast(self, message_type: str, payload: Dict[str, Any],
                  priority: int = 5) -> None:
        """Broadcast message to all agents"""
        message = SwarmMessage(
            message_id=str(uuid.uuid4())[:8],
            sender_id=self.config.swarm_id,
            recipient_id="*",
            message_type=message_type,
            payload=payload,
            timestamp=time.time(),
            priority=priority,
        )
        self.send_message(message)
        
    def register_handler(self, message_type: str, 
                         handler: Callable[[SwarmMessage], None]) -> None:
        """Register a message handler"""
        self._message_handlers[message_type].append(handler)
        
    def get_agents(self) -> List[str]:
        """Get list of registered agent IDs"""
        with self._lock:
            return list(self._agents.keys())
            
    def get_agent_info(self, agent_id: str) -> Optional[Dict[str, Any]]:
        """Get information about an agent"""
        with self._lock:
            if agent_id in self._agents:
                return self._agents[agent_id].copy()
            return None
            
    def get_active_agents(self) -> List[str]:
        """Get list of active (responding) agent IDs"""
        with self._lock:
            now = time.time()
            timeout = self.config.heartbeat_interval_ms * 3 / 1000
            return [
                aid for aid, last_hb in self._agent_heartbeats.items()
                if now - last_hb < timeout
            ]
            
    def get_metrics(self) -> SwarmMetrics:
        """Get current metrics"""
        self.metrics.uptime_seconds = time.time() - self.start_time if self.start_time else 0
        return self.metrics
        
    def on_agent_join(self, callback: Callable[[str, Dict], None]) -> None:
        """Register callback for agent join events"""
        self._on_agent_join.append(callback)
        
    def on_agent_leave(self, callback: Callable[[str, str], None]) -> None:
        """Register callback for agent leave events"""
        self._on_agent_leave.append(callback)
        
    def on_state_change(self, callback: Callable[[SwarmState, SwarmState], None]) -> None:
        """Register callback for state change events"""
        self._on_state_change.append(callback)
        
    def _set_state(self, new_state: SwarmState) -> None:
        """Change swarm state and notify listeners"""
        old_state = self.state
        self.state = new_state
        
        for callback in self._on_state_change:
            try:
                callback(old_state, new_state)
            except Exception as e:
                logger.error(f"State change callback error: {e}")
                
    def _route_message(self, message: SwarmMessage) -> None:
        """Route message to appropriate handlers"""
        handlers = self._message_handlers.get(message.message_type, [])
        
        for handler in handlers:
            try:
                handler(message)
            except Exception as e:
                logger.error(f"Message handler error: {e}")
                
        self.metrics.messages_received += 1
        
    def _heartbeat_loop(self) -> None:
        """Monitor agent heartbeats"""
        while self._running:
            try:
                self._check_heartbeats()
                time.sleep(self.config.heartbeat_interval_ms / 1000)
            except Exception as e:
                logger.error(f"Heartbeat loop error: {e}")
                
    def _check_heartbeats(self) -> None:
        """Check for dead agents"""
        now = time.time()
        timeout = self.config.heartbeat_interval_ms * 3 / 1000
        
        dead_agents = []
        with self._lock:
            for agent_id, last_hb in self._agent_heartbeats.items():
                if now - last_hb > timeout:
                    dead_agents.append(agent_id)
                    
        # Handle dead agents
        for agent_id in dead_agents:
            logger.warning(f"Agent {agent_id} heartbeat timeout")
            if self.config.auto_recovery:
                self.unregister_agent(agent_id, "heartbeat_timeout")
                
    def export_state(self) -> Dict[str, Any]:
        """Export swarm state for persistence"""
        return {
            "config": {
                "swarm_id": self.config.swarm_id,
                "name": self.config.name,
                "max_agents": self.config.max_agents,
            },
            "state": self.state.value,
            "agents": list(self._agents.keys()),
            "metrics": {
                "total_agents": self.metrics.total_agents,
                "active_agents": self.metrics.active_agents,
                "tasks_completed": self.metrics.tasks_completed,
                "uptime_seconds": self.metrics.uptime_seconds,
            },
        }


# Singleton
_swarm_core: Optional[SwarmCore] = None

def get_swarm_core() -> SwarmCore:
    """Get singleton swarm core instance"""
    global _swarm_core
    if _swarm_core is None:
        _swarm_core = SwarmCore()
    return _swarm_core
