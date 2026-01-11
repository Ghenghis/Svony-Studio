"""
Svony Studio - Server Simulator
Simulate Evony game server for testing and development
"""
import socket
import ssl
import threading
import json
import time
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

from .amf_decoder import AMFEncoder, AMFDecoder


class ServerState(Enum):
    """Server state"""
    STOPPED = "stopped"
    STARTING = "starting"
    RUNNING = "running"
    STOPPING = "stopping"


@dataclass
class SimulatedPlayer:
    """Simulated player state"""
    session_id: str
    username: str
    cities: List[Dict] = field(default_factory=list)
    resources: Dict[str, int] = field(default_factory=dict)
    troops: Dict[str, int] = field(default_factory=dict)
    heroes: List[Dict] = field(default_factory=list)
    logged_in: bool = False
    
    def to_dict(self) -> Dict:
        return {
            "session_id": self.session_id,
            "username": self.username,
            "cities": len(self.cities),
            "logged_in": self.logged_in
        }


@dataclass
class ClientConnection:
    """Connected client"""
    socket: socket.socket
    address: tuple
    player: Optional[SimulatedPlayer] = None
    connected_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict:
        return {
            "address": f"{self.address[0]}:{self.address[1]}",
            "player": self.player.username if self.player else None,
            "connected": self.connected_at.isoformat()
        }


