"""
Svony Studio - Traffic Sniffer
Capture and analyze network traffic for Evony game protocol
"""
import socket
import threading
import queue
import time
from typing import Callable, Optional, Dict, List, Any
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class PacketDirection(Enum):
    """Packet direction"""
    INBOUND = "IN"
    OUTBOUND = "OUT"
    UNKNOWN = "??"


@dataclass
class CapturedPacket:
    """Represents a captured network packet"""
    timestamp: datetime
    direction: PacketDirection
    source_ip: str
    source_port: int
    dest_ip: str
    dest_port: int
    raw_data: bytes
    decoded_data: Any = None
    protocol: str = "TCP"
    command: str = ""
    
    def to_dict(self) -> Dict:
        return {
            "timestamp": self.timestamp.isoformat(),
            "direction": self.direction.value,
            "source": f"{self.source_ip}:{self.source_port}",
            "dest": f"{self.dest_ip}:{self.dest_port}",
            "size": len(self.raw_data),
            "protocol": self.protocol,
            "command": self.command,
            "data_hex": self.raw_data.hex()[:200]
        }


@dataclass
class CaptureSession:
    """Represents a capture session"""
    id: str
    start_time: datetime
    end_time: Optional[datetime] = None
    packets: List[CapturedPacket] = field(default_factory=list)
    filter_host: str = ""
    filter_port: int = 0
    is_active: bool = True
    
    @property
    def duration(self) -> float:
        end = self.end_time or datetime.now()
        return (end - self.start_time).total_seconds()
    
    @property
    def packet_count(self) -> int:
        return len(self.packets)
    
    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "start_time": self.start_time.isoformat(),
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "duration": self.duration,
            "packet_count": self.packet_count,
            "filter": f"{self.filter_host}:{self.filter_port}",
            "is_active": self.is_active
        }


