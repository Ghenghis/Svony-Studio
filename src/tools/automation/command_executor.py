"""
Svony Studio - Command Executor
Execute game commands via AMF protocol
"""
import threading
import queue
import time
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class CommandStatus(Enum):
    """Command execution status"""
    PENDING = "pending"
    EXECUTING = "executing"
    SUCCESS = "success"
    FAILED = "failed"
    TIMEOUT = "timeout"
    CANCELLED = "cancelled"


@dataclass
class GameCommand:
    """Represents a game command to execute"""
    id: str
    command_type: str
    target: str
    parameters: Dict[str, Any]
    status: CommandStatus = CommandStatus.PENDING
    created_at: datetime = field(default_factory=datetime.now)
    executed_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    result: Any = None
    error: Optional[str] = None
    retries: int = 0
    max_retries: int = 3
    priority: int = 5  # 1-10, higher = more urgent
    
    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "type": self.command_type,
            "target": self.target,
            "parameters": self.parameters,
            "status": self.status.value,
            "created": self.created_at.isoformat(),
            "executed": self.executed_at.isoformat() if self.executed_at else None,
            "result": str(self.result)[:100] if self.result else None,
            "error": self.error
        }


class CommandType:
    """Known Evony command types"""
    # City commands
    BUILD = "city.build"
    UPGRADE = "city.upgrade"
    DEMOLISH = "city.demolish"
    COLLECT = "city.collect"
    
    # Army commands
    TRAIN = "army.train"
    CANCEL_TRAIN = "army.cancelTrain"
    MARCH = "army.march"
    RECALL = "army.recall"
    REINFORCE = "army.reinforce"
    
    # Hero commands
    HIRE_HERO = "hero.hire"
    FIRE_HERO = "hero.fire"
    ASSIGN_HERO = "hero.assign"
    HEAL_HERO = "hero.heal"
    
    # Resource commands
    TRANSPORT = "resource.transport"
    USE_ITEM = "resource.useItem"
    
    # Map commands
    SCOUT = "map.scout"
    ATTACK = "map.attack"
    OCCUPY = "map.occupy"
    ABANDON = "map.abandon"
    
    # Research commands
    RESEARCH = "tech.research"
    CANCEL_RESEARCH = "tech.cancel"
    
    # Alliance commands
    ALLIANCE_JOIN = "alliance.join"
    ALLIANCE_LEAVE = "alliance.leave"
    ALLIANCE_DONATE = "alliance.donate"


