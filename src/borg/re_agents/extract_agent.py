"""
Extract Agent - Data Extraction for Borg Swarm

Specialized agent for data extraction:
- Parse game state from decoded packets
- Extract player information
- Store in collective database
- Update world state model
"""

import logging
import time
import threading
import queue
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Optional, List, Callable, Any

logger = logging.getLogger(__name__)


class ExtractAgentState(Enum):
    IDLE = "idle"
    EXTRACTING = "extracting"
    ERROR = "error"
    SHUTDOWN = "shutdown"


@dataclass
class ExtractConfig:
    agent_id: str
    extract_game_state: bool = True
    extract_player_info: bool = True
    extract_security: bool = True
    store_to_db: bool = True


@dataclass
class ExtractedData:
    packet_id: str
    timestamp: float
    data_type: str  # "game_state", "player", "security", etc.
    data: Dict[str, Any]
    player_id: int = 0
    city_id: int = 0


class ExtractAgent:
    """
    Borg agent for data extraction.
    
    Features:
    - Game state extraction
    - Player info extraction
    - Security parameter extraction
    - Collective memory storage
    """
    
    def __init__(self, config: ExtractConfig):
        self.config = config
        self._state = ExtractAgentState.IDLE
        
        self._input_queue: queue.Queue = queue.Queue(maxsize=5000)
        
        self._stats = {
            "packets_processed": 0,
            "game_states_extracted": 0,
            "players_extracted": 0,
            "security_params_extracted": 0,
        }
        
        self._output_callbacks: List[Callable[[ExtractedData], None]] = []
        self._process_thread: Optional[threading.Thread] = None
        self._shutdown_event = threading.Event()
        
        # Extractors
        self._game_state_extractor = None
        self._security_extractor = None
        
    @property
    def state(self) -> ExtractAgentState:
        return self._state
        
    def start(self) -> bool:
        try:
            from src.extraction import get_game_state_extractor, get_security_extractor
            
            self._game_state_extractor = get_game_state_extractor()
            self._security_extractor = get_security_extractor()
            
            self._shutdown_event.clear()
            
            self._process_thread = threading.Thread(
                target=self._process_loop,
                name=f"ExtractAgent_{self.config.agent_id}",
                daemon=True
            )
            self._process_thread.start()
            
            self._state = ExtractAgentState.EXTRACTING
            logger.info(f"Extract agent {self.config.agent_id} started")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start extract agent: {e}")
            self._state = ExtractAgentState.ERROR
            return False
            
    def stop(self):
        self._state = ExtractAgentState.SHUTDOWN
        self._shutdown_event.set()
        if self._process_thread:
            self._process_thread.join(timeout=2.0)
            
    def submit_packet(self, decoded_payload: Dict, packet_id: str,
                      command_id: int = 0, session_id: str = "") -> bool:
        try:
            self._input_queue.put_nowait({
                "packet_id": packet_id,
                "payload": decoded_payload,
                "command_id": command_id,
                "session_id": session_id,
                "timestamp": time.time(),
            })
            return True
        except queue.Full:
            return False
            
    def add_output_callback(self, callback: Callable[[ExtractedData], None]):
        self._output_callbacks.append(callback)
        
    def get_statistics(self) -> Dict:
        return {
            **self._stats,
            "state": self._state.value,
            "queue_size": self._input_queue.qsize(),
        }
        
    def get_game_state(self, player_id: int) -> Optional[Dict]:
        if self._game_state_extractor:
            state = self._game_state_extractor.get_state(player_id)
            return state.to_dict() if state else None
        return None
        
    def _process_loop(self):
        while not self._shutdown_event.is_set():
            try:
                item = self._input_queue.get(timeout=0.5)
                results = self._extract_data(item)
                
                for result in results:
                    for callback in self._output_callbacks:
                        try:
                            callback(result)
                        except Exception as e:
                            logger.error(f"Output callback error: {e}")
                            
            except queue.Empty:
                continue
                
    def _extract_data(self, item: Dict) -> List[ExtractedData]:
        results = []
        payload = item["payload"]
        command_id = item["command_id"]
        
        # Extract game state
        if self.config.extract_game_state and payload:
            game_data = self._game_state_extractor.extract_from_packet(payload, command_id)
            if game_data:
                results.append(ExtractedData(
                    packet_id=item["packet_id"],
                    timestamp=item["timestamp"],
                    data_type="game_state",
                    data=game_data,
                    player_id=payload.get("playerId", 0),
                    city_id=payload.get("cityId", 0),
                ))
                self._stats["game_states_extracted"] += 1
                
        # Extract security parameters
        if self.config.extract_security and item.get("session_id"):
            # Would need raw packet data for security extraction
            pass
            
        self._stats["packets_processed"] += 1
        return results


_agents: Dict[str, ExtractAgent] = {}

def get_extract_agent(agent_id: str = "default",
                      config: Optional[ExtractConfig] = None) -> ExtractAgent:
    global _agents
    if agent_id not in _agents:
        if config is None:
            config = ExtractConfig(agent_id=agent_id)
        _agents[agent_id] = ExtractAgent(config)
    return _agents[agent_id]
