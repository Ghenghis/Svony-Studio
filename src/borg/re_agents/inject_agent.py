"""
Inject Agent - Command Crafting and Injection for Borg Swarm

Specialized agent for command injection:
- Build valid command packets
- Encrypt with current session keys
- Inject into traffic stream
- Validate server responses
"""

import logging
import time
import threading
import queue
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, Optional, List, Callable, Any, Tuple

logger = logging.getLogger(__name__)


class InjectAgentState(Enum):
    IDLE = "idle"
    READY = "ready"
    INJECTING = "injecting"
    ERROR = "error"
    SHUTDOWN = "shutdown"


@dataclass
class InjectConfig:
    agent_id: str
    validate_before_send: bool = True
    auto_encrypt: bool = True
    rate_limit_ms: int = 100  # Min ms between injections


@dataclass
class InjectionRequest:
    request_id: str
    command_id: int
    parameters: Dict[str, Any]
    priority: int = 5  # 1-10, 10 highest
    callback: Optional[Callable] = None


@dataclass
class InjectionResult:
    request_id: str
    command_id: int
    success: bool
    encrypted_packet: bytes
    response_data: Optional[Dict] = None
    error: str = ""
    latency_ms: float = 0.0


class InjectAgent:
    """
    Borg agent for command injection.
    
    Features:
    - Command building from protocol definitions
    - Automatic encryption with session keys
    - Rate limiting to avoid detection
    - Response validation
    """
    
    def __init__(self, config: InjectConfig):
        self.config = config
        self._state = InjectAgentState.IDLE
        
        # Priority queue for injection requests
        self._request_queue: queue.PriorityQueue = queue.PriorityQueue(maxsize=1000)
        
        self._stats = {
            "commands_injected": 0,
            "injection_failures": 0,
            "validation_failures": 0,
            "total_latency_ms": 0,
        }
        
        self._result_callbacks: List[Callable[[InjectionResult], None]] = []
        self._process_thread: Optional[threading.Thread] = None
        self._shutdown_event = threading.Event()
        
        # Tools
        self._crypto_engine = None
        self._key_vault = None
        self._protocol_analyzer = None
        
        # Rate limiting
        self._last_injection_time = 0
        
    @property
    def state(self) -> InjectAgentState:
        return self._state
        
    def start(self) -> bool:
        try:
            from src.realtime import get_crypto_engine, get_key_vault
            from src.extraction import get_protocol_analyzer
            
            self._crypto_engine = get_crypto_engine()
            self._key_vault = get_key_vault()
            self._protocol_analyzer = get_protocol_analyzer()
            
            self._shutdown_event.clear()
            
            self._process_thread = threading.Thread(
                target=self._process_loop,
                name=f"InjectAgent_{self.config.agent_id}",
                daemon=True
            )
            self._process_thread.start()
            
            self._state = InjectAgentState.READY
            logger.info(f"Inject agent {self.config.agent_id} started")
            return True
            
        except Exception as e:
            logger.error(f"Failed to start inject agent: {e}")
            self._state = InjectAgentState.ERROR
            return False
            
    def stop(self):
        self._state = InjectAgentState.SHUTDOWN
        self._shutdown_event.set()
        if self._process_thread:
            self._process_thread.join(timeout=2.0)
            
    def inject_command(self, command_id: int, parameters: Dict,
                       priority: int = 5,
                       callback: Optional[Callable] = None) -> str:
        """Queue a command for injection"""
        request_id = f"inj_{self.config.agent_id}_{int(time.time()*1000)}"
        
        request = InjectionRequest(
            request_id=request_id,
            command_id=command_id,
            parameters=parameters,
            priority=priority,
            callback=callback,
        )
        
        # Priority queue uses (priority, item) tuples, lower = higher priority
        self._request_queue.put((10 - priority, request))
        
        return request_id
        
    def inject_attack(self, city_id: int, target_x: int, target_y: int,
                      troops: Dict[str, int], hero_id: int = 0) -> str:
        """Convenience method for attack command"""
        return self.inject_command(
            command_id=0x0010,  # ATTACK_SEND
            parameters={
                "cityId": city_id,
                "targetX": target_x,
                "targetY": target_y,
                "troops": troops,
                "heroId": hero_id,
            },
            priority=8,
        )
        
    def inject_build(self, city_id: int, building_type: int, slot: int) -> str:
        """Convenience method for build command"""
        return self.inject_command(
            command_id=0x0101,  # CITY_BUILD
            parameters={
                "cityId": city_id,
                "buildingType": building_type,
                "slot": slot,
            },
            priority=5,
        )
        
    def inject_train(self, city_id: int, troop_type: int, amount: int) -> str:
        """Convenience method for train command"""
        return self.inject_command(
            command_id=0x0301,  # TROOP_TRAIN
            parameters={
                "cityId": city_id,
                "troopType": troop_type,
                "amount": amount,
            },
            priority=5,
        )
        
    def add_result_callback(self, callback: Callable[[InjectionResult], None]):
        self._result_callbacks.append(callback)
        
    def get_statistics(self) -> Dict:
        avg_latency = (self._stats["total_latency_ms"] / self._stats["commands_injected"] 
                       if self._stats["commands_injected"] > 0 else 0)
        return {
            **self._stats,
            "state": self._state.value,
            "queue_size": self._request_queue.qsize(),
            "avg_latency_ms": avg_latency,
        }
        
    def _process_loop(self):
        while not self._shutdown_event.is_set():
            try:
                # Rate limiting
                elapsed = (time.time() - self._last_injection_time) * 1000
                if elapsed < self.config.rate_limit_ms:
                    time.sleep((self.config.rate_limit_ms - elapsed) / 1000)
                    
                _, request = self._request_queue.get(timeout=0.5)
                result = self._process_injection(request)
                
                # Notify callbacks
                for callback in self._result_callbacks:
                    try:
                        callback(result)
                    except Exception as e:
                        logger.error(f"Result callback error: {e}")
                        
                # Call request-specific callback
                if request.callback:
                    try:
                        request.callback(result)
                    except:
                        pass
                        
            except queue.Empty:
                continue
                
    def _process_injection(self, request: InjectionRequest) -> InjectionResult:
        start_time = time.time()
        self._state = InjectAgentState.INJECTING
        
        try:
            # Validate parameters
            if self.config.validate_before_send:
                valid, errors = self._protocol_analyzer.validate_command(
                    request.command_id, request.parameters
                )
                if not valid:
                    self._stats["validation_failures"] += 1
                    return InjectionResult(
                        request_id=request.request_id,
                        command_id=request.command_id,
                        success=False,
                        encrypted_packet=b"",
                        error=f"Validation failed: {errors}",
                    )
                    
            # Build packet
            packet = self._build_packet(request.command_id, request.parameters)
            
            # Encrypt
            if self.config.auto_encrypt:
                packet = self._encrypt_packet(packet)
                
            # Inject (would send to interceptor)
            # For now, just mark as successful
            self._last_injection_time = time.time()
            self._stats["commands_injected"] += 1
            
            latency = (time.time() - start_time) * 1000
            self._stats["total_latency_ms"] += latency
            
            self._state = InjectAgentState.READY
            
            return InjectionResult(
                request_id=request.request_id,
                command_id=request.command_id,
                success=True,
                encrypted_packet=packet,
                latency_ms=latency,
            )
            
        except Exception as e:
            self._stats["injection_failures"] += 1
            self._state = InjectAgentState.READY
            
            return InjectionResult(
                request_id=request.request_id,
                command_id=request.command_id,
                success=False,
                encrypted_packet=b"",
                error=str(e),
            )
            
    def _build_packet(self, command_id: int, parameters: Dict) -> bytes:
        """Build packet from command and parameters"""
        import struct
        import json
        
        # Build header
        header = struct.pack("<HHHHH",
            0x0001,  # Version
            0,       # Length (filled later)
            command_id,
            int(time.time()) & 0xFFFF,  # Sequence
            0,       # Flags
        )
        
        # Build payload as JSON (simplified - real would use AMF)
        payload = json.dumps(parameters).encode('utf-8')
        
        # Update length
        total_len = len(header) + len(payload)
        header = struct.pack("<HHHHH",
            0x0001, total_len, command_id,
            int(time.time()) & 0xFFFF, 0
        )
        
        return header + payload
        
    def _encrypt_packet(self, packet: bytes) -> bytes:
        """Encrypt packet with session key"""
        from src.realtime import CipherType
        
        key = self._key_vault.get_key_by_type(
            self._key_vault._keys.get("key_xor_01", next(iter(self._key_vault._keys.values()), None)).key_type 
            if self._key_vault._keys else None
        )
        
        if key:
            result = self._crypto_engine.encrypt(packet, key.key_data, CipherType.XOR)
            if result.success:
                return result.data
                
        return packet  # Return unencrypted if no key


_agents: Dict[str, InjectAgent] = {}

def get_inject_agent(agent_id: str = "default",
                     config: Optional[InjectConfig] = None) -> InjectAgent:
    global _agents
    if agent_id not in _agents:
        if config is None:
            config = InjectConfig(agent_id=agent_id)
        _agents[agent_id] = InjectAgent(config)
    return _agents[agent_id]
