#!/usr/bin/env python3
"""
tshark Integration for Svony Studio

Complete automation layer for protocol reverse engineering:
- Live traffic capture and analysis
- AMF packet decoding
- Protocol discovery
- Automated exploit testing
- Integration with all Svony Studio codecs

This gives you FULL automation capabilities for:
1. Capturing game traffic
2. Decoding protocols in real-time
3. Replaying/modifying packets
4. Testing exploits safely
5. Documenting protocol structure
"""

import subprocess
import json
import struct
import threading
import queue
import time
import socket
from pathlib import Path
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, field
from datetime import datetime
import sys

# Add parent paths for Svony Studio imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

# Try imports
try:
    import pyamf
    PYAMF_AVAILABLE = True
except ImportError:
    PYAMF_AVAILABLE = False

# Import our codecs
try:
    from src.codecs.sol_codec import SOLCodec
    from src.codecs.abc_codec import ABCCodec
    from src.codecs.rtmp_codec import RTMPCodec
    from src.codecs.swf_codec import SWFCodec
    CODECS_AVAILABLE = True
except ImportError:
    CODECS_AVAILABLE = False


@dataclass
class CapturedPacket:
    """Real-time captured packet"""
    timestamp: float
    frame_num: int
    direction: str
    src: str
    dst: str
    length: int
    payload: bytes
    decoded: Any = None


@dataclass
class ProtocolCommand:
    """Discovered protocol command"""
    name: str
    direction: str
    sample_payload: bytes
    decoded_params: Dict = field(default_factory=dict)
    first_seen: float = 0
    count: int = 1


