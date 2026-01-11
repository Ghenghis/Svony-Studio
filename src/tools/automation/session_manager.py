"""
Svony Studio - Session Manager
Manage game sessions, credentials, and connection state
"""
from typing import Dict, List, Optional, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import json
import hashlib
from pathlib import Path


class SessionState(Enum):
    """Session states"""
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    AUTHENTICATED = "authenticated"
    ERROR = "error"
    BANNED = "banned"


@dataclass
class GameSession:
    """Game session data"""
    id: str
    server: str
    username: str
    state: SessionState = SessionState.DISCONNECTED
    player_id: str = ""
    alliance_id: str = ""
    cities: List[str] = field(default_factory=list)
    connected_at: Optional[datetime] = None
    last_activity: Optional[datetime] = None
    session_token: str = ""
    error_message: str = ""
    
    @property
    def is_active(self) -> bool:
        return self.state in [SessionState.CONNECTED, SessionState.AUTHENTICATED]
    
    @property
    def uptime(self) -> Optional[timedelta]:
        if self.connected_at and self.is_active:
            return datetime.now() - self.connected_at
        return None
    
    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "server": self.server,
            "username": self.username,
            "state": self.state.value,
            "player_id": self.player_id,
            "cities": len(self.cities),
            "uptime": str(self.uptime) if self.uptime else None,
            "last_activity": self.last_activity.isoformat() if self.last_activity else None
        }


@dataclass
class ServerConfig:
    """Server configuration"""
    name: str
    host: str
    port: int = 443
    use_ssl: bool = True
    game_version: str = "1.0"
    
    def to_dict(self) -> Dict:
        return {
            "name": self.name,
            "host": self.host,
            "port": self.port,
            "ssl": self.use_ssl
        }


class SessionManager:
    """
    Manage game sessions and credentials.
    Handles connection state, multi-account support, and session persistence.
    """
    
    # Known Evony servers
    KNOWN_SERVERS = {
        "na1": ServerConfig("NA Server 1", "na1.evony.com", 443),
        "na2": ServerConfig("NA Server 2", "na2.evony.com", 443),
        "eu1": ServerConfig("EU Server 1", "eu1.evony.com", 443),
        "asia1": ServerConfig("Asia Server 1", "asia1.evony.com", 443),
    }
    
    def __init__(self,
                 on_state_change: Optional[Callable[[GameSession, SessionState], None]] = None,
                 config_dir: str = None):
        self.on_state_change = on_state_change
        self.config_dir = Path(config_dir) if config_dir else Path(".")
        
        self.sessions: Dict[str, GameSession] = {}
        self.servers: Dict[str, ServerConfig] = self.KNOWN_SERVERS.copy()
        self.active_session: Optional[str] = None
        
        # Credentials (encrypted in real implementation)
        self._credentials: Dict[str, Dict] = {}
    
    def create_session(self, server_key: str, username: str) -> GameSession:
        """Create a new session"""
        server = self.servers.get(server_key)
        if not server:
            raise ValueError(f"Unknown server: {server_key}")
        
        session_id = f"{server_key}_{username}_{int(datetime.now().timestamp())}"
        
        session = GameSession(
            id=session_id,
            server=server_key,
            username=username
        )
        
        self.sessions[session_id] = session
        return session
    
    def get_session(self, session_id: str) -> Optional[GameSession]:
        """Get session by ID"""
        return self.sessions.get(session_id)
    
    def get_active_session(self) -> Optional[GameSession]:
        """Get currently active session"""
        if self.active_session:
            return self.sessions.get(self.active_session)
        return None
    
    def set_active(self, session_id: str) -> bool:
        """Set active session"""
        if session_id in self.sessions:
            self.active_session = session_id
            return True
        return False
    
    def connect(self, session_id: str) -> bool:
        """Connect session to server"""
        session = self.sessions.get(session_id)
        if not session:
            return False
        
        self._update_state(session, SessionState.CONNECTING)
        
        # In real implementation, would establish socket connection
        # For now, simulate successful connection
        session.connected_at = datetime.now()
        session.last_activity = datetime.now()
        self._update_state(session, SessionState.CONNECTED)
        
        return True
    
    def authenticate(self, session_id: str, password: str = None) -> bool:
        """Authenticate session"""
        session = self.sessions.get(session_id)
        if not session or session.state != SessionState.CONNECTED:
            return False
        
        # In real implementation, would send auth request
        # For now, simulate successful auth
        session.session_token = hashlib.sha256(
            f"{session.username}{datetime.now()}".encode()
        ).hexdigest()[:32]
        session.player_id = f"player_{hash(session.username) % 100000}"
        session.cities = ["city_1"]
        
        self._update_state(session, SessionState.AUTHENTICATED)
        return True
    
    def disconnect(self, session_id: str):
        """Disconnect session"""
        session = self.sessions.get(session_id)
        if not session:
            return
        
        session.session_token = ""
        session.connected_at = None
        self._update_state(session, SessionState.DISCONNECTED)
        
        if self.active_session == session_id:
            self.active_session = None
    
    def disconnect_all(self):
        """Disconnect all sessions"""
        for session_id in list(self.sessions.keys()):
            self.disconnect(session_id)
    
    def remove_session(self, session_id: str):
        """Remove session"""
        self.disconnect(session_id)
        if session_id in self.sessions:
            del self.sessions[session_id]
    
    def _update_state(self, session: GameSession, new_state: SessionState):
        """Update session state with callback"""
        old_state = session.state
        session.state = new_state
        session.last_activity = datetime.now()
        
        if self.on_state_change and old_state != new_state:
            self.on_state_change(session, new_state)
    
    def update_activity(self, session_id: str):
        """Update last activity timestamp"""
        session = self.sessions.get(session_id)
        if session:
            session.last_activity = datetime.now()
    
    def add_server(self, key: str, config: ServerConfig):
        """Add custom server"""
        self.servers[key] = config
    
    def get_servers(self) -> Dict[str, Dict]:
        """Get all servers"""
        return {k: v.to_dict() for k, v in self.servers.items()}
    
    def get_all_sessions(self) -> List[Dict]:
        """Get all sessions"""
        return [s.to_dict() for s in self.sessions.values()]
    
    def get_active_sessions(self) -> List[GameSession]:
        """Get all active sessions"""
        return [s for s in self.sessions.values() if s.is_active]
    
    def save_sessions(self, filepath: str = None):
        """Save sessions to file"""
        filepath = filepath or str(self.config_dir / "sessions.json")
        
        data = {
            "saved_at": datetime.now().isoformat(),
            "sessions": [
                {
                    "id": s.id,
                    "server": s.server,
                    "username": s.username,
                    "player_id": s.player_id
                }
                for s in self.sessions.values()
            ]
        }
        
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)
    
    def load_sessions(self, filepath: str = None):
        """Load sessions from file"""
        filepath = filepath or str(self.config_dir / "sessions.json")
        path = Path(filepath)
        
        if not path.exists():
            return
        
        with open(filepath) as f:
            data = json.load(f)
        
        for s_data in data.get("sessions", []):
            session = GameSession(
                id=s_data["id"],
                server=s_data["server"],
                username=s_data["username"],
                player_id=s_data.get("player_id", "")
            )
            self.sessions[session.id] = session
    
    def get_statistics(self) -> Dict:
        """Get session statistics"""
        active = len(self.get_active_sessions())
        
        return {
            "total_sessions": len(self.sessions),
            "active_sessions": active,
            "servers_available": len(self.servers),
            "current_active": self.active_session
        }
