"""
Borg Task Manager

Manages task distribution and execution across the swarm.
"""

import logging
import threading
import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Optional, Set, Callable, Any
from queue import PriorityQueue
from collections import defaultdict

logger = logging.getLogger(__name__)


class TaskPriority(Enum):
    """Priority levels for tasks"""
    CRITICAL = 1
    HIGH = 3
    NORMAL = 5
    LOW = 7
    BACKGROUND = 9


class TaskStatus(Enum):
    """Status of a task"""
    PENDING = "pending"
    QUEUED = "queued"
    ASSIGNED = "assigned"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    TIMEOUT = "timeout"


class TaskType(Enum):
    """Types of swarm tasks"""
    COLLECT = "collect"
    BUILD = "build"
    UPGRADE = "upgrade"
    RESEARCH = "research"
    TRAIN = "train"
    SCOUT = "scout"
    ATTACK = "attack"
    DEFEND = "defend"
    REINFORCE = "reinforce"
    TRADE = "trade"
    CHAT = "chat"
    COORDINATE = "coordinate"
    CUSTOM = "custom"


@dataclass
class SwarmTask:
    """A task to be executed by the swarm"""
    task_id: str
    task_type: str
    target: str
    parameters: Dict[str, Any] = field(default_factory=dict)
    priority: TaskPriority = TaskPriority.NORMAL
    status: TaskStatus = TaskStatus.PENDING
    assigned_agent: str = ""
    created_at: float = 0.0
    started_at: float = 0.0
    completed_at: float = 0.0
    timeout_ms: int = 60000
    retry_count: int = 0
    max_retries: int = 3
    depends_on: List[str] = field(default_factory=list)
    result: Dict[str, Any] = field(default_factory=dict)
    error_message: str = ""
    
    def __post_init__(self):
        if not self.task_id:
            self.task_id = str(uuid.uuid4())[:8]
        if self.created_at == 0.0:
            self.created_at = time.time()
            
    def __lt__(self, other: "SwarmTask") -> bool:
        # For priority queue ordering
        return self.priority.value < other.priority.value
        
    def to_dict(self) -> Dict:
        return {
            "task_id": self.task_id,
            "task_type": self.task_type,
            "target": self.target,
            "parameters": self.parameters,
            "priority": self.priority.value,
            "status": self.status.value,
            "assigned_agent": self.assigned_agent,
        }


@dataclass
class TaskGroup:
    """Group of related tasks"""
    group_id: str
    name: str
    tasks: List[SwarmTask] = field(default_factory=list)
    execution_mode: str = "parallel"  # "parallel", "sequential", "conditional"
    created_at: float = 0.0
    
    def __post_init__(self):
        if not self.group_id:
            self.group_id = str(uuid.uuid4())[:8]
        if self.created_at == 0.0:
            self.created_at = time.time()