class TSharkIntegration:
    """
    Complete tshark integration for Svony Studio.
    
    Capabilities:
    - Real-time packet capture
    - Live AMF decoding
    - Protocol discovery
    - Packet injection/replay
    - Exploit testing automation
    """
    
    TSHARK_PATHS = [
        r"C:\Program Files\Wireshark\tshark.exe",
        r"C:\Program Files (x86)\Wireshark\tshark.exe",
        "/usr/bin/tshark",
    ]
    
    EVONY_SERVERS = {
        'cc2': '216.66.17.168',
        'cc1': '216.66.17.167',
        'na1': '216.66.17.35',
    }
    
    def __init__(self, interface: int = 7, server: str = 'cc2'):
        self.interface = interface
        self.server = server
        self.server_ip = self.EVONY_SERVERS.get(server, server)
        
        self.tshark = self._find_tshark()
        self.capture_process: Optional[subprocess.Popen] = None
        self.packet_queue: queue.Queue = queue.Queue()
        self.running = False
        
        # Protocol discovery
        self.discovered_commands: Dict[str, ProtocolCommand] = {}
        self.packet_log: List[CapturedPacket] = []
        
        # Callbacks
        self.on_packet: Optional[Callable[[CapturedPacket], None]] = None
        self.on_command: Optional[Callable[[str, Dict], None]] = None
        
        # Stats
        self.stats = {
            'packets_captured': 0,
            'packets_decoded': 0,
            'commands_found': 0,
            'bytes_captured': 0,
        }
        
    def _find_tshark(self) -> Optional[str]:
        """Find tshark executable"""
        for path in self.TSHARK_PATHS:
            if Path(path).exists():
                return path
        return None
    
    # =========================================================================
    # CAPTURE METHODS
    # =========================================================================
    
    def start_capture(self, duration: int = 0, output_file: str = None) -> bool:
        """
        Start live packet capture.
        
        Args:
            duration: Capture duration in seconds (0 = unlimited)
            output_file: Optional pcap file to save
        """
        if not self.tshark:
            print("[!] tshark not found")
            return False
        
        if self.running:
            print("[!] Capture already running")
            return False
        
        # Build command
        cmd = [
            self.tshark,
            '-i', str(self.interface),
            '-f', f'host {self.server_ip} and port 443',
            '-T', 'fields',
            '-e', 'frame.number',
            '-e', 'frame.time_epoch',
            '-e', 'ip.src',
            '-e', 'ip.dst',
            '-e', 'tcp.srcport',
            '-e', 'tcp.dstport',
            '-e', 'tcp.payload',
            '-E', 'separator=|',
            '-l',  # Line-buffered output
        ]
        
        if duration > 0:
            cmd.extend(['-a', f'duration:{duration}'])
        
        if output_file:
            # Also save to file
            cmd.extend(['-w', output_file])
        
        print(f"[*] Starting capture on interface {self.interface}")
        print(f"[*] Filter: host {self.server_ip} and port 443")
        
        try:
            self.capture_process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1
            )
            
            self.running = True
            
            # Start reader thread
            self._reader_thread = threading.Thread(target=self._read_output, daemon=True)
            self._reader_thread.start()
            
            print("[+] Capture started")
            return True
            
        except Exception as e:
            print(f"[!] Failed to start capture: {e}")
            return False
    
    def stop_capture(self):
        """Stop packet capture"""
        self.running = False
        if self.capture_process:
            self.capture_process.terminate()
            self.capture_process = None
        print("[*] Capture stopped")
    
    def _read_output(self):
        """Read tshark output in real-time"""
        while self.running and self.capture_process:
            line = self.capture_process.stdout.readline()
            if not line:
                break
            
            try:
                self._process_line(line.strip())
            except Exception as e:
                pass
    
    def _process_line(self, line: str):
        """Process a single tshark output line"""
        parts = line.split('|')
        if len(parts) < 7:
            return
        
        frame_num = int(parts[0]) if parts[0] else 0
        timestamp = float(parts[1]) if parts[1] else time.time()
        src_ip = parts[2]
        dst_ip = parts[3]
        src_port = int(parts[4]) if parts[4] else 0
        dst_port = int(parts[5]) if parts[5] else 0
        payload_hex = parts[6].replace(':', '') if parts[6] else ''
        
        # Convert payload
        try:
            payload = bytes.fromhex(payload_hex) if payload_hex else b''
        except:
            payload = b''
        
        if not payload:
            return
        
        # Determine direction
        is_to_server = self.server_ip in dst_ip or dst_port == 443
        direction = 'C2S' if is_to_server else 'S2C'
        
        # Create packet
        packet = CapturedPacket(
            timestamp=timestamp,
            frame_num=frame_num,
            direction=direction,
            src=f"{src_ip}:{src_port}",
            dst=f"{dst_ip}:{dst_port}",
            length=len(payload),
            payload=payload
        )
        
        # Decode AMF
        packet.decoded = self._decode_payload(payload)
        
        # Update stats
        self.stats['packets_captured'] += 1
        self.stats['bytes_captured'] += len(payload)
        if packet.decoded:
            self.stats['packets_decoded'] += 1
        
        # Extract command
        cmd_name = self._extract_command(packet.decoded)
        if cmd_name:
            self._record_command(cmd_name, direction, payload, packet.decoded)
        
        # Store and callback
        self.packet_log.append(packet)
        if self.on_packet:
            self.on_packet(packet)
        
        # Print live
        self._print_packet(packet)
    
    def _decode_payload(self, data: bytes) -> Any:
        """Decode packet payload"""
        if not data or not PYAMF_AVAILABLE:
            return None
        
        # Try length-prefixed AMF
        if len(data) >= 4:
            length = struct.unpack('>I', data[:4])[0]
            if 0 < length <= len(data) - 4:
                payload = data[4:4+length]
                try:
                    return next(pyamf.decode(payload, encoding=pyamf.AMF3))
                except:
                    try:
                        return next(pyamf.decode(payload, encoding=pyamf.AMF0))
                    except:
                        pass
        
        # Try direct decode
        for encoding in [pyamf.AMF3, pyamf.AMF0]:
            try:
                return next(pyamf.decode(data, encoding=encoding))
            except:
                continue
        
        return None
    
    def _extract_command(self, decoded: Any) -> Optional[str]:
        """Extract command name from decoded data"""
        if isinstance(decoded, dict):
            return decoded.get('cmd') or decoded.get('command')
        return None
    
    def _record_command(self, name: str, direction: str, payload: bytes, decoded: Any):
        """Record discovered command"""
        if name in self.discovered_commands:
            self.discovered_commands[name].count += 1
        else:
            self.discovered_commands[name] = ProtocolCommand(
                name=name,
                direction=direction,
                sample_payload=payload,
                decoded_params=decoded if isinstance(decoded, dict) else {},
                first_seen=time.time()
            )
            self.stats['commands_found'] += 1
            
            if self.on_command:
                self.on_command(name, decoded)
    
    def _print_packet(self, packet: CapturedPacket):
        """Print packet to console"""
        dir_arrow = "→" if packet.direction == 'C2S' else "←"
        cmd = self._extract_command(packet.decoded) or "?"
        
        print(f"[{packet.frame_num:4}] {packet.direction} {dir_arrow} {cmd:<30} ({packet.length} bytes)")
    
    # =========================================================================
    # ANALYSIS METHODS
    # =========================================================================
    
    def get_protocol_summary(self) -> Dict:
        """Get summary of discovered protocol"""
        return {
            'server': self.server,
            'server_ip': self.server_ip,
            'stats': self.stats,
            'commands': {
                name: {
                    'direction': cmd.direction,
                    'count': cmd.count,
                    'sample_params': list(cmd.decoded_params.keys()) if cmd.decoded_params else []
                }
                for name, cmd in self.discovered_commands.items()
            }
        }
    
    def export_protocol(self, output_path: Path):
        """Export discovered protocol to JSON"""
        data = {
            'export_time': datetime.now().isoformat(),
            'server': self.server,
            'stats': self.stats,
            'commands': {},
            'packets': []
        }
        
        for name, cmd in self.discovered_commands.items():
            data['commands'][name] = {
                'direction': cmd.direction,
                'count': cmd.count,
                'sample_payload_hex': cmd.sample_payload.hex(),
                'decoded_params': cmd.decoded_params
            }
        
        for pkt in self.packet_log[-100:]:  # Last 100 packets
            data['packets'].append({
                'frame': pkt.frame_num,
                'time': pkt.timestamp,
                'direction': pkt.direction,
                'length': pkt.length,
                'payload_hex': pkt.payload.hex()[:200],
                'decoded': pkt.decoded
            })
        
        with open(output_path, 'w') as f:
            json.dump(data, f, indent=2, default=str)
        
        print(f"[+] Protocol exported to: {output_path}")
    
    # =========================================================================
    # REPLAY/INJECTION METHODS
    # =========================================================================
    
    def replay_packet(self, payload: bytes, wait_response: bool = True) -> Optional[bytes]:
        """
        Replay a captured packet to the server.
        
        WARNING: Use responsibly - may affect game state!
        """
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(10)
        
        try:
            sock.connect((self.server_ip, 443))
            
            # Send policy request first
            sock.send(b'<policy-file-request/>\x00')
            sock.recv(4096)
            
            # Reconnect for game traffic
            sock.close()
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(10)
            sock.connect((self.server_ip, 443))
            
            # Send payload
            sock.sendall(payload)
            
            if wait_response:
                import select
                ready = select.select([sock], [], [], 5)
                if ready[0]:
                    return sock.recv(4096)
            
            return None
            
        except Exception as e:
            print(f"[!] Replay failed: {e}")
            return None
        finally:
            sock.close()
    
    def build_command(self, cmd: str, params: Dict) -> bytes:
        """Build a command packet"""
        if not PYAMF_AVAILABLE:
            raise RuntimeError("pyamf required")
        
        msg = {'cmd': cmd, **params}
        encoded = pyamf.encode(msg, encoding=pyamf.AMF3).read()
        return struct.pack('>I', len(encoded)) + encoded
    
    # =========================================================================
    # INTEGRATION WITH SVONY STUDIO CODECS
    # =========================================================================
    
    def analyze_with_codecs(self, packet: CapturedPacket) -> Dict:
        """Analyze packet using all available codecs"""
        results = {'packet': packet.frame_num}
        
        if not CODECS_AVAILABLE:
            results['error'] = 'Codecs not available'
            return results
        
        # RTMP analysis
        try:
            rtmp = RTMPCodec()
            rtmp_result = rtmp.decode_chunk(packet.payload)
            if rtmp_result:
                results['rtmp'] = rtmp_result
        except:
            pass
        
        return results


