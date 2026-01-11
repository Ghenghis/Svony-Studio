"""
Capture Agent - MITM Proxy and Packet Logging for Borg Swarm

Specialized agent for traffic interception:
- Runs MITM proxy for assigned account
- Logs all packets with timestamps
- Forwards to decrypt/analysis agents
- Handles SSL/TLS termination
"""

import logging
import time
import threading
import queue
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Optional, List, Callable, Any

logger = logging.getLogger(__name__)


class CaptureAgentState(Enum):
    """Agent state"""
    IDLE = "idle"
    INITIALIZING = "initializing"
    CAPTURING = "capturing"
    PAUSED = "paused"
    ERROR = "error"
    SHUTDOWN = "shutdown"


@dataclass
class CaptureConfig:
    """Configuration for capture agent"""
    agent_id: str
    account_id: str
    listen_port: int = 8888
    target_host: str = "evony.com"
    target_port: int = 443
    buffer_size: int = 65536
    log_raw: bool = True
    forward_to: List[str] = field(default_factory=list)  # Agent IDs to forward packets


@dataclass
class CapturedData:
    """Data captured by agent"""
    packet_id: str
    timestamp: float
    direction: str
    raw_data: bytes
    connection_id: str
    agent_id: str
    account_id: str


class CaptureAgent:
    """
    Borg agent specialized for packet capture.
    
    Features:
    - Per-account MITM proxy
    - Real-time packet logging
    - Integration with collective memory
    - Forward packets to analysis pipeline
    """
    
    def __init__(self, config: CaptureConfig):
        self.config = config
        self._state = CaptureAgentState.IDLE
        
        # Packet queue
        self._packet_queue: queue.Queue = queue.Queue(maxsize=10000)
        
        # Statistics
        self._stats = {
            "packets_captured": 0,
            "bytes_captured": 0,
            "connections": 0,
            "errors": 0,
            "started_at": 0,
        }
        
        # Callbacks for forwarding
        self._forward_callbacks: List[Callable[[CapturedData], None]] = []
        
        # Threading
        self._capture_thread: Optional[threading.Thread] = None
        self._forward_thread: Optional[threading.Thread] = None
        self._shutdown_event = threading.Event()
        
        # Packet counter
        self._packet_counter = 0
        
    @property
    def state(self) -> CaptureAgentState:
        return self._state
        
    @property
    def agent_id(self) -> str:
        return self.config.agent_id
        
    @property
    def is_capturing(self) -> bool:
        return self._state == CaptureAgentState.CAPTURING
        
    def start(self) -> bool:
        """Start the capture agent"""
        if self._state == CaptureAgentState.CAPTURING:
            return True
            
        try:
            self._state = CaptureAgentState.INITIALIZING
            self._shutdown_event.clear()
            self._stats["started_at"] = time.time()
            
            # Import packet interceptor
            from src.realtime.packet_interceptor import PacketInterceptor
            
            # Create interceptor
            self._interceptor = PacketInterceptor(
                listen_port=self.config.listen_port,
                target_host=self.config.target_host,
                target_port=self.config.target_port,
            )
            
            # Register packet callback
            self._interceptor.on_packet(self._on_packet_captured)
            
            # Start interceptor
            if not self._interceptor.start():
                raise RuntimeError("Failed to start interceptor")
                
            # Start forward thread
            self._forward_thread = threading.Thread(
                target=self._forward_loop,
                name=f"CaptureAgent_{self.config.agent_id}_Forward",
                daemon=True
            )
            self._forward_thread.start()
            
            self._state = CaptureAgentState.CAPTURING
            logger.info(f"Capture agent {self.config.agent_id} started on port {self.config.listen_port}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start capture agent: {e}")
            self._state = CaptureAgentState.ERROR
            return False
            
    def stop(self):
        """Stop the capture agent"""
        if self._state == CaptureAgentState.SHUTDOWN:
            return
            
        self._state = CaptureAgentState.SHUTDOWN
        self._shutdown_event.set()
        
        if hasattr(self, '_interceptor'):
            self._interceptor.stop()
            
        if self._forward_thread:
            self._forward_thread.join(timeout=2.0)
            
        logger.info(f"Capture agent {self.config.agent_id} stopped")
        
    def pause(self):
        """Pause capturing"""
        if self._state == CaptureAgentState.CAPTURING:
            self._state = CaptureAgentState.PAUSED
            
    def resume(self):
        """Resume capturing"""
        if self._state == CaptureAgentState.PAUSED:
            self._state = CaptureAgentState.CAPTURING
            
    def add_forward_callback(self, callback: Callable[[CapturedData], None]):
        """Add callback for forwarding captured packets"""
        self._forward_callbacks.append(callback)
        
    def get_statistics(self) -> Dict:
        """Get capture statistics"""
        uptime = time.time() - self._stats["started_at"] if self._stats["started_at"] else 0
        return {
            **self._stats,
            "state": self._state.value,
            "uptime_seconds": uptime,
            "queue_size": self._packet_queue.qsize(),
            "packets_per_second": self._stats["packets_captured"] / uptime if uptime > 0 else 0,
        }
        
    def get_recent_packets(self, count: int = 100) -> List[CapturedData]:
        """Get recent packets from queue"""
        packets = []
        temp_queue = queue.Queue()
        
        while not self._packet_queue.empty() and len(packets) < count:
            try:
                pkt = self._packet_queue.get_nowait()
                packets.append(pkt)
                temp_queue.put(pkt)
            except queue.Empty:
                break
                
        # Put packets back
        while not temp_queue.empty():
            try:
                self._packet_queue.put_nowait(temp_queue.get_nowait())
            except:
                break
                
        return packets
        
    # ========== Private Methods ==========
    
    def _on_packet_captured(self, packet):
        """Callback when packet is captured by interceptor"""
        if self._state != CaptureAgentState.CAPTURING:
            return
            
        self._packet_counter += 1
        
        captured = CapturedData(
            packet_id=f"cap_{self.config.agent_id}_{self._packet_counter:08d}",
            timestamp=packet.timestamp,
            direction=packet.direction,
            raw_data=packet.raw_data,
            connection_id=packet.connection_id,
            agent_id=self.config.agent_id,
            account_id=self.config.account_id,
        )
        
        # Update stats
        self._stats["packets_captured"] += 1
        self._stats["bytes_captured"] += len(packet.raw_data)
        
        # Add to queue
        try:
            self._packet_queue.put_nowait(captured)
        except queue.Full:
            self._stats["errors"] += 1
            
    def _forward_loop(self):
        """Forward packets to registered callbacks"""
        while not self._shutdown_event.is_set():
            try:
                packet = self._packet_queue.get(timeout=0.5)
                
                for callback in self._forward_callbacks:
                    try:
                        callback(packet)
                    except Exception as e:
                        logger.error(f"Forward callback error: {e}")
                        self._stats["errors"] += 1
                        
            except queue.Empty:
                continue


# Singleton per agent_id
_agents: Dict[str, CaptureAgent] = {}

def get_capture_agent(agent_id: str = "default", 
                      config: Optional[CaptureConfig] = None) -> CaptureAgent:
    """Get or create capture agent"""
    global _agents
    if agent_id not in _agents:
        if config is None:
            config = CaptureConfig(agent_id=agent_id, account_id="default")
        _agents[agent_id] = CaptureAgent(config)
    return _agents[agent_id]
