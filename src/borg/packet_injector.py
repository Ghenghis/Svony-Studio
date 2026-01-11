#!/usr/bin/env python3
"""
Svony Studio - Direct Packet Injector

Injects packets directly into existing Evony session by:
1. Capturing session from running Borg/AutoEvony via tshark
2. Replaying packets with modifications
3. Building new commands from scratch

Based on protocol discovered from G:\Evony_CentOS\AutoEvony2_scripts.txt
"""

import socket
import struct
import hashlib
import time
import json
from pathlib import Path
from typing import Dict, Any, Optional
from dataclasses import dataclass

try:
    import pyamf
    from pyamf import AMF3
    PYAMF_AVAILABLE = True
except ImportError:
    PYAMF_AVAILABLE = False


@dataclass  
class EvonySession:
    """Active Evony session info"""
    server_ip: str
    server_port: int = 443
    username: str = ""
    password_hash: str = ""
    session_token: str = ""
    castle_id: int = 0
    player_id: int = 0


class EvonyPacketBuilder:
    """
    Build Evony packets exactly like the client does.
    
    Protocol from AutoEvony source:
        ByteArray.writeObject({cmd: "command", data: {params}})
        socket.writeInt(length)
        socket.writeBytes(amf_data)
    """
    
    @staticmethod
    def build_packet(cmd: str, data: dict) -> bytes:
        """Build a complete Evony packet"""
        if not PYAMF_AVAILABLE:
            raise RuntimeError("pyamf required")
        
        # Create message object
        msg = {'cmd': cmd, 'data': data}
        
        # Encode with AMF3 (like ByteArray.writeObject)
        stream = pyamf.encode(msg, encoding=AMF3)
        encoded = stream.read()
        
        # Add 4-byte length prefix (big-endian)
        packet = struct.pack('>I', len(encoded)) + encoded
        
        return packet
    
    @staticmethod
    def build_version_packet(version: str = "091103_11") -> bytes:
        """Build version handshake packet"""
        return EvonyPacketBuilder.build_packet(
            "gameClient.version",
            version
        )
    
    @staticmethod
    def build_login_packet(username: str, password: str) -> bytes:
        """Build login packet with hashed password"""
        # Hash password (Evony uses MD5)
        pwd_hash = hashlib.md5(password.encode()).hexdigest()
        
        return EvonyPacketBuilder.build_packet(
            "login.login",
            {
                "user": username,
                "pwd": pwd_hash
            }
        )
    
    # =========================================================================
    # REAL IN-GAME COMMANDS - From AutoEvony source code
    # =========================================================================
    
    # Mission types from ObjConstants
    MISSION_TRANSPORT = 1
    MISSION_REINFORCE = 2  
    MISSION_SCOUT = 3
    MISSION_BUILD_CITY = 4
    MISSION_ATTACK = 5
    
    @staticmethod
    def coords_to_field_id(x: int, y: int) -> int:
        """Convert x,y coords to field ID (how Evony stores map positions)"""
        # Field ID = y * 800 + x (800 is map width)
        return y * 800 + x
    
    @staticmethod
    def build_send_scout(castle_id: int, target_x: int, target_y: int, 
                         hero_id: int = -1) -> bytes:
        """
        Send 1 scout to target location - REAL working command!
        
        Args:
            castle_id: Your castle ID
            target_x: Target X coordinate
            target_y: Target Y coordinate  
            hero_id: Hero ID (-1 for no hero, scouts don't need one)
        """
        target_field_id = EvonyPacketBuilder.coords_to_field_id(target_x, target_y)
        
        new_army_bean = {
            "missionType": EvonyPacketBuilder.MISSION_SCOUT,  # 3 = scout
            "targetPoint": target_field_id,
            "heroId": hero_id,
            "troops": {
                "scouter": 1  # Send 1 scout
            },
            "resource": {
                "gold": 0,
                "food": 0,
                "wood": 0,
                "stone": 0,
                "iron": 0
            },
            "restTime": 0
        }
        
        return EvonyPacketBuilder.build_packet(
            "army.newArmy",
            {
                "castleId": castle_id,
                "newArmyBean": new_army_bean
            }
        )
    
    @staticmethod
    def build_send_transport(castle_id: int, target_x: int, target_y: int,
                              food: int = 0, wood: int = 0, stone: int = 0, 
                              iron: int = 0, hero_id: int = -1) -> bytes:
        """
        Send transport to target - moves resources between cities
        """
        target_field_id = EvonyPacketBuilder.coords_to_field_id(target_x, target_y)
        
        new_army_bean = {
            "missionType": EvonyPacketBuilder.MISSION_TRANSPORT,  # 1 = transport
            "targetPoint": target_field_id,
            "heroId": hero_id,
            "troops": {
                "carriage": 1  # Need at least 1 transport
            },
            "resource": {
                "gold": 0,
                "food": food,
                "wood": wood,
                "stone": stone,
                "iron": iron
            },
            "restTime": 0
        }
        
        return EvonyPacketBuilder.build_packet(
            "army.newArmy",
            {
                "castleId": castle_id,
                "newArmyBean": new_army_bean
            }
        )
    
    @staticmethod
    def build_recall_army(army_id: int) -> bytes:
        """Recall an army back to castle"""
        return EvonyPacketBuilder.build_packet(
            "army.callBackArmy",
            {"armyId": army_id}
        )
    
    @staticmethod
    def build_get_castle_info(castle_id: int) -> bytes:
        """Get full castle info - safe read command"""
        return EvonyPacketBuilder.build_packet(
            "castle.UpdateCastleResources",
            {"castleId": castle_id}
        )


