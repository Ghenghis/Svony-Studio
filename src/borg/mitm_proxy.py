#!/usr/bin/env python3
"""
Svony Studio - MITM Proxy for Evony

Intercepts traffic between AutoEvony/Borg and Evony server.
Allows real-time packet inspection, modification, and injection.

Usage:
    1. Start this proxy
    2. Configure AutoEvony to use proxy (localhost:8443)
    3. All traffic flows through for inspection/injection

Based on protocol from G:\Evony_CentOS\AutoEvony2_scripts.txt:
    - 4-byte length prefix (big-endian int)
    - AMF3 encoded object: {cmd: "command", data: {params}}
"""

import socket
import struct
import threading
import queue
import time
import json
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, field
from datetime import datetime
import sys

# AMF support
try:
    import pyamf
    from pyamf import AMF3
    PYAMF_AVAILABLE = True
except ImportError:
    PYAMF_AVAILABLE = False
    print("[!] pyamf not available - install with: pip install pyamf")


@dataclass
class ProxiedPacket:
    """Intercepted packet"""
    timestamp: float
    direction: str  # 'C2S' or 'S2C'
    raw_data: bytes
    length: int
    decoded: Any = None
    command: str = ""
    modified: bool = False


class EvonyMITMProxy:
    """
    Man-in-the-Middle proxy for Evony traffic.
    
    Sits between AutoEvony client and Evony server to:
    - Capture all packets
    - Decode AMF3 in real-time
    - Allow packet injection
    - Modify packets on-the-fly
    """
    
    EVONY_SERVERS = {
        'cc2': ('216.66.17.168', 443),
        'cc1': ('216.66.17.167', 443),
        'na1': ('216.66.17.35', 443),
    }
    
    def __init__(self, 
                 listen_port: int = 8443,
                 target_server: str = 'cc2',
                 log_packets: bool = True):
        
        self.listen_port = listen_port
        self.target_host, self.target_port = self.EVONY_SERVERS.get(
            target_server, (target_server, 443)
        )
        self.log_packets = log_packets
        
        # Sockets
        self.proxy_socket: Optional[socket.socket] = None
        self.client_socket: Optional[socket.socket] = None
        self.server_socket: Optional[socket.socket] = None
        
        # State
        self.running = False
        self.connected = False
        
        # Packet storage
        self.packet_log: List[ProxiedPacket] = []
        self.inject_queue: queue.Queue = queue.Queue()
        
        # Callbacks
        self.on_packet: Optional[Callable[[ProxiedPacket], Optional[bytes]]] = None
        self.on_connect: Optional[Callable[[], None]] = None
        
        # Stats
        self.stats = {
            'packets_c2s': 0,
            'packets_s2c': 0,
            'bytes_c2s': 0,
            'bytes_s2c': 0,
            'injected': 0,
        }
    
    def start(self):
        """Start the proxy server"""
        print(f"""
╔═══════════════════════════════════════════════════════════════╗
║           EVONY MITM PROXY - Real-Time Injection              ║
╠═══════════════════════════════════════════════════════════════╣
║  Listen:  localhost:{self.listen_port:<43} ║
║  Target:  {self.target_host}:{self.target_port:<40} ║
╚═══════════════════════════════════════════════════════════════╝
""")
        
        self.proxy_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.proxy_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.proxy_socket.bind(('127.0.0.1', self.listen_port))
        self.proxy_socket.listen(1)
        self.proxy_socket.settimeout(1.0)
        
        self.running = True
        print(f"[*] Proxy listening on localhost:{self.listen_port}")
        print(f"[*] Configure AutoEvony to connect to: 127.0.0.1:{self.listen_port}")
        print("[*] Waiting for client connection...")
        
        while self.running:
            try:
                self.client_socket, addr = self.proxy_socket.accept()
                print(f"[+] Client connected from {addr}")
                self._handle_connection()
            except socket.timeout:
                continue
            except Exception as e:
                print(f"[!] Error: {e}")
                break
    
    def stop(self):
        """Stop the proxy"""
        self.running = False
        self.connected = False
        
        for sock in [self.client_socket, self.server_socket, self.proxy_socket]:
            if sock:
                try:
                    sock.close()
                except:
                    pass
    
    def _handle_connection(self):
        """Handle a client connection"""
        # Connect to real server
        print(f"[*] Connecting to server {self.target_host}:{self.target_port}...")
        
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.settimeout(30)
        
        try:
            self.server_socket.connect((self.target_host, self.target_port))
            print("[+] Connected to Evony server")
            self.connected = True
            
            if self.on_connect:
                self.on_connect()
            
            # Start relay threads
            c2s_thread = threading.Thread(
                target=self._relay_c2s, 
                daemon=True
            )
            s2c_thread = threading.Thread(
                target=self._relay_s2c,
                daemon=True
            )
            inject_thread = threading.Thread(
                target=self._inject_loop,
                daemon=True
            )
            
            c2s_thread.start()
            s2c_thread.start()
            inject_thread.start()
            
            # Wait for threads
            while self.connected and self.running:
                time.sleep(0.1)
                
        except Exception as e:
            print(f"[!] Server connection failed: {e}")
        finally:
            self.connected = False
    
    def _relay_c2s(self):
        """Relay client -> server traffic"""
        buffer = b''
        
        while self.connected:
            try:
                data = self.client_socket.recv(65535)
                if not data:
                    print("[*] Client disconnected")
                    self.connected = False
                    break
                
                buffer += data
                
                # Process complete packets
                while len(buffer) >= 4:
                    length = struct.unpack('>I', buffer[:4])[0]
                    
                    if len(buffer) < 4 + length:
                        break  # Wait for more data
                    
                    # Extract packet
                    packet_data = buffer[:4 + length]
                    buffer = buffer[4 + length:]
                    
                    # Process packet
                    packet = self._process_packet(packet_data, 'C2S')
                    
                    # Allow modification
                    modified_data = packet_data
                    if self.on_packet:
                        result = self.on_packet(packet)
                        if result is not None:
                            modified_data = result
                            packet.modified = True
                    
                    # Forward to server
                    self.server_socket.sendall(modified_data)
                    
                    self.stats['packets_c2s'] += 1
                    self.stats['bytes_c2s'] += len(modified_data)
                    
            except socket.timeout:
                continue
            except Exception as e:
                print(f"[!] C2S relay error: {e}")
                self.connected = False
                break
    
    def _relay_s2c(self):
        """Relay server -> client traffic"""
        buffer = b''
        
        while self.connected:
            try:
                data = self.server_socket.recv(65535)
                if not data:
                    print("[*] Server disconnected")
                    self.connected = False
                    break
                
                buffer += data
                
                # Process complete packets
                while len(buffer) >= 4:
                    length = struct.unpack('>I', buffer[:4])[0]
                    
                    if len(buffer) < 4 + length:
                        break
                    
                    packet_data = buffer[:4 + length]
                    buffer = buffer[4 + length:]
                    
                    # Process packet
                    packet = self._process_packet(packet_data, 'S2C')
                    
                    # Allow modification
                    modified_data = packet_data
                    if self.on_packet:
                        result = self.on_packet(packet)
                        if result is not None:
                            modified_data = result
                            packet.modified = True
                    
                    # Forward to client
                    self.client_socket.sendall(modified_data)
                    
                    self.stats['packets_s2c'] += 1
                    self.stats['bytes_s2c'] += len(modified_data)
                    
            except socket.timeout:
                continue
            except Exception as e:
                print(f"[!] S2C relay error: {e}")
                self.connected = False
                break
    
    def _inject_loop(self):
        """Process injection queue"""
        while self.connected:
            try:
                packet = self.inject_queue.get(timeout=0.1)
                if packet and self.server_socket:
                    self.server_socket.sendall(packet)
                    self.stats['injected'] += 1
                    print(f"[INJECT] Sent {len(packet)} bytes")
            except queue.Empty:
                continue
            except Exception as e:
                print(f"[!] Inject error: {e}")
    
    def _process_packet(self, data: bytes, direction: str) -> ProxiedPacket:
        """Process and decode a packet"""
        length = struct.unpack('>I', data[:4])[0]
        payload = data[4:]
        
        packet = ProxiedPacket(
            timestamp=time.time(),
            direction=direction,
            raw_data=data,
            length=length
        )
        
        # Decode AMF3
        if PYAMF_AVAILABLE:
            try:
                decoded = pyamf.decode(payload, encoding=AMF3).readElement()
                packet.decoded = decoded
                packet.command = decoded.get('cmd', '') if isinstance(decoded, dict) else ''
            except:
                pass
        
        # Log
        if self.log_packets:
            self.packet_log.append(packet)
            self._print_packet(packet)
        
        return packet
    
    def _print_packet(self, packet: ProxiedPacket):
        """Print packet info"""
        arrow = "→" if packet.direction == 'C2S' else "←"
        cmd = packet.command or "?"
        print(f"[{packet.direction}] {arrow} {cmd:<40} ({packet.length} bytes)")
    
    # =========================================================================
    # INJECTION METHODS
    # =========================================================================
    
    def inject_command(self, cmd: str, data: dict) -> bool:
        """Inject a command to the server"""
        if not self.connected or not PYAMF_AVAILABLE:
            return False
        
        try:
            # Build packet exactly like AutoEvony does
            msg = {'cmd': cmd, 'data': data}
            
            # Encode with AMF3
            encoded = pyamf.encode(msg, encoding=AMF3).read()
            
            # Add length prefix
            packet = struct.pack('>I', len(encoded)) + encoded
            
            # Queue for injection
            self.inject_queue.put(packet)
            
            print(f"[INJECT] Queued: {cmd}")
            return True
            
        except Exception as e:
            print(f"[!] Inject failed: {e}")
            return False
    
    # =========================================================================
    # REAL IN-GAME INJECTIONS - From AutoEvony source
    # =========================================================================
    
    # Mission types
    MISSION_TRANSPORT = 1
    MISSION_REINFORCE = 2
    MISSION_SCOUT = 3
    MISSION_ATTACK = 5
    
    @staticmethod
    def coords_to_field_id(x: int, y: int) -> int:
        """Convert x,y to field ID"""
        return y * 800 + x
    
    def inject_send_scout(self, castle_id: int, target_x: int, target_y: int):
        """
        Send 1 scout to target - REAL baby step test!
        Works on any account with scouts, no food needed.
        """
        target_field_id = self.coords_to_field_id(target_x, target_y)
        
        return self.inject_command("army.newArmy", {
            "castleId": castle_id,
            "newArmyBean": {
                "missionType": self.MISSION_SCOUT,  # 3
                "targetPoint": target_field_id,
                "heroId": -1,  # No hero needed for scout
                "troops": {
                    "scouter": 1  # Just 1 scout
                },
                "resource": {
                    "gold": 0, "food": 0, "wood": 0, "stone": 0, "iron": 0
                },
                "restTime": 0
            }
        })
    
    def inject_recall_army(self, army_id: int):
        """Recall army back to castle"""
        return self.inject_command("army.callBackArmy", {
            "armyId": army_id
        })
    
    def inject_refresh_castle(self, castle_id: int):
        """Refresh castle resources - safe read"""
        return self.inject_command("castle.UpdateCastleResources", {
            "castleId": castle_id
        })
    
    def get_stats(self) -> dict:
        """Get proxy statistics"""
        return {
            **self.stats,
            'packets_logged': len(self.packet_log),
            'connected': self.connected
        }


def main():
    """Interactive proxy session"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Evony MITM Proxy')
    parser.add_argument('-p', '--port', type=int, default=8443, help='Listen port')
    parser.add_argument('-s', '--server', default='cc2', help='Target server (cc1/cc2/na1)')
    args = parser.parse_args()
    
    proxy = EvonyMITMProxy(
        listen_port=args.port,
        target_server=args.server
    )
    
    print("""
To use this proxy:
1. Start AutoEvony
2. In AutoEvony settings, set proxy to: 127.0.0.1:8443
3. Login with crazykiwi account
4. Watch packets flow through!

Commands (while running):
    Ctrl+C to stop
""")
    
    try:
        proxy.start()
    except KeyboardInterrupt:
        print("\n[*] Stopping proxy...")
        proxy.stop()
        
        # Print stats
        stats = proxy.get_stats()
        print(f"\n=== Session Stats ===")
        print(f"Packets C2S: {stats['packets_c2s']}")
        print(f"Packets S2C: {stats['packets_s2c']}")
        print(f"Injected: {stats['injected']}")


if __name__ == '__main__':
    main()