class CommandExecutor:
    """
    Execute game commands through the AMF protocol.
    Manages command queuing, execution, and response handling.
    """
    
    def __init__(self, 
                 connection=None,
                 on_command_complete: Optional[Callable[[GameCommand], None]] = None,
                 on_error: Optional[Callable[[GameCommand, str], None]] = None):
        self.connection = connection
        self.on_command_complete = on_command_complete
        self.on_error = on_error
        
        self.command_queue: queue.PriorityQueue = queue.PriorityQueue()
        self.pending_commands: Dict[str, GameCommand] = {}
        self.completed_commands: List[GameCommand] = []
        self.command_history: List[GameCommand] = []
        
        self._executor_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._paused = False
        self._command_counter = 0
        
        # Rate limiting
        self.min_delay_ms = 500  # Minimum delay between commands
        self.last_command_time = 0
        
        # Command handlers
        self._handlers: Dict[str, Callable] = {}
        self._register_default_handlers()
    
    def _register_default_handlers(self):
        """Register default command handlers"""
        self._handlers[CommandType.BUILD] = self._handle_build
        self._handlers[CommandType.UPGRADE] = self._handle_upgrade
        self._handlers[CommandType.TRAIN] = self._handle_train
        self._handlers[CommandType.MARCH] = self._handle_march
        self._handlers[CommandType.SCOUT] = self._handle_scout
        self._handlers[CommandType.ATTACK] = self._handle_attack
        self._handlers[CommandType.TRANSPORT] = self._handle_transport
        self._handlers[CommandType.RESEARCH] = self._handle_research
    
    def start(self):
        """Start the command executor"""
        if self._executor_thread and self._executor_thread.is_alive():
            return
        
        self._stop_event.clear()
        self._executor_thread = threading.Thread(
            target=self._execution_loop,
            daemon=True
        )
        self._executor_thread.start()
    
    def stop(self):
        """Stop the command executor"""
        self._stop_event.set()
        if self._executor_thread:
            self._executor_thread.join(timeout=5.0)
    
    def pause(self):
        """Pause command execution"""
        self._paused = True
    
    def resume(self):
        """Resume command execution"""
        self._paused = False
    
    def queue_command(self, 
                      command_type: str,
                      target: str = "",
                      parameters: Dict = None,
                      priority: int = 5) -> GameCommand:
        """
        Queue a command for execution.
        
        Args:
            command_type: Type of command (use CommandType constants)
            target: Target of the command (city ID, coords, etc.)
            parameters: Command parameters
            priority: Priority 1-10 (higher = more urgent)
        
        Returns:
            GameCommand object
        """
        self._command_counter += 1
        cmd_id = f"cmd_{int(time.time())}_{self._command_counter}"
        
        command = GameCommand(
            id=cmd_id,
            command_type=command_type,
            target=target,
            parameters=parameters or {},
            priority=priority
        )
        
        self.pending_commands[cmd_id] = command
        # PriorityQueue uses (priority, item) - negative for higher priority first
        self.command_queue.put((-priority, cmd_id, command))
        
        return command
    
    def cancel_command(self, command_id: str) -> bool:
        """Cancel a pending command"""
        if command_id in self.pending_commands:
            command = self.pending_commands[command_id]
            if command.status == CommandStatus.PENDING:
                command.status = CommandStatus.CANCELLED
                return True
        return False
    
    def get_command(self, command_id: str) -> Optional[GameCommand]:
        """Get command by ID"""
        return self.pending_commands.get(command_id)
    
    def get_pending_count(self) -> int:
        """Get number of pending commands"""
        return self.command_queue.qsize()
    
    def clear_queue(self):
        """Clear all pending commands"""
        while not self.command_queue.empty():
            try:
                _, cmd_id, cmd = self.command_queue.get_nowait()
                cmd.status = CommandStatus.CANCELLED
            except queue.Empty:
                break
    
    def _execution_loop(self):
        """Main execution loop"""
        while not self._stop_event.is_set():
            if self._paused:
                time.sleep(0.1)
                continue
            
            try:
                # Get next command with timeout
                try:
                    _, cmd_id, command = self.command_queue.get(timeout=1.0)
                except queue.Empty:
                    continue
                
                # Skip cancelled commands
                if command.status == CommandStatus.CANCELLED:
                    continue
                
                # Rate limiting
                elapsed = (time.time() * 1000) - self.last_command_time
                if elapsed < self.min_delay_ms:
                    time.sleep((self.min_delay_ms - elapsed) / 1000)
                
                # Execute command
                self._execute_command(command)
                self.last_command_time = time.time() * 1000
                
            except Exception as e:
                continue
    
    def _execute_command(self, command: GameCommand):
        """Execute a single command"""
        command.status = CommandStatus.EXECUTING
        command.executed_at = datetime.now()
        
        try:
            # Get handler
            handler = self._handlers.get(command.command_type)
            
            if handler:
                result = handler(command)
                command.result = result
                command.status = CommandStatus.SUCCESS
            else:
                # Generic execution via connection
                if self.connection:
                    result = self._send_command(command)
                    command.result = result
                    command.status = CommandStatus.SUCCESS
                else:
                    # Simulate execution for testing
                    command.result = {"simulated": True, "command": command.command_type}
                    command.status = CommandStatus.SUCCESS
            
            command.completed_at = datetime.now()
            
            # Move to completed
            if command.id in self.pending_commands:
                del self.pending_commands[command.id]
            self.completed_commands.append(command)
            self.command_history.append(command)
            
            # Callback
            if self.on_command_complete:
                self.on_command_complete(command)
        
        except Exception as e:
            command.error = str(e)
            command.retries += 1
            
            if command.retries < command.max_retries:
                # Requeue for retry
                command.status = CommandStatus.PENDING
                self.command_queue.put((-command.priority, command.id, command))
            else:
                command.status = CommandStatus.FAILED
                command.completed_at = datetime.now()
                
                if command.id in self.pending_commands:
                    del self.pending_commands[command.id]
                self.completed_commands.append(command)
                
                if self.on_error:
                    self.on_error(command, str(e))
    
    def _send_command(self, command: GameCommand) -> Any:
        """Send command via connection"""
        # Build AMF message
        message = {
            "target_uri": command.command_type,
            "response_uri": f"/response/{command.id}",
            "data": {
                "target": command.target,
                **command.parameters
            }
        }
        
        # Send via connection (if available)
        if hasattr(self.connection, 'send'):
            return self.connection.send(message)
        
        return {"sent": True}
    
    # Command handlers
    def _handle_build(self, cmd: GameCommand) -> Dict:
        """Handle build command"""
        return {
            "action": "build",
            "building": cmd.parameters.get("building"),
            "position": cmd.parameters.get("position"),
            "city": cmd.target
        }
    
    def _handle_upgrade(self, cmd: GameCommand) -> Dict:
        """Handle upgrade command"""
        return {
            "action": "upgrade",
            "building": cmd.parameters.get("building"),
            "level": cmd.parameters.get("level", 1),
            "city": cmd.target
        }
    
    def _handle_train(self, cmd: GameCommand) -> Dict:
        """Handle train troops command"""
        return {
            "action": "train",
            "troop_type": cmd.parameters.get("troop_type"),
            "quantity": cmd.parameters.get("quantity", 1),
            "city": cmd.target
        }
    
    def _handle_march(self, cmd: GameCommand) -> Dict:
        """Handle march command"""
        return {
            "action": "march",
            "destination": cmd.parameters.get("destination"),
            "troops": cmd.parameters.get("troops", {}),
            "hero": cmd.parameters.get("hero"),
            "city": cmd.target
        }
    
    def _handle_scout(self, cmd: GameCommand) -> Dict:
        """Handle scout command"""
        return {
            "action": "scout",
            "target_x": cmd.parameters.get("x"),
            "target_y": cmd.parameters.get("y"),
            "city": cmd.target
        }
    
    def _handle_attack(self, cmd: GameCommand) -> Dict:
        """Handle attack command"""
        return {
            "action": "attack",
            "target_x": cmd.parameters.get("x"),
            "target_y": cmd.parameters.get("y"),
            "troops": cmd.parameters.get("troops", {}),
            "hero": cmd.parameters.get("hero"),
            "city": cmd.target
        }
    
    def _handle_transport(self, cmd: GameCommand) -> Dict:
        """Handle transport command"""
        return {
            "action": "transport",
            "destination": cmd.parameters.get("destination"),
            "resources": cmd.parameters.get("resources", {}),
            "city": cmd.target
        }
    
    def _handle_research(self, cmd: GameCommand) -> Dict:
        """Handle research command"""
        return {
            "action": "research",
            "tech": cmd.parameters.get("tech"),
            "city": cmd.target
        }
    
    # Convenience methods
    def build(self, city_id: str, building: str, position: int, priority: int = 5) -> GameCommand:
        """Queue a build command"""
        return self.queue_command(
            CommandType.BUILD,
            target=city_id,
            parameters={"building": building, "position": position},
            priority=priority
        )
    
    def train(self, city_id: str, troop_type: str, quantity: int, priority: int = 5) -> GameCommand:
        """Queue a train command"""
        return self.queue_command(
            CommandType.TRAIN,
            target=city_id,
            parameters={"troop_type": troop_type, "quantity": quantity},
            priority=priority
        )
    
    def march(self, city_id: str, x: int, y: int, troops: Dict, hero: str = None, priority: int = 5) -> GameCommand:
        """Queue a march command"""
        return self.queue_command(
            CommandType.MARCH,
            target=city_id,
            parameters={"destination": f"{x},{y}", "troops": troops, "hero": hero},
            priority=priority
        )
    
    def attack(self, city_id: str, x: int, y: int, troops: Dict, hero: str = None, priority: int = 8) -> GameCommand:
        """Queue an attack command"""
        return self.queue_command(
            CommandType.ATTACK,
            target=city_id,
            parameters={"x": x, "y": y, "troops": troops, "hero": hero},
            priority=priority
        )
    
    def scout(self, city_id: str, x: int, y: int, priority: int = 7) -> GameCommand:
        """Queue a scout command"""
        return self.queue_command(
            CommandType.SCOUT,
            target=city_id,
            parameters={"x": x, "y": y},
            priority=priority
        )
    
    def transport(self, city_id: str, dest_city: str, resources: Dict, priority: int = 5) -> GameCommand:
        """Queue a transport command"""
        return self.queue_command(
            CommandType.TRANSPORT,
            target=city_id,
            parameters={"destination": dest_city, "resources": resources},
            priority=priority
        )
