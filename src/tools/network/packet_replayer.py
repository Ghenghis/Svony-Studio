"""
Svony Studio - Packet Replayer
Replay captured network packets for testing and analysis
"""
import socket
import ssl
import threading
import time
import queue
from typing import List, Dict, Optional, Callable, Any
from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from .traffic_sniffer import CapturedPacket, PacketDirection


class ReplayMode(Enum):
    """Packet replay modes"""
    SEQUENTIAL = "sequential"  # Replay in order with original timing
    IMMEDIATE = "immediate"    # Replay all immediately
    MANUAL = "manual"          # Step through manually
    MODIFIED = "modified"      # Replay with modifications


@dataclass
class ReplayResult:
    """Result of packet replay"""
    original_packet: CapturedPacket
    sent_data: bytes
    response_data: Optional[bytes]
    success: bool
    error: Optional[str]
    send_time: datetime
    response_time: Optional[datetime]
    
    @property
    def latency_ms(self) -> Optional[float]:
        if self.response_time and self.send_time:
            return (self.response_time - self.send_time).total_seconds() * 1000
        return None
    
    def to_dict(self) -> Dict:
        return {
            "success": self.success,
            "error": self.error,
            "sent_size": len(self.sent_data),
            "response_size": len(self.response_data) if self.response_data else 0,
            "latency_ms": self.latency_ms,
            "send_time": self.send_time.isoformat()
        }


@dataclass
class ReplaySession:
    """Replay session tracking"""
    id: str
    target_host: str
    target_port: int
    mode: ReplayMode
    packets_to_replay: List[CapturedPacket]
    results: List[ReplayResult]
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    is_active: bool = False
    current_index: int = 0
    
    @property
    def progress(self) -> float:
        if not self.packets_to_replay:
            return 100.0
        return (self.current_index / len(self.packets_to_replay)) * 100
    
    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "target": f"{self.target_host}:{self.target_port}",
            "mode": self.mode.value,
            "total_packets": len(self.packets_to_replay),
            "replayed": self.current_index,
            "progress": self.progress,
            "is_active": self.is_active,
            "success_count": sum(1 for r in self.results if r.success),
            "error_count": sum(1 for r in self.results if not r.success)
        }