class TaskManager:
    """
    Manages task distribution across the swarm.
    
    Responsibilities:
    - Task queue management
    - Agent assignment
    - Dependency resolution
    - Load balancing
    - Failure handling
    """
    
    def __init__(self, swarm_core: Optional[Any] = None):
        self.swarm_core = swarm_core
        
        # Task storage
        self._task_queue: PriorityQueue = PriorityQueue()
        self._tasks: Dict[str, SwarmTask] = {}
        self._task_groups: Dict[str, TaskGroup] = {}
        
        # Agent tracking
        self._agent_tasks: Dict[str, Set[str]] = defaultdict(set)
        self._agent_load: Dict[str, int] = defaultdict(int)
        
        # Statistics
        self._completed_count = 0
        self._failed_count = 0
        self._total_duration_ms = 0
        
        # Thread management
        self._lock = threading.RLock()
        self._scheduler_thread: Optional[threading.Thread] = None
        self._running = False
        
        # Callbacks
        self._on_task_assigned: List[Callable] = []
        self._on_task_completed: List[Callable] = []
        self._on_task_failed: List[Callable] = []
        
    def start(self) -> None:
        """Start the task manager"""
        self._running = True
        self._scheduler_thread = threading.Thread(
            target=self._scheduler_loop,
            daemon=True,
            name="TaskScheduler"
        )
        self._scheduler_thread.start()
        logger.info("Task manager started")
        
    def stop(self) -> None:
        """Stop the task manager"""
        self._running = False
        if self._scheduler_thread and self._scheduler_thread.is_alive():
            self._scheduler_thread.join(timeout=2.0)
        logger.info("Task manager stopped")
        
    def submit_task(self, task: SwarmTask) -> str:
        """Submit a task to the queue"""
        with self._lock:
            self._tasks[task.task_id] = task
            task.status = TaskStatus.QUEUED
            self._task_queue.put((task.priority.value, time.time(), task))
            
        logger.debug(f"Task {task.task_id} submitted")
        return task.task_id
        
    def submit_tasks(self, tasks: List[SwarmTask]) -> List[str]:
        """Submit multiple tasks"""
        return [self.submit_task(t) for t in tasks]
        
    def create_task(self, task_type: str, target: str,
                    priority: TaskPriority = TaskPriority.NORMAL,
                    **kwargs) -> SwarmTask:
        """Create and submit a new task"""
        task = SwarmTask(
            task_id="",
            task_type=task_type,
            target=target,
            priority=priority,
            parameters=kwargs,
        )
        self.submit_task(task)
        return task
        
    def create_task_group(self, name: str, tasks: List[SwarmTask],
                          execution_mode: str = "parallel") -> TaskGroup:
        """Create a group of related tasks"""
        group = TaskGroup(
            group_id="",
            name=name,
            tasks=tasks,
            execution_mode=execution_mode,
        )
        
        with self._lock:
            self._task_groups[group.group_id] = group
            
        # Set up dependencies for sequential execution
        if execution_mode == "sequential" and len(tasks) > 1:
            for i in range(1, len(tasks)):
                tasks[i].depends_on.append(tasks[i-1].task_id)
                
        # Submit all tasks
        for task in tasks:
            self.submit_task(task)
            
        return group
        
    def cancel_task(self, task_id: str) -> bool:
        """Cancel a task"""
        with self._lock:
            if task_id not in self._tasks:
                return False
                
            task = self._tasks[task_id]
            if task.status in (TaskStatus.COMPLETED, TaskStatus.CANCELLED):
                return False
                
            task.status = TaskStatus.CANCELLED
            
            # Remove from agent's task list
            if task.assigned_agent:
                self._agent_tasks[task.assigned_agent].discard(task_id)
                self._agent_load[task.assigned_agent] -= 1
                
        return True
        
    def cancel_group(self, group_id: str) -> bool:
        """Cancel all tasks in a group"""
        with self._lock:
            if group_id not in self._task_groups:
                return False
                
            group = self._task_groups[group_id]
            for task in group.tasks:
                self.cancel_task(task.task_id)
                
        return True
        
    def get_task(self, task_id: str) -> Optional[SwarmTask]:
        """Get a task by ID"""
        return self._tasks.get(task_id)
        
    def get_task_status(self, task_id: str) -> Optional[TaskStatus]:
        """Get task status"""
        task = self._tasks.get(task_id)
        return task.status if task else None
        
    def get_pending_tasks(self) -> List[SwarmTask]:
        """Get all pending/queued tasks"""
        with self._lock:
            return [t for t in self._tasks.values() 
                   if t.status in (TaskStatus.PENDING, TaskStatus.QUEUED)]
                   
    def get_running_tasks(self) -> List[SwarmTask]:
        """Get all running tasks"""
        with self._lock:
            return [t for t in self._tasks.values()
                   if t.status == TaskStatus.RUNNING]
                   
    def get_agent_tasks(self, agent_id: str) -> List[SwarmTask]:
        """Get tasks assigned to an agent"""
        with self._lock:
            task_ids = self._agent_tasks.get(agent_id, set())
            return [self._tasks[tid] for tid in task_ids if tid in self._tasks]
            
    def report_task_complete(self, task_id: str, result: Dict[str, Any]) -> None:
        """Report task completion"""
        with self._lock:
            if task_id not in self._tasks:
                return
                
            task = self._tasks[task_id]
            task.status = TaskStatus.COMPLETED
            task.completed_at = time.time()
            task.result = result
            
            duration = int((task.completed_at - task.started_at) * 1000)
            self._completed_count += 1
            self._total_duration_ms += duration
            
            # Update agent load
            if task.assigned_agent:
                self._agent_tasks[task.assigned_agent].discard(task_id)
                self._agent_load[task.assigned_agent] -= 1
                
        # Notify callbacks
        for callback in self._on_task_completed:
            try:
                callback(task_id, result)
            except Exception as e:
                logger.error(f"Task completed callback error: {e}")
                
        logger.debug(f"Task {task_id} completed in {duration}ms")
        
    def report_task_failed(self, task_id: str, error: str) -> None:
        """Report task failure"""
        with self._lock:
            if task_id not in self._tasks:
                return
                
            task = self._tasks[task_id]
            task.retry_count += 1
            
            if task.retry_count < task.max_retries:
                # Retry the task
                task.status = TaskStatus.QUEUED
                task.assigned_agent = ""
                self._task_queue.put((task.priority.value, time.time(), task))
                logger.info(f"Task {task_id} retry {task.retry_count}/{task.max_retries}")
            else:
                # Mark as failed
                task.status = TaskStatus.FAILED
                task.error_message = error
                self._failed_count += 1
                
                # Notify callbacks
                for callback in self._on_task_failed:
                    try:
                        callback(task_id, error)
                    except Exception as e:
                        logger.error(f"Task failed callback error: {e}")
                        
            # Update agent load
            if task.assigned_agent:
                self._agent_tasks[task.assigned_agent].discard(task_id)
                self._agent_load[task.assigned_agent] -= 1
                task.assigned_agent = ""
                
    def on_task_assigned(self, callback: Callable[[str, str], None]) -> None:
        """Register callback for task assignment"""
        self._on_task_assigned.append(callback)
        
    def on_task_completed(self, callback: Callable[[str, Dict], None]) -> None:
        """Register callback for task completion"""
        self._on_task_completed.append(callback)
        
    def on_task_failed(self, callback: Callable[[str, str], None]) -> None:
        """Register callback for task failure"""
        self._on_task_failed.append(callback)
        
    def get_statistics(self) -> Dict[str, Any]:
        """Get task manager statistics"""
        with self._lock:
            pending = len([t for t in self._tasks.values() 
                          if t.status in (TaskStatus.PENDING, TaskStatus.QUEUED)])
            running = len([t for t in self._tasks.values()
                          if t.status == TaskStatus.RUNNING])
            avg_duration = (self._total_duration_ms / self._completed_count 
                          if self._completed_count > 0 else 0)
                          
        return {
            "total_tasks": len(self._tasks),
            "pending_tasks": pending,
            "running_tasks": running,
            "completed_tasks": self._completed_count,
            "failed_tasks": self._failed_count,
            "avg_duration_ms": avg_duration,
            "task_groups": len(self._task_groups),
        }
        
    def _scheduler_loop(self) -> None:
        """Main scheduler loop"""
        while self._running:
            try:
                self._process_queue()
                self._check_timeouts()
                time.sleep(0.1)
            except Exception as e:
                logger.error(f"Scheduler error: {e}")
                
    def _process_queue(self) -> None:
        """Process tasks from the queue"""
        while not self._task_queue.empty():
            try:
                _, _, task = self._task_queue.get_nowait()
            except:
                break
                
            if task.status == TaskStatus.CANCELLED:
                continue
                
            # Check dependencies
            if not self._dependencies_met(task):
                # Re-queue for later
                self._task_queue.put((task.priority.value + 1, time.time(), task))
                continue
                
            # Find available agent
            agent_id = self._select_agent(task)
            
            if agent_id:
                self._assign_task(task, agent_id)
            else:
                # Re-queue for later
                self._task_queue.put((task.priority.value, time.time(), task))
                break  # No available agents
                
    def _dependencies_met(self, task: SwarmTask) -> bool:
        """Check if task dependencies are met"""
        for dep_id in task.depends_on:
            dep_task = self._tasks.get(dep_id)
            if not dep_task or dep_task.status != TaskStatus.COMPLETED:
                return False
        return True
        
    def _select_agent(self, task: SwarmTask) -> Optional[str]:
        """Select best agent for a task"""
        if not self.swarm_core:
            return None
            
        available_agents = self.swarm_core.get_active_agents()
        
        if not available_agents:
            return None
            
        # Simple load balancing - select agent with lowest load
        min_load = float('inf')
        selected = None
        
        for agent_id in available_agents:
            load = self._agent_load.get(agent_id, 0)
            if load < min_load:
                min_load = load
                selected = agent_id
                
        return selected
        
    def _assign_task(self, task: SwarmTask, agent_id: str) -> None:
        """Assign task to an agent"""
        with self._lock:
            task.assigned_agent = agent_id
            task.status = TaskStatus.ASSIGNED
            task.started_at = time.time()
            self._agent_tasks[agent_id].add(task.task_id)
            self._agent_load[agent_id] += 1
            
        # Notify callbacks
        for callback in self._on_task_assigned:
            try:
                callback(task.task_id, agent_id)
            except Exception as e:
                logger.error(f"Task assigned callback error: {e}")
                
        # Send task to agent via swarm core
        if self.swarm_core:
            from .swarm_core import SwarmMessage
            message = SwarmMessage(
                message_id=str(uuid.uuid4())[:8],
                sender_id="task_manager",
                recipient_id=agent_id,
                message_type="task_assignment",
                payload=task.to_dict(),
                timestamp=time.time(),
            )
            self.swarm_core.send_message(message)
            
        task.status = TaskStatus.RUNNING
        logger.debug(f"Task {task.task_id} assigned to {agent_id}")
        
    def _check_timeouts(self) -> None:
        """Check for timed out tasks"""
        now = time.time()
        
        with self._lock:
            for task in self._tasks.values():
                if task.status == TaskStatus.RUNNING:
                    elapsed = (now - task.started_at) * 1000
                    if elapsed > task.timeout_ms:
                        task.status = TaskStatus.TIMEOUT
                        self.report_task_failed(task.task_id, "Task timeout")


# Singleton
_task_manager: Optional[TaskManager] = None

def get_task_manager() -> TaskManager:
    """Get singleton task manager instance"""
    global _task_manager
    if _task_manager is None:
        _task_manager = TaskManager()
    return _task_manager