# =============================================================================
# CLI INTERFACE
# =============================================================================

def interactive_capture():
    """Interactive capture session"""
    print("""
╔═══════════════════════════════════════════════════════════════════════════╗
║                    SVONY STUDIO - tshark Integration                      ║
║                                                                           ║
║  Real-time protocol reverse engineering and analysis                      ║
╚═══════════════════════════════════════════════════════════════════════════╝
""")
    
    # Get interface
    interface = input("Enter interface number [7]: ").strip() or "7"
    server = input("Enter server [cc2]: ").strip() or "cc2"
    
    tshark = TSharkIntegration(interface=int(interface), server=server)
    
    if not tshark.tshark:
        print("[!] tshark not found - install Wireshark")
        return
    
    print(f"\n[*] Server: {tshark.server_ip}")
    print("[*] Starting capture... Launch Evony and login!")
    print("[*] Press Ctrl+C to stop\n")
    
    try:
        tshark.start_capture()
        
        while tshark.running:
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\n[*] Stopping...")
    finally:
        tshark.stop_capture()
        
        # Print summary
        print(f"\n{'='*60}")
        print("CAPTURE SUMMARY")
        print(f"{'='*60}")
        print(f"Packets captured: {tshark.stats['packets_captured']}")
        print(f"Packets decoded:  {tshark.stats['packets_decoded']}")
        print(f"Commands found:   {tshark.stats['commands_found']}")
        print(f"Bytes captured:   {tshark.stats['bytes_captured']}")
        
        if tshark.discovered_commands:
            print(f"\nDiscovered Commands:")
            for name, cmd in tshark.discovered_commands.items():
                print(f"  {cmd.direction} {name} (x{cmd.count})")
        
        # Export
        output = Path(__file__).parent / 'captures' / f'protocol_{int(time.time())}.json'
        output.parent.mkdir(exist_ok=True)
        tshark.export_protocol(output)


if __name__ == '__main__':
    interactive_capture()