class PacketReplayer:
    """
    Replay captured packets to test server responses.
    Supports SSL/TLS connections for game servers.
    """
    
    def __init__(self, 
                 on_result: Optional[Callable[[ReplayResult], None]] = None,
                 on_progress: Optional[Callable[[int, int], None]] = None):
        self.on_result = on_result
        self.on_progress = on_progress
        self.sessions: Dict[str, ReplaySession] = {}
        self.current_session: Optional[ReplaySession] = None
        self._socket: Optional[socket.socket] = None
        self._stop_event = threading.Event()
        self._replay_thread: Optional[threading.Thread] = None
        self._packet_modifiers: List[Callable[[bytes], bytes]] = []
    
    def create_session(self, 
                       packets: List[CapturedPacket],
                       target_host: str,
                       target_port: int,
                       mode: ReplayMode = ReplayMode.SEQUENTIAL,
                       session_id: str = None) -> ReplaySession:
        """
        Create a new replay session.
        
        Args:
            packets: List of packets to replay
            target_host: Target server hostname
            target_port: Target server port
            mode: Replay mode
            session_id: Optional session identifier
        
        Returns:
            ReplaySession object
        """
        session_id = session_id or f"replay_{int(time.time())}"
        
        # Filter to only outbound packets (client -> server)
        outbound = [p for p in packets if p.direction == PacketDirection.OUTBOUND]
        
        session = ReplaySession(
            id=session_id,
            target_host=target_host,
            target_port=target_port,
            mode=mode,
            packets_to_replay=outbound if outbound else packets,
            results=[]
        )
        
        self.sessions[session_id] = session
        return session
    
    def start_replay(self, session_id: str, use_ssl: bool = True) -> bool:
        """
        Start replaying packets in a session.
        
        Args:
            session_id: Session to replay
            use_ssl: Use SSL/TLS connection
        
        Returns:
            True if started successfully
        """
        session = self.sessions.get(session_id)
        if not session:
            return False
        
        if self.current_session and self.current_session.is_active:
            self.stop_replay()
        
        self.current_session = session
        session.is_active = True
        session.start_time = datetime.now()
        session.current_index = 0
        session.results = []
        
        self._stop_event.clear()
        
        # Connect to target
        try:
            self._connect(session.target_host, session.target_port, use_ssl)
        except Exception as e:
            session.is_active = False
            return False
        
        # Start replay thread
        self._replay_thread = threading.Thread(
            target=self._replay_loop,
            args=(session,),
            daemon=True
        )
        self._replay_thread.start()
        
        return True
    
    def stop_replay(self) -> Optional[ReplaySession]:
        """Stop current replay session"""
        if not self.current_session:
            return None
        
        self._stop_event.set()
        
        if self._replay_thread:
            self._replay_thread.join(timeout=5.0)
        
        self._disconnect()
        
        self.current_session.is_active = False
        self.current_session.end_time = datetime.now()
        
        return self.current_session
    
    def step_replay(self, session_id: str) -> Optional[ReplayResult]:
        """
        Replay next packet in manual mode.
        
        Args:
            session_id: Session ID
        
        Returns:
            ReplayResult or None if no more packets
        """
        session = self.sessions.get(session_id)
        if not session or session.mode != ReplayMode.MANUAL:
            return None
        
        if session.current_index >= len(session.packets_to_replay):
            return None
        
        packet = session.packets_to_replay[session.current_index]
        result = self._send_packet(packet)
        
        session.results.append(result)
        session.current_index += 1
        
        if self.on_result:
            self.on_result(result)
        
        return result
    
    def add_modifier(self, modifier: Callable[[bytes], bytes]):
        """Add a packet modifier function"""
        self._packet_modifiers.append(modifier)
    
    def clear_modifiers(self):
        """Clear all packet modifiers"""
        self._packet_modifiers = []
    
    def _connect(self, host: str, port: int, use_ssl: bool):
        """Connect to target server"""
        self._socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._socket.settimeout(10.0)
        
        try:
            self._socket.connect((host, port))
            
            if use_ssl:
                context = ssl.create_default_context()
                context.check_hostname = False
                context.verify_mode = ssl.CERT_NONE
                self._socket = context.wrap_socket(self._socket, server_hostname=host)
        
        except Exception as e:
            self._socket = None
            raise
    
    def _disconnect(self):
        """Disconnect from server"""
        if self._socket:
            try:
                self._socket.close()
            except:
                pass
            self._socket = None
    
    def _replay_loop(self, session: ReplaySession):
        """Main replay loop"""
        prev_time = None
        
        for i, packet in enumerate(session.packets_to_replay):
            if self._stop_event.is_set():
                break
            
            session.current_index = i
            
            # Apply timing for sequential mode
            if session.mode == ReplayMode.SEQUENTIAL and prev_time:
                delay = (packet.timestamp - prev_time).total_seconds()
                if delay > 0:
                    time.sleep(min(delay, 5.0))  # Cap at 5 seconds
            
            prev_time = packet.timestamp
            
            # Send packet
            result = self._send_packet(packet)
            session.results.append(result)
            
            # Callbacks
            if self.on_result:
                self.on_result(result)
            if self.on_progress:
                self.on_progress(i + 1, len(session.packets_to_replay))
            
            # Small delay between packets for immediate mode
            if session.mode == ReplayMode.IMMEDIATE:
                time.sleep(0.1)
        
        session.is_active = False
        session.end_time = datetime.now()
    
    def _send_packet(self, packet: CapturedPacket) -> ReplayResult:
        """Send a single packet and capture response"""
        send_time = datetime.now()
        data = packet.raw_data
        
        # Apply modifiers
        for modifier in self._packet_modifiers:
            try:
                data = modifier(data)
            except:
                pass
        
        try:
            if not self._socket:
                return ReplayResult(
                    original_packet=packet,
                    sent_data=data,
                    response_data=None,
                    success=False,
                    error="Not connected",
                    send_time=send_time,
                    response_time=None
                )
            
            # Send data
            self._socket.sendall(data)
            
            # Wait for response
            self._socket.settimeout(5.0)
            try:
                response = self._socket.recv(65535)
                response_time = datetime.now()
            except socket.timeout:
                response = None
                response_time = None
            
            return ReplayResult(
                original_packet=packet,
                sent_data=data,
                response_data=response,
                success=True,
                error=None,
                send_time=send_time,
                response_time=response_time
            )
        
        except Exception as e:
            return ReplayResult(
                original_packet=packet,
                sent_data=data,
                response_data=None,
                success=False,
                error=str(e),
                send_time=send_time,
                response_time=None
            )
    
    def get_session(self, session_id: str) -> Optional[ReplaySession]:
        """Get replay session by ID"""
        return self.sessions.get(session_id)
    
    def get_statistics(self, session_id: str) -> Dict:
        """Get replay statistics for a session"""
        session = self.sessions.get(session_id)
        if not session:
            return {}
        
        successful = [r for r in session.results if r.success]
        failed = [r for r in session.results if not r.success]
        latencies = [r.latency_ms for r in successful if r.latency_ms is not None]
        
        return {
            "total_packets": len(session.packets_to_replay),
            "replayed": len(session.results),
            "successful": len(successful),
            "failed": len(failed),
            "success_rate": len(successful) / len(session.results) * 100 if session.results else 0,
            "avg_latency_ms": sum(latencies) / len(latencies) if latencies else 0,
            "min_latency_ms": min(latencies) if latencies else 0,
            "max_latency_ms": max(latencies) if latencies else 0,
            "total_bytes_sent": sum(len(r.sent_data) for r in session.results),
            "total_bytes_received": sum(len(r.response_data) for r in session.results if r.response_data)
        }
    
    def export_results(self, session_id: str, format: str = "json") -> str:
        """Export replay results"""
        session = self.sessions.get(session_id)
        if not session:
            return ""
        
        import json
        
        if format == "json":
            data = {
                "session": session.to_dict(),
                "statistics": self.get_statistics(session_id),
                "results": [r.to_dict() for r in session.results]
            }
            return json.dumps(data, indent=2)
        
        elif format == "csv":
            lines = ["index,success,sent_size,response_size,latency_ms,error"]
            for i, r in enumerate(session.results):
                lines.append(f"{i},{r.success},{len(r.sent_data)},{len(r.response_data) if r.response_data else 0},{r.latency_ms or ''},{r.error or ''}")
            return "\n".join(lines)
        
        return ""


# Packet modifier utilities
def xor_modifier(key: int) -> Callable[[bytes], bytes]:
    """Create XOR modifier with specified key"""
    def modifier(data: bytes) -> bytes:
        return bytes(b ^ key for b in data)
    return modifier


def replace_modifier(old: bytes, new: bytes) -> Callable[[bytes], bytes]:
    """Create replace modifier"""
    def modifier(data: bytes) -> bytes:
        return data.replace(old, new)
    return modifier


def prefix_modifier(prefix: bytes) -> Callable[[bytes], bytes]:
    """Create prefix modifier"""
    def modifier(data: bytes) -> bytes:
        return prefix + data
    return modifier