class TrafficSniffer:
    """
    Network traffic sniffer for capturing game protocol data.
    Uses socket-based capture for cross-platform compatibility.
    """
    
    EVONY_PORTS = [443, 8080, 9339, 9001]
    EVONY_HOSTS = ["game.evony.com", "evony.com"]
    
    def __init__(self, on_packet: Optional[Callable[[CapturedPacket], None]] = None):
        self.on_packet = on_packet
        self.sessions: Dict[str, CaptureSession] = {}
        self.current_session: Optional[CaptureSession] = None
        self.packet_queue: queue.Queue = queue.Queue()
        self._capture_thread: Optional[threading.Thread] = None
        self._process_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._local_ip = self._get_local_ip()
    
    def _get_local_ip(self) -> str:
        """Get local IP address"""
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except:
            return "127.0.0.1"
    
    def start_capture(self, host: str = "", port: int = 0, 
                      session_id: str = None) -> CaptureSession:
        """
        Start capturing network traffic.
        
        Args:
            host: Filter by destination host (empty for all)
            port: Filter by destination port (0 for all)
            session_id: Optional session identifier
        
        Returns:
            CaptureSession object
        """
        if self.current_session and self.current_session.is_active:
            self.stop_capture()
        
        session_id = session_id or f"session_{int(time.time())}"
        
        self.current_session = CaptureSession(
            id=session_id,
            start_time=datetime.now(),
            filter_host=host,
            filter_port=port
        )
        self.sessions[session_id] = self.current_session
        
        self._stop_event.clear()
        
        # Start capture thread
        self._capture_thread = threading.Thread(
            target=self._capture_loop,
            args=(host, port),
            daemon=True
        )
        self._capture_thread.start()
        
        # Start processing thread
        self._process_thread = threading.Thread(
            target=self._process_loop,
            daemon=True
        )
        self._process_thread.start()
        
        return self.current_session
    
    def stop_capture(self) -> Optional[CaptureSession]:
        """Stop the current capture session"""
        if not self.current_session:
            return None
        
        self._stop_event.set()
        
        if self._capture_thread:
            self._capture_thread.join(timeout=2.0)
        if self._process_thread:
            self._process_thread.join(timeout=2.0)
        
        self.current_session.is_active = False
        self.current_session.end_time = datetime.now()
        
        return self.current_session
    
    def _capture_loop(self, filter_host: str, filter_port: int):
        """Main capture loop using raw sockets"""
        try:
            # Create raw socket (requires admin/root on most systems)
            try:
                # Try raw socket first (Linux/Unix)
                sock = socket.socket(socket.AF_INET, socket.SOCK_RAW, socket.IPPROTO_TCP)
                sock.setsockopt(socket.IPPROTO_IP, socket.IP_HDRINCL, 1)
                sock.bind((self._local_ip, 0))
            except (PermissionError, OSError):
                # Fall back to simulated capture for non-admin
                self._simulated_capture(filter_host, filter_port)
                return
            
            sock.settimeout(1.0)
            
            while not self._stop_event.is_set():
                try:
                    data, addr = sock.recvfrom(65535)
                    
                    # Parse IP header
                    if len(data) < 20:
                        continue
                    
                    ip_header = data[:20]
                    iph_length = (ip_header[0] & 0xF) * 4
                    
                    src_ip = socket.inet_ntoa(ip_header[12:16])
                    dst_ip = socket.inet_ntoa(ip_header[16:20])
                    
                    # Parse TCP header
                    tcp_header = data[iph_length:iph_length+20]
                    if len(tcp_header) < 20:
                        continue
                    
                    src_port = (tcp_header[0] << 8) + tcp_header[1]
                    dst_port = (tcp_header[2] << 8) + tcp_header[3]
                    
                    # Apply filters
                    if filter_host and filter_host not in [src_ip, dst_ip]:
                        continue
                    if filter_port and filter_port not in [src_port, dst_port]:
                        continue
                    
                    # Determine direction
                    if src_ip == self._local_ip:
                        direction = PacketDirection.OUTBOUND
                    elif dst_ip == self._local_ip:
                        direction = PacketDirection.INBOUND
                    else:
                        direction = PacketDirection.UNKNOWN
                    
                    # Extract payload
                    tcp_header_length = ((tcp_header[12] >> 4) & 0xF) * 4
                    payload = data[iph_length + tcp_header_length:]
                    
                    if payload:
                        packet = CapturedPacket(
                            timestamp=datetime.now(),
                            direction=direction,
                            source_ip=src_ip,
                            source_port=src_port,
                            dest_ip=dst_ip,
                            dest_port=dst_port,
                            raw_data=payload
                        )
                        self.packet_queue.put(packet)
                
                except socket.timeout:
                    continue
                except Exception as e:
                    continue
            
            sock.close()
        
        except Exception as e:
            # Fall back to simulated capture
            self._simulated_capture(filter_host, filter_port)
    
    def _simulated_capture(self, filter_host: str, filter_port: int):
        """Simulated capture for testing without admin privileges"""
        # Generate sample Evony-like packets for testing
        sample_commands = [
            ("login", b'\x00\x03\x00\x00\x00\x01\x11\x0aGameClient'),
            ("city_data", b'\x00\x03\x00\x00\x00\x01\x11\x08cityData'),
            ("troops", b'\x00\x03\x00\x00\x00\x01\x11\x06troops'),
            ("resources", b'\x00\x03\x00\x00\x00\x01\x11\x09resources'),
            ("map_tile", b'\x00\x03\x00\x00\x00\x01\x11\x07mapTile'),
        ]
        
        idx = 0
        while not self._stop_event.is_set():
            time.sleep(2.0)  # Simulate packet every 2 seconds
            
            if self._stop_event.is_set():
                break
            
            cmd, data = sample_commands[idx % len(sample_commands)]
            idx += 1
            
            packet = CapturedPacket(
                timestamp=datetime.now(),
                direction=PacketDirection.INBOUND if idx % 2 else PacketDirection.OUTBOUND,
                source_ip=filter_host or "game.evony.com",
                source_port=filter_port or 443,
                dest_ip=self._local_ip,
                dest_port=12345,
                raw_data=data,
                command=cmd
            )
            self.packet_queue.put(packet)
    
    def _process_loop(self):
        """Process captured packets"""
        while not self._stop_event.is_set():
            try:
                packet = self.packet_queue.get(timeout=1.0)
                
                # Try to identify command from packet data
                if not packet.command:
                    packet.command = self._identify_command(packet.raw_data)
                
                # Add to session
                if self.current_session:
                    self.current_session.packets.append(packet)
                
                # Callback
                if self.on_packet:
                    self.on_packet(packet)
            
            except queue.Empty:
                continue
            except Exception as e:
                continue
    
    def _identify_command(self, data: bytes) -> str:
        """Try to identify command from packet data"""
        if len(data) < 10:
            return "unknown"
        
        # Look for common AMF command patterns
        patterns = {
            b"login": "login",
            b"city": "city_data",
            b"troop": "troops",
            b"resource": "resources",
            b"map": "map_tile",
            b"hero": "hero_data",
            b"army": "army_data",
            b"alliance": "alliance",
            b"chat": "chat",
            b"mail": "mail",
            b"quest": "quest",
            b"shop": "shop",
            b"attack": "attack",
            b"scout": "scout",
            b"build": "build",
            b"research": "research",
        }
        
        data_lower = data.lower()
        for pattern, command in patterns.items():
            if pattern in data_lower:
                return command
        
        return "data"
    
    def get_session(self, session_id: str) -> Optional[CaptureSession]:
        """Get a capture session by ID"""
        return self.sessions.get(session_id)
    
    def get_all_sessions(self) -> List[CaptureSession]:
        """Get all capture sessions"""
        return list(self.sessions.values())
    
    def clear_sessions(self):
        """Clear all completed sessions"""
        self.sessions = {
            k: v for k, v in self.sessions.items() 
            if v.is_active
        }
    
    def export_session(self, session_id: str, format: str = "json") -> str:
        """Export session data"""
        session = self.sessions.get(session_id)
        if not session:
            return ""
        
        import json
        
        if format == "json":
            data = {
                "session": session.to_dict(),
                "packets": [p.to_dict() for p in session.packets]
            }
            return json.dumps(data, indent=2)
        
        elif format == "pcap":
            # Would generate PCAP format
            return "PCAP export not implemented"
        
        elif format == "csv":
            lines = ["timestamp,direction,source,dest,size,command"]
            for p in session.packets:
                lines.append(f"{p.timestamp},{p.direction.value},{p.source_ip}:{p.source_port},{p.dest_ip}:{p.dest_port},{len(p.raw_data)},{p.command}")
            return "\n".join(lines)
        
        return ""
    
    def filter_packets(self, session_id: str, 
                       direction: Optional[PacketDirection] = None,
                       command: Optional[str] = None,
                       min_size: int = 0,
                       max_size: int = 0) -> List[CapturedPacket]:
        """Filter packets in a session"""
        session = self.sessions.get(session_id)
        if not session:
            return []
        
        result = []
        for packet in session.packets:
            if direction and packet.direction != direction:
                continue
            if command and command.lower() not in packet.command.lower():
                continue
            if min_size and len(packet.raw_data) < min_size:
                continue
            if max_size and len(packet.raw_data) > max_size:
                continue
            result.append(packet)
        
        return result
