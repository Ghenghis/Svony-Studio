"""
Analysis Agent - Protocol Analysis for Borg Swarm

Specialized agent for protocol analysis:
- Classify packet types using PacketTypeDetector
- Map command structures and response formats
- Discover new commands from traffic
- Identify validation patterns
"""

import logging
import time
import threading
import queue
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Optional, List, Callable, Any

logger = logging.getLogger(__name__)


class AnalysisAgentState(Enum):
    IDLE = "idle"
    ANALYZING = "analyzing"
    ERROR = "error"
    SHUTDOWN = "shutdown"


@dataclass
class AnalysisConfig:
    agent_id: str
    learn_patterns: bool = True
    discover_commands: bool = True
    track_validation: bool = True


@dataclass
class AnalysisResult:
    packet_id: str
    timestamp: float
    command_id: int
    command_name: str
    category: str
    direction: str
    parameters: Dict[str, Any]
    is_new_command: bool = False
    validation_rules: List[Dict] = field(default_factory=list)


class AnalysisAgent:
    """
    Borg agent for protocol analysis.
    
    Features:
    - Packet type classification
    - Command structure mapping
    - Pattern learning
    - Validation rule discovery
    """
    
    def __init__(self, config: AnalysisConfig):
        self.config = config
        self._state = AnalysisAgentState.IDLE
        
        self._input_queue: queue.Queue = queue.Queue(maxsize=5000)
        
        self._stats = {
            "packets_analyzed": 0,
            "commands_discovered": 0,
            "patterns_learned": 0,
        }
        
        self._output_callbacks: List[Callable[[AnalysisResult], None]] = []
        self._process_thread: Optional[threading.Thread] = None
        self._shutdown_event = threading.Event()
        
        # Analysis tools
        self._packet_detector = None
        self._protocol_analyzer = None
        
    @property
    def state(self) -> AnalysisAgentState:
        return self._state
        
    def start(self) -> bool:
        try:
            from src.realtime import get_packet_type_detector
            from src.extraction import get_protocol_analyzer
            
            self._packet_detector = get_packet_type_detector()
            self._protocol_analyzer = get_protocol_analyzer()
            
            self._shutdown_event.clear()
            
            self._process_thread = threading.Thread(
                target=self._process_loop,
                name=f"AnalysisAgent_{self.config.agent_id}",
                daemon=True
            )
            self._process_thread.start()
            
            self._state = AnalysisAgentState.ANALYZING
            logger.info(f"Analysis agent {self.config.agent_id} started")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start analysis agent: {e}")
            self._state = AnalysisAgentState.ERROR
            return False
            
    def stop(self):
        self._state = AnalysisAgentState.SHUTDOWN
        self._shutdown_event.set()
        if self._process_thread:
            self._process_thread.join(timeout=2.0)
            
    def submit_packet(self, decrypted_data: bytes, packet_id: str,
                      direction: str = "s2c") -> bool:
        try:
            self._input_queue.put_nowait({
                "packet_id": packet_id,
                "data": decrypted_data,
                "direction": direction,
                "timestamp": time.time(),
            })
            return True
        except queue.Full:
            return False
            
    def add_output_callback(self, callback: Callable[[AnalysisResult], None]):
        self._output_callbacks.append(callback)
        
    def get_statistics(self) -> Dict:
        return {
            **self._stats,
            "state": self._state.value,
            "queue_size": self._input_queue.qsize(),
        }
        
    def get_discovered_commands(self) -> List[Dict]:
        if self._protocol_analyzer:
            return [cmd.to_dict() for cmd in self._protocol_analyzer.get_all_commands()]
        return []
        
    def _process_loop(self):
        while not self._shutdown_event.is_set():
            try:
                item = self._input_queue.get(timeout=0.5)
                result = self._analyze_packet(item)
                
                if result:
                    for callback in self._output_callbacks:
                        try:
                            callback(result)
                        except Exception as e:
                            logger.error(f"Output callback error: {e}")
                            
            except queue.Empty:
                continue
                
    def _analyze_packet(self, item: Dict) -> Optional[AnalysisResult]:
        from src.realtime import PacketDirection
        
        direction = PacketDirection.CLIENT_TO_SERVER if item["direction"] == "c2s" else PacketDirection.SERVER_TO_CLIENT
        
        # Detect packet type
        packet_info = self._packet_detector.detect(item["data"], direction)
        
        if not packet_info:
            return None
            
        # Check if new command
        is_new = packet_info.command_name.startswith("UNKNOWN")
        if is_new:
            self._stats["commands_discovered"] += 1
            
        # Analyze with protocol analyzer
        if packet_info.decoded_payload:
            self._protocol_analyzer.analyze_packet(
                packet_info.command_id,
                packet_info.decoded_payload,
                item["direction"]
            )
            
        self._stats["packets_analyzed"] += 1
        
        # Get validation rules for this command
        cmd_def = self._protocol_analyzer.get_command(packet_info.command_id)
        validation_rules = [r.to_dict() for r in cmd_def.validation_rules] if cmd_def else []
        
        return AnalysisResult(
            packet_id=item["packet_id"],
            timestamp=item["timestamp"],
            command_id=packet_info.command_id,
            command_name=packet_info.command_name,
            category=packet_info.category.value,
            direction=item["direction"],
            parameters=packet_info.decoded_payload or {},
            is_new_command=is_new,
            validation_rules=validation_rules,
        )


_agents: Dict[str, AnalysisAgent] = {}

def get_analysis_agent(agent_id: str = "default",
                       config: Optional[AnalysisConfig] = None) -> AnalysisAgent:
    global _agents
    if agent_id not in _agents:
        if config is None:
            config = AnalysisConfig(agent_id=agent_id)
        _agents[agent_id] = AnalysisAgent(config)
    return _agents[agent_id]
