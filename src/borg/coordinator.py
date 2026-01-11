"""
Borg Swarm Coordinator

High-level coordination strategies for swarm operations.
"""

import logging
import threading
import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Optional, Set, Callable, Any, Tuple
from collections import defaultdict

logger = logging.getLogger(__name__)


class CoordinationStrategy(Enum):
    """Strategies for coordinating swarm activities"""
    INDEPENDENT = "independent"      # Agents work independently
    ROUND_ROBIN = "round_robin"      # Tasks distributed evenly
    LOAD_BALANCED = "load_balanced"  # Based on agent capacity
    PRIORITY_BASED = "priority_based"  # High-priority agents first
    GEOGRAPHIC = "geographic"        # Based on in-game location
    SPECIALIZED = "specialized"      # Based on agent capabilities
    SWARM_ATTACK = "swarm_attack"    # Coordinated multi-agent attack
    WAVE_DEFENSE = "wave_defense"    # Coordinated defense waves


class OperationType(Enum):
    """Types of coordinated operations"""
    FARMING = "farming"
    RESOURCE_RAID = "resource_raid"
    COORDINATED_ATTACK = "coordinated_attack"
    ALLIANCE_DEFENSE = "alliance_defense"
    MASS_BUILD = "mass_build"
    RESEARCH_SYNC = "research_sync"
    TROOP_MASSING = "troop_massing"
    TRADE_NETWORK = "trade_network"


@dataclass
class CoordinatedOperation:
    """A coordinated multi-agent operation"""
    operation_id: str
    operation_type: OperationType
    name: str
    strategy: CoordinationStrategy
    participating_agents: List[str] = field(default_factory=list)
    target: Dict[str, Any] = field(default_factory=dict)
    phases: List[Dict[str, Any]] = field(default_factory=list)
    current_phase: int = 0
    status: str = "pending"  # pending, active, completed, failed, cancelled
    start_time: float = 0.0
    end_time: float = 0.0
    results: Dict[str, Any] = field(default_factory=dict)
    
    def __post_init__(self):
        if not self.operation_id:
            self.operation_id = str(uuid.uuid4())[:8]


@dataclass
class AgentAssignment:
    """Assignment of an agent to an operation"""
    agent_id: str
    operation_id: str
    role: str  # "leader", "support", "scout", "attacker", etc.
    tasks: List[str] = field(default_factory=list)
    status: str = "assigned"


