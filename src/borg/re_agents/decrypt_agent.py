"""
Decrypt Agent - Real-Time Decryption for Borg Swarm

Specialized agent for packet decryption:
- Pull keys from shared Key Vault
- Decrypt incoming packets in real-time
- Detect key rotation events
- Report new keys to vault
"""

import logging
import time
import threading
import queue
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Optional, List, Callable, Any

logger = logging.getLogger(__name__)


class DecryptAgentState(Enum):
    IDLE = "idle"
    DECRYPTING = "decrypting"
    ERROR = "error"
    SHUTDOWN = "shutdown"


@dataclass
class DecryptConfig:
    agent_id: str
    auto_detect_cipher: bool = True
    try_all_ciphers: bool = False
    report_new_keys: bool = True


@dataclass 
class DecryptedPacket:
    original_packet_id: str
    timestamp: float
    direction: str
    encrypted_data: bytes
    decrypted_data: bytes
    cipher_used: str
    key_id: str
    success: bool
    error: str = ""


class DecryptAgent:
    """
    Borg agent for real-time packet decryption.
    
    Features:
    - Automatic cipher detection
    - Key vault integration
    - Key rotation detection
    - Failed decryption handling
    """
    
    def __init__(self, config: DecryptConfig):
        self.config = config
        self._state = DecryptAgentState.IDLE
        
        # Processing queue
        self._input_queue: queue.Queue = queue.Queue(maxsize=5000)
        self._output_queue: queue.Queue = queue.Queue(maxsize=5000)
        
        # Stats
        self._stats = {
            "packets_decrypted": 0,
            "decrypt_failures": 0,
            "keys_detected": 0,
            "rotations_detected": 0,
        }
        
        # Callbacks
        self._output_callbacks: List[Callable[[DecryptedPacket], None]] = []
        
        # Threading
        self._process_thread: Optional[threading.Thread] = None
        self._shutdown_event = threading.Event()
        
        # Crypto engine and key vault references
        self._crypto_engine = None
        self._key_vault = None
        
    @property
    def state(self) -> DecryptAgentState:
        return self._state
        
    def start(self) -> bool:
        """Start the decrypt agent"""
        try:
            from src.realtime import get_crypto_engine, get_key_vault
            
            self._crypto_engine = get_crypto_engine()
            self._key_vault = get_key_vault()
            
            self._shutdown_event.clear()
            
            self._process_thread = threading.Thread(
                target=self._process_loop,
                name=f"DecryptAgent_{self.config.agent_id}",
                daemon=True
            )
            self._process_thread.start()
            
            self._state = DecryptAgentState.DECRYPTING
            logger.info(f"Decrypt agent {self.config.agent_id} started")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start decrypt agent: {e}")
            self._state = DecryptAgentState.ERROR
            return False
            
    def stop(self):
        """Stop the decrypt agent"""
        self._state = DecryptAgentState.SHUTDOWN
        self._shutdown_event.set()
        if self._process_thread:
            self._process_thread.join(timeout=2.0)
            
    def submit_packet(self, packet_data: bytes, packet_id: str,
                      direction: str = "s2c") -> bool:
        """Submit packet for decryption"""
        try:
            self._input_queue.put_nowait({
                "packet_id": packet_id,
                "data": packet_data,
                "direction": direction,
                "timestamp": time.time(),
            })
            return True
        except queue.Full:
            return False
            
    def add_output_callback(self, callback: Callable[[DecryptedPacket], None]):
        """Add callback for decrypted packets"""
        self._output_callbacks.append(callback)
        
    def get_statistics(self) -> Dict:
        return {
            **self._stats,
            "state": self._state.value,
            "input_queue": self._input_queue.qsize(),
            "output_queue": self._output_queue.qsize(),
        }
        
    def _process_loop(self):
        """Process packets for decryption"""
        while not self._shutdown_event.is_set():
            try:
                item = self._input_queue.get(timeout=0.5)
                result = self._decrypt_packet(item)
                
                for callback in self._output_callbacks:
                    try:
                        callback(result)
                    except Exception as e:
                        logger.error(f"Output callback error: {e}")
                        
            except queue.Empty:
                continue
                
    def _decrypt_packet(self, item: Dict) -> DecryptedPacket:
        """Decrypt a single packet"""
        packet_data = item["data"]
        
        # Auto-select key from vault
        key = self._key_vault.auto_select_key(packet_data)
        
        if not key:
            return DecryptedPacket(
                original_packet_id=item["packet_id"],
                timestamp=item["timestamp"],
                direction=item["direction"],
                encrypted_data=packet_data,
                decrypted_data=b"",
                cipher_used="none",
                key_id="",
                success=False,
                error="No suitable key found",
            )
            
        # Try decryption
        from src.realtime import CipherType
        
        cipher_map = {
            "xor": CipherType.XOR,
            "aes_256": CipherType.AES_256_CBC,
            "blowfish": CipherType.BLOWFISH_CBC,
        }
        
        cipher_type = cipher_map.get(key.key_type.value, CipherType.XOR)
        result = self._crypto_engine.decrypt(packet_data, key.key_data, cipher_type, key.iv)
        
        if result.success:
            self._stats["packets_decrypted"] += 1
            key.mark_used()
        else:
            self._stats["decrypt_failures"] += 1
            
        return DecryptedPacket(
            original_packet_id=item["packet_id"],
            timestamp=item["timestamp"],
            direction=item["direction"],
            encrypted_data=packet_data,
            decrypted_data=result.data if result.success else b"",
            cipher_used=cipher_type.value,
            key_id=key.key_id,
            success=result.success,
            error=result.error if hasattr(result, 'error') else "",
        )


_agents: Dict[str, DecryptAgent] = {}

def get_decrypt_agent(agent_id: str = "default",
                      config: Optional[DecryptConfig] = None) -> DecryptAgent:
    global _agents
    if agent_id not in _agents:
        if config is None:
            config = DecryptConfig(agent_id=agent_id)
        _agents[agent_id] = DecryptAgent(config)
    return _agents[agent_id]