class DirectInjector:
    """
    Direct packet injection to Evony server.
    
    Note: Server may not respond if session isn't established properly.
    Best used with MITM proxy for session hijacking.
    """
    
    def __init__(self, server: str = 'cc2'):
        servers = {
            'cc2': '216.66.17.168',
            'cc1': '216.66.17.167', 
            'na1': '216.66.17.35',
        }
        self.server_ip = servers.get(server, server)
        self.server_port = 443
        self.socket: Optional[socket.socket] = None
        self.connected = False
        self.builder = EvonyPacketBuilder()
        
    def connect(self, timeout: int = 30) -> bool:
        """Connect to server"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.settimeout(timeout)
            self.socket.connect((self.server_ip, self.server_port))
            self.connected = True
            print(f"[+] Connected to {self.server_ip}:{self.server_port}")
            return True
        except Exception as e:
            print(f"[!] Connection failed: {e}")
            return False
    
    def disconnect(self):
        """Disconnect from server"""
        if self.socket:
            try:
                self.socket.close()
            except:
                pass
        self.connected = False
    
    def send_packet(self, packet: bytes) -> bool:
        """Send raw packet"""
        if not self.connected:
            return False
        try:
            self.socket.sendall(packet)
            return True
        except Exception as e:
            print(f"[!] Send failed: {e}")
            return False
    
    def receive_packet(self, timeout: int = 10) -> Optional[dict]:
        """Receive and decode response packet"""
        if not self.connected or not PYAMF_AVAILABLE:
            return None
        
        try:
            self.socket.settimeout(timeout)
            
            # Read length header
            header = b''
            while len(header) < 4:
                chunk = self.socket.recv(4 - len(header))
                if not chunk:
                    return None
                header += chunk
            
            length = struct.unpack('>I', header)[0]
            
            # Read body
            body = b''
            while len(body) < length:
                chunk = self.socket.recv(length - len(body))
                if not chunk:
                    return None
                body += chunk
            
            # Decode AMF3
            decoded = pyamf.decode(body, encoding=AMF3).readElement()
            return decoded
            
        except socket.timeout:
            return None
        except Exception as e:
            print(f"[!] Receive error: {e}")
            return None
    
    def send_command(self, cmd: str, data: dict) -> Optional[dict]:
        """Send command and wait for response"""
        packet = self.builder.build_packet(cmd, data)
        
        if not self.send_packet(packet):
            return None
        
        return self.receive_packet()
    
    def login(self, username: str, password: str) -> Optional[dict]:
        """Attempt login"""
        # Send version first
        version_packet = self.builder.build_version_packet()
        self.send_packet(version_packet)
        
        # Small delay
        time.sleep(0.5)
        
        # Send login
        login_packet = self.builder.build_login_packet(username, password)
        self.send_packet(login_packet)
        
        # Wait for response
        return self.receive_packet(timeout=30)


def test_packet_builder():
    """Test packet building"""
    print("=== Testing Packet Builder ===\n")
    
    builder = EvonyPacketBuilder()
    
    # Test version packet
    version_pkt = builder.build_version_packet()
    print(f"Version packet: {len(version_pkt)} bytes")
    print(f"Hex: {version_pkt.hex()}\n")
    
    # Test login packet
    login_pkt = builder.build_login_packet("test@test.com", "password123")
    print(f"Login packet: {len(login_pkt)} bytes")
    print(f"Hex: {login_pkt[:50].hex()}...\n")
    
    # Test troop overflow packet
    troop_pkt = builder.build_troop_produce(
        castle_id=12345,
        position_id=1,
        troop_type=6,  # Archer
        amount=6135036  # Overflow value
    )
    print(f"Troop overflow packet: {len(troop_pkt)} bytes")
    print(f"Hex: {troop_pkt.hex()}\n")
    
    # Decode to verify
    if PYAMF_AVAILABLE:
        payload = troop_pkt[4:]
        decoded = pyamf.decode(payload, encoding=AMF3).readElement()
        print(f"Decoded: {json.dumps(decoded, indent=2, default=str)}")


def test_crazykiwi_connection():
    """Test connection with crazykiwi account"""
    print("\n=== Testing CrazyKiwi Connection ===\n")
    
    injector = DirectInjector(server='cc2')
    
    if not injector.connect():
        return
    
    print("[*] Attempting login...")
    response = injector.login(
        username="janette-scott@hotmail.com",
        password="system1019876"
    )
    
    if response:
        print(f"[+] Got response!")
        print(json.dumps(response, indent=2, default=str))
    else:
        print("[!] No response - server may require different handshake")
        print("[*] Try using MITM proxy instead for session hijacking")
    
    injector.disconnect()


if __name__ == '__main__':
    if not PYAMF_AVAILABLE:
        print("[!] Install pyamf: pip install pyamf")
        exit(1)
    
    test_packet_builder()
    test_crazykiwi_connection()