class SwarmCoordinator:
    """
    Coordinates complex multi-agent operations.
    
    Responsibilities:
    - Operation planning and execution
    - Agent role assignment
    - Phase synchronization
    - Real-time coordination adjustments
    """
    
    def __init__(self, swarm_core: Optional[Any] = None,
                 task_manager: Optional[Any] = None,
                 collective: Optional[Any] = None):
        self.swarm_core = swarm_core
        self.task_manager = task_manager
        self.collective = collective
        
        # Operations
        self._operations: Dict[str, CoordinatedOperation] = {}
        self._agent_assignments: Dict[str, List[AgentAssignment]] = defaultdict(list)
        
        # Strategy handlers
        self._strategy_handlers: Dict[CoordinationStrategy, Callable] = {
            CoordinationStrategy.INDEPENDENT: self._strategy_independent,
            CoordinationStrategy.ROUND_ROBIN: self._strategy_round_robin,
            CoordinationStrategy.LOAD_BALANCED: self._strategy_load_balanced,
            CoordinationStrategy.SPECIALIZED: self._strategy_specialized,
            CoordinationStrategy.SWARM_ATTACK: self._strategy_swarm_attack,
        }
        
        # Thread management
        self._lock = threading.RLock()
        self._coordinator_thread: Optional[threading.Thread] = None
        self._running = False
        
        # Callbacks
        self._on_operation_complete: List[Callable] = []
        self._on_phase_change: List[Callable] = []
        
    def start(self) -> None:
        """Start the coordinator"""
        self._running = True
        self._coordinator_thread = threading.Thread(
            target=self._coordination_loop,
            daemon=True,
            name="SwarmCoordinator"
        )
        self._coordinator_thread.start()
        logger.info("Swarm coordinator started")
        
    def stop(self) -> None:
        """Stop the coordinator"""
        self._running = False
        if self._coordinator_thread and self._coordinator_thread.is_alive():
            self._coordinator_thread.join(timeout=2.0)
        logger.info("Swarm coordinator stopped")
        
    def create_operation(self, operation_type: OperationType,
                         name: str,
                         strategy: CoordinationStrategy,
                         target: Dict[str, Any],
                         agent_ids: Optional[List[str]] = None) -> CoordinatedOperation:
        """Create a new coordinated operation"""
        operation = CoordinatedOperation(
            operation_id="",
            operation_type=operation_type,
            name=name,
            strategy=strategy,
            target=target,
        )
        
        # Select agents if not specified
        if agent_ids:
            operation.participating_agents = agent_ids
        else:
            operation.participating_agents = self._select_agents_for_operation(
                operation_type, strategy
            )
            
        # Generate phases
        operation.phases = self._generate_phases(operation)
        
        with self._lock:
            self._operations[operation.operation_id] = operation
            
        logger.info(f"Created operation {operation.operation_id}: {name}")
        return operation
        
    def start_operation(self, operation_id: str) -> bool:
        """Start executing an operation"""
        with self._lock:
            operation = self._operations.get(operation_id)
            if not operation or operation.status != "pending":
                return False
                
            operation.status = "active"
            operation.start_time = time.time()
            
        # Assign agents to roles
        self._assign_agent_roles(operation)
        
        # Execute first phase
        self._execute_phase(operation, 0)
        
        logger.info(f"Started operation {operation_id}")
        return True
        
    def cancel_operation(self, operation_id: str) -> bool:
        """Cancel an operation"""
        with self._lock:
            operation = self._operations.get(operation_id)
            if not operation:
                return False
                
            operation.status = "cancelled"
            
            # Cancel all agent tasks
            for agent_id in operation.participating_agents:
                assignments = self._agent_assignments.get(agent_id, [])
                for assignment in assignments:
                    if assignment.operation_id == operation_id:
                        for task_id in assignment.tasks:
                            if self.task_manager:
                                self.task_manager.cancel_task(task_id)
                                
        logger.info(f"Cancelled operation {operation_id}")
        return True
        
    def get_operation(self, operation_id: str) -> Optional[CoordinatedOperation]:
        """Get operation by ID"""
        return self._operations.get(operation_id)
        
    def get_active_operations(self) -> List[CoordinatedOperation]:
        """Get all active operations"""
        with self._lock:
            return [op for op in self._operations.values() 
                   if op.status == "active"]
                   
    def get_agent_operations(self, agent_id: str) -> List[CoordinatedOperation]:
        """Get operations an agent is participating in"""
        with self._lock:
            return [op for op in self._operations.values()
                   if agent_id in op.participating_agents and op.status == "active"]
                   
    def report_task_complete(self, operation_id: str, task_id: str,
                             agent_id: str, result: Dict[str, Any]) -> None:
        """Report completion of a task in an operation"""
        with self._lock:
            operation = self._operations.get(operation_id)
            if not operation:
                return
                
            # Update results
            if "task_results" not in operation.results:
                operation.results["task_results"] = []
            operation.results["task_results"].append({
                "task_id": task_id,
                "agent_id": agent_id,
                "result": result,
            })
            
            # Check phase completion
            self._check_phase_completion(operation)
            
    def on_operation_complete(self, 
                              callback: Callable[[str, Dict], None]) -> None:
        """Register callback for operation completion"""
        self._on_operation_complete.append(callback)
        
    def on_phase_change(self,
                        callback: Callable[[str, int, int], None]) -> None:
        """Register callback for phase changes"""
        self._on_phase_change.append(callback)
        
    def get_statistics(self) -> Dict[str, Any]:
        """Get coordinator statistics"""
        with self._lock:
            active = len([op for op in self._operations.values() 
                         if op.status == "active"])
            completed = len([op for op in self._operations.values()
                            if op.status == "completed"])
            failed = len([op for op in self._operations.values()
                         if op.status == "failed"])
                         
        return {
            "total_operations": len(self._operations),
            "active_operations": active,
            "completed_operations": completed,
            "failed_operations": failed,
        }
        
    def _select_agents_for_operation(self, operation_type: OperationType,
                                      strategy: CoordinationStrategy) -> List[str]:
        """Select appropriate agents for an operation"""
        if not self.swarm_core:
            return []
            
        available = self.swarm_core.get_active_agents()
        
        if not available:
            return []
            
        # Select based on operation type
        if operation_type == OperationType.COORDINATED_ATTACK:
            # Select agents with attack capability
            return available[:10]  # Max 10 for attacks
        elif operation_type == OperationType.FARMING:
            return available  # All agents can farm
        elif operation_type == OperationType.ALLIANCE_DEFENSE:
            return available[:20]  # Max 20 for defense
        else:
            return available[:5]  # Default to 5 agents
            
    def _generate_phases(self, operation: CoordinatedOperation) -> List[Dict]:
        """Generate execution phases for an operation"""
        op_type = operation.operation_type
        
        if op_type == OperationType.COORDINATED_ATTACK:
            return [
                {"name": "scout", "duration": 30, "tasks": ["scout_target"]},
                {"name": "position", "duration": 60, "tasks": ["move_troops"]},
                {"name": "attack", "duration": 120, "tasks": ["execute_attack"]},
                {"name": "cleanup", "duration": 30, "tasks": ["collect_spoils"]},
            ]
        elif op_type == OperationType.FARMING:
            return [
                {"name": "collect", "duration": 300, "tasks": ["collect_resources"]},
            ]
        elif op_type == OperationType.ALLIANCE_DEFENSE:
            return [
                {"name": "alert", "duration": 10, "tasks": ["notify_alliance"]},
                {"name": "reinforce", "duration": 120, "tasks": ["send_reinforcements"]},
                {"name": "defend", "duration": 600, "tasks": ["active_defense"]},
            ]
        else:
            return [{"name": "execute", "duration": 300, "tasks": ["generic_task"]}]
            
    def _assign_agent_roles(self, operation: CoordinatedOperation) -> None:
        """Assign roles to agents in an operation"""
        agents = operation.participating_agents
        
        if not agents:
            return
            
        # First agent is leader
        leader_assignment = AgentAssignment(
            agent_id=agents[0],
            operation_id=operation.operation_id,
            role="leader",
        )
        
        with self._lock:
            self._agent_assignments[agents[0]].append(leader_assignment)
            
        # Rest are support
        for agent_id in agents[1:]:
            assignment = AgentAssignment(
                agent_id=agent_id,
                operation_id=operation.operation_id,
                role="support",
            )
            self._agent_assignments[agent_id].append(assignment)
            
    def _execute_phase(self, operation: CoordinatedOperation, 
                       phase_index: int) -> None:
        """Execute a phase of an operation"""
        if phase_index >= len(operation.phases):
            self._complete_operation(operation)
            return
            
        phase = operation.phases[phase_index]
        operation.current_phase = phase_index
        
        # Notify phase change
        for callback in self._on_phase_change:
            try:
                callback(operation.operation_id, phase_index, len(operation.phases))
            except Exception as e:
                logger.error(f"Phase change callback error: {e}")
                
        # Get strategy handler
        handler = self._strategy_handlers.get(
            operation.strategy, 
            self._strategy_independent
        )
        
        # Distribute tasks
        handler(operation, phase)
        
        logger.debug(f"Executing phase {phase_index}: {phase['name']}")
        
    def _check_phase_completion(self, operation: CoordinatedOperation) -> None:
        """Check if current phase is complete"""
        phase = operation.phases[operation.current_phase]
        
        # Check if all tasks are complete
        task_results = operation.results.get("task_results", [])
        phase_tasks = phase.get("tasks", [])
        
        # Simple check - move to next phase after some results
        agents_reported = len(set(r["agent_id"] for r in task_results))
        
        if agents_reported >= len(operation.participating_agents) * 0.8:
            # 80% of agents have reported - move to next phase
            next_phase = operation.current_phase + 1
            self._execute_phase(operation, next_phase)
            
    def _complete_operation(self, operation: CoordinatedOperation) -> None:
        """Mark operation as complete"""
        operation.status = "completed"
        operation.end_time = time.time()
        
        # Notify callbacks
        for callback in self._on_operation_complete:
            try:
                callback(operation.operation_id, operation.results)
            except Exception as e:
                logger.error(f"Operation complete callback error: {e}")
                
        logger.info(f"Operation {operation.operation_id} completed")
        
    def _strategy_independent(self, operation: CoordinatedOperation,
                              phase: Dict) -> None:
        """Independent strategy - each agent works alone"""
        for agent_id in operation.participating_agents:
            self._create_agent_tasks(operation, agent_id, phase)
            
    def _strategy_round_robin(self, operation: CoordinatedOperation,
                              phase: Dict) -> None:
        """Round-robin strategy - distribute tasks evenly"""
        tasks = phase.get("tasks", [])
        agents = operation.participating_agents
        
        for i, task_type in enumerate(tasks):
            agent_id = agents[i % len(agents)]
            self._create_agent_tasks(operation, agent_id, phase, [task_type])
            
    def _strategy_load_balanced(self, operation: CoordinatedOperation,
                                phase: Dict) -> None:
        """Load-balanced strategy - based on agent capacity"""
        # For now, same as independent
        self._strategy_independent(operation, phase)
        
    def _strategy_specialized(self, operation: CoordinatedOperation,
                              phase: Dict) -> None:
        """Specialized strategy - based on agent capabilities"""
        # For now, same as independent
        self._strategy_independent(operation, phase)
        
    def _strategy_swarm_attack(self, operation: CoordinatedOperation,
                               phase: Dict) -> None:
        """Coordinated swarm attack strategy"""
        agents = operation.participating_agents
        
        if phase["name"] == "scout":
            # Only first agent scouts
            if agents:
                self._create_agent_tasks(operation, agents[0], phase)
        elif phase["name"] == "attack":
            # All agents attack simultaneously
            for agent_id in agents:
                self._create_agent_tasks(operation, agent_id, phase)
        else:
            self._strategy_independent(operation, phase)
            
    def _create_agent_tasks(self, operation: CoordinatedOperation,
                            agent_id: str, phase: Dict,
                            task_types: Optional[List[str]] = None) -> None:
        """Create tasks for an agent in a phase"""
        if not self.task_manager:
            return
            
        task_types = task_types or phase.get("tasks", [])
        
        from .task_manager import SwarmTask, TaskPriority
        
        for task_type in task_types:
            task = SwarmTask(
                task_id="",
                task_type=task_type,
                target=str(operation.target),
                parameters={
                    "operation_id": operation.operation_id,
                    "phase": phase["name"],
                },
                priority=TaskPriority.HIGH,
            )
            
            task_id = self.task_manager.submit_task(task)
            
            # Track task assignment
            with self._lock:
                for assignment in self._agent_assignments.get(agent_id, []):
                    if assignment.operation_id == operation.operation_id:
                        assignment.tasks.append(task_id)
                        break
                        
    def _coordination_loop(self) -> None:
        """Main coordination loop"""
        while self._running:
            try:
                self._check_operations()
                time.sleep(1.0)
            except Exception as e:
                logger.error(f"Coordination loop error: {e}")
                
    def _check_operations(self) -> None:
        """Check and update active operations"""
        with self._lock:
            for operation in self._operations.values():
                if operation.status == "active":
                    # Check for timeouts
                    if operation.current_phase < len(operation.phases):
                        phase = operation.phases[operation.current_phase]
                        elapsed = time.time() - operation.start_time
                        
                        # Auto-advance if phase duration exceeded
                        phase_start = sum(
                            p.get("duration", 0) 
                            for p in operation.phases[:operation.current_phase]
                        )
                        phase_elapsed = elapsed - phase_start
                        
                        if phase_elapsed > phase.get("duration", 300):
                            self._execute_phase(
                                operation, 
                                operation.current_phase + 1
                            )


# Singleton
_coordinator: Optional[SwarmCoordinator] = None

def get_swarm_coordinator() -> SwarmCoordinator:
    """Get singleton swarm coordinator instance"""
    global _coordinator
    if _coordinator is None:
        _coordinator = SwarmCoordinator()
    return _coordinator