class ServerSimulator:
    """
    Simulates an Evony game server for testing bots and protocol analysis.
    Responds to AMF requests with realistic game data.
    """
    
    DEFAULT_PORT = 9339
    
    def __init__(self, 
                 host: str = "0.0.0.0",
                 port: int = DEFAULT_PORT,
                 on_client_connect: Optional[Callable[[ClientConnection], None]] = None,
                 on_request: Optional[Callable[[str, Dict], None]] = None):
        self.host = host
        self.port = port
        self.on_client_connect = on_client_connect
        self.on_request = on_request
        
        self.state = ServerState.STOPPED
        self.clients: Dict[str, ClientConnection] = {}
        self.players: Dict[str, SimulatedPlayer] = {}
        self.request_log: List[Dict] = []
        
        self._server_socket: Optional[socket.socket] = None
        self._server_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        
        # AMF codec
        self.amf_encoder = AMFEncoder()
        self.amf_decoder = AMFDecoder()
        
        # Request handlers
        self._handlers: Dict[str, Callable] = {}
        self._register_default_handlers()
        
        # Game state
        self._init_game_state()
    
    def _init_game_state(self):
        """Initialize default game state"""
        self.server_time = datetime.now()
        self.server_version = "1.0.0"
        self.map_size = (800, 800)
        
        # Default player template
        self.default_resources = {
            "food": 100000,
            "lumber": 100000,
            "stone": 50000,
            "iron": 50000,
            "gold": 10000
        }
        
        self.default_city = {
            "id": "city_1",
            "name": "Capital",
            "x": 400,
            "y": 400,
            "level": 1,
            "buildings": [],
            "troops": {}
        }
    
    def _register_default_handlers(self):
        """Register default request handlers"""
        self._handlers["login"] = self._handle_login
        self._handlers["getCityData"] = self._handle_get_city
        self._handlers["getResources"] = self._handle_get_resources
        self._handlers["getTroops"] = self._handle_get_troops
        self._handlers["getHeroes"] = self._handle_get_heroes
        self._handlers["train"] = self._handle_train
        self._handlers["build"] = self._handle_build
        self._handlers["march"] = self._handle_march
        self._handlers["scout"] = self._handle_scout
        self._handlers["getMapTile"] = self._handle_get_map_tile
    
    def start(self) -> bool:
        """Start the server"""
        if self.state != ServerState.STOPPED:
            return False
        
        try:
            self.state = ServerState.STARTING
            self._stop_event.clear()
            
            self._server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self._server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self._server_socket.bind((self.host, self.port))
            self._server_socket.listen(10)
            self._server_socket.settimeout(1.0)
            
            self._server_thread = threading.Thread(
                target=self._server_loop,
                daemon=True
            )
            self._server_thread.start()
            
            self.state = ServerState.RUNNING
            return True
        
        except Exception as e:
            self.state = ServerState.STOPPED
            return False
    
    def stop(self):
        """Stop the server"""
        if self.state != ServerState.RUNNING:
            return
        
        self.state = ServerState.STOPPING
        self._stop_event.set()
        
        # Close all client connections
        for client in list(self.clients.values()):
            try:
                client.socket.close()
            except:
                pass
        self.clients.clear()
        
        # Close server socket
        if self._server_socket:
            try:
                self._server_socket.close()
            except:
                pass
        
        if self._server_thread:
            self._server_thread.join(timeout=5.0)
        
        self.state = ServerState.STOPPED
    
    def _server_loop(self):
        """Main server loop"""
        while not self._stop_event.is_set():
            try:
                client_socket, address = self._server_socket.accept()
                
                # Create client connection
                client_id = f"{address[0]}:{address[1]}"
                client = ClientConnection(socket=client_socket, address=address)
                self.clients[client_id] = client
                
                # Callback
                if self.on_client_connect:
                    self.on_client_connect(client)
                
                # Start client handler thread
                threading.Thread(
                    target=self._handle_client,
                    args=(client_id,),
                    daemon=True
                ).start()
            
            except socket.timeout:
                continue
            except Exception as e:
                if not self._stop_event.is_set():
                    continue
    
    def _handle_client(self, client_id: str):
        """Handle client connection"""
        client = self.clients.get(client_id)
        if not client:
            return
        
        try:
            client.socket.settimeout(30.0)
            
            while not self._stop_event.is_set():
                # Read data
                try:
                    data = client.socket.recv(65535)
                    if not data:
                        break
                    
                    # Process request
                    response = self._process_request(client, data)
                    
                    if response:
                        client.socket.sendall(response)
                
                except socket.timeout:
                    continue
                except Exception as e:
                    break
        
        finally:
            # Cleanup
            try:
                client.socket.close()
            except:
                pass
            
            if client_id in self.clients:
                del self.clients[client_id]
    
    def _process_request(self, client: ClientConnection, data: bytes) -> Optional[bytes]:
        """Process incoming request"""
        try:
            # Try to decode AMF
            packet = self.amf_decoder.decode(data)
            
            for message in packet.messages:
                target = message.target_uri
                request_data = message.data
                
                # Log request
                log_entry = {
                    "time": datetime.now().isoformat(),
                    "client": f"{client.address[0]}:{client.address[1]}",
                    "target": target,
                    "data": str(request_data)[:200]
                }
                self.request_log.append(log_entry)
                
                # Callback
                if self.on_request:
                    self.on_request(target, request_data)
                
                # Find handler
                handler = self._handlers.get(target.split(".")[-1])
                if handler:
                    response_data = handler(client, request_data)
                else:
                    response_data = {"error": "Unknown command", "command": target}
                
                # Encode response
                response_message = {
                    "target_uri": f"/response/{target}",
                    "response_uri": "",
                    "data": response_data
                }
                
                return self.amf_encoder.encode([response_message])
        
        except Exception as e:
            # Return error response
            error_response = {"error": str(e)}
            return json.dumps(error_response).encode()
        
        return None
    
    # Request handlers
    def _handle_login(self, client: ClientConnection, data: Dict) -> Dict:
        """Handle login request"""
        username = data.get("username", "Player")
        password = data.get("password", "")
        
        # Create player
        session_id = f"session_{int(time.time())}"
        player = SimulatedPlayer(
            session_id=session_id,
            username=username,
            resources=self.default_resources.copy(),
            cities=[self.default_city.copy()],
            logged_in=True
        )
        
        self.players[session_id] = player
        client.player = player
        
        return {
            "success": True,
            "sessionId": session_id,
            "playerId": f"player_{hash(username) % 100000}",
            "username": username,
            "serverTime": int(self.server_time.timestamp()),
            "cities": player.cities
        }
    
    def _handle_get_city(self, client: ClientConnection, data: Dict) -> Dict:
        """Handle get city data request"""
        if not client.player:
            return {"error": "Not logged in"}
        
        city_id = data.get("cityId", "city_1")
        city = next((c for c in client.player.cities if c["id"] == city_id), None)
        
        if city:
            return {"success": True, "city": city}
        return {"error": "City not found"}
    
    def _handle_get_resources(self, client: ClientConnection, data: Dict) -> Dict:
        """Handle get resources request"""
        if not client.player:
            return {"error": "Not logged in"}
        
        return {
            "success": True,
            "resources": client.player.resources
        }
    
    def _handle_get_troops(self, client: ClientConnection, data: Dict) -> Dict:
        """Handle get troops request"""
        if not client.player:
            return {"error": "Not logged in"}
        
        return {
            "success": True,
            "troops": client.player.troops
        }
    
    def _handle_get_heroes(self, client: ClientConnection, data: Dict) -> Dict:
        """Handle get heroes request"""
        if not client.player:
            return {"error": "Not logged in"}
        
        return {
            "success": True,
            "heroes": client.player.heroes
        }
    
    def _handle_train(self, client: ClientConnection, data: Dict) -> Dict:
        """Handle train troops request"""
        if not client.player:
            return {"error": "Not logged in"}
        
        troop_type = data.get("troopType", "warrior")
        quantity = data.get("quantity", 1)
        
        # Simulate training
        current = client.player.troops.get(troop_type, 0)
        client.player.troops[troop_type] = current + quantity
        
        return {
            "success": True,
            "troopType": troop_type,
            "quantity": quantity,
            "totalTroops": client.player.troops[troop_type]
        }
    
    def _handle_build(self, client: ClientConnection, data: Dict) -> Dict:
        """Handle build request"""
        if not client.player:
            return {"error": "Not logged in"}
        
        building_type = data.get("buildingType", "cottage")
        position = data.get("position", 0)
        
        return {
            "success": True,
            "buildingType": building_type,
            "position": position,
            "timeRemaining": 60
        }
    
    def _handle_march(self, client: ClientConnection, data: Dict) -> Dict:
        """Handle march request"""
        if not client.player:
            return {"error": "Not logged in"}
        
        target_x = data.get("x", 0)
        target_y = data.get("y", 0)
        troops = data.get("troops", {})
        
        return {
            "success": True,
            "marchId": f"march_{int(time.time())}",
            "target": {"x": target_x, "y": target_y},
            "troops": troops,
            "eta": 300
        }
    
    def _handle_scout(self, client: ClientConnection, data: Dict) -> Dict:
        """Handle scout request"""
        target_x = data.get("x", 0)
        target_y = data.get("y", 0)
        
        # Generate fake scout report
        return {
            "success": True,
            "scoutReport": {
                "target": {"x": target_x, "y": target_y},
                "type": "npc",
                "level": 5,
                "troops": {"warrior": 1000, "archer": 500},
                "resources": {"food": 50000, "lumber": 30000}
            }
        }
    
    def _handle_get_map_tile(self, client: ClientConnection, data: Dict) -> Dict:
        """Handle get map tile request"""
        x = data.get("x", 0)
        y = data.get("y", 0)
        
        # Generate tile data
        tile_type = "empty"
        if (x + y) % 10 == 0:
            tile_type = "npc"
        elif (x * y) % 7 == 0:
            tile_type = "valley"
        
        return {
            "success": True,
            "tile": {
                "x": x,
                "y": y,
                "type": tile_type,
                "level": (x + y) % 10 + 1
            }
        }
    
    # Public API
    def register_handler(self, command: str, handler: Callable):
        """Register custom request handler"""
        self._handlers[command] = handler
    
    def get_clients(self) -> List[Dict]:
        """Get connected clients"""
        return [c.to_dict() for c in self.clients.values()]
    
    def get_players(self) -> List[Dict]:
        """Get logged in players"""
        return [p.to_dict() for p in self.players.values()]
    
    def get_request_log(self, limit: int = 100) -> List[Dict]:
        """Get recent request log"""
        return self.request_log[-limit:]
    
    def broadcast(self, message: Dict):
        """Broadcast message to all clients"""
        data = self.amf_encoder.encode([{
            "target_uri": "/broadcast",
            "response_uri": "",
            "data": message
        }])
        
        for client in self.clients.values():
            try:
                client.socket.sendall(data)
            except:
                pass
    
    def get_status(self) -> Dict:
        """Get server status"""
        return {
            "state": self.state.value,
            "host": self.host,
            "port": self.port,
            "clients": len(self.clients),
            "players": len(self.players),
            "requests_processed": len(self.request_log)
        }
