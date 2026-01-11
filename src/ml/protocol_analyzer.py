"""
ML-Powered Protocol Analyzer for Evony Network Traffic

Analyzes and classifies:
- AMF message structures
- Command IDs and patterns
- Request/Response correlations
- Protocol state machines
- Encryption detection
"""

import re
import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Optional, Set, Tuple, Any, Callable
from collections import defaultdict, Counter
import struct
import hashlib

logger = logging.getLogger(__name__)


class MessageType(Enum):
    """Types of protocol messages"""
    LOGIN = "login"
    HEARTBEAT = "heartbeat"
    COMMAND = "command"
    RESPONSE = "response"
    EVENT = "event"
    CHAT = "chat"
    BATTLE = "battle"
    RESOURCE = "resource"
    ALLIANCE = "alliance"
    SYSTEM = "system"
    UNKNOWN = "unknown"


class EncryptionType(Enum):
    """Detected encryption types"""
    NONE = "none"
    XOR = "xor"
    AES = "aes"
    CUSTOM = "custom"
    UNKNOWN = "unknown"


@dataclass
class ProtocolField:
    """A field in a protocol message"""
    name: str
    field_type: str  # "int", "string", "object", "array", "bytes"
    offset: int
    size: int
    value: Any = None
    is_encrypted: bool = False


@dataclass
class ProtocolMessage:
    """Represents a parsed protocol message"""
    raw_data: bytes
    message_type: MessageType
    command_id: int
    fields: List[ProtocolField] = field(default_factory=list)
    timestamp: float = 0.0
    direction: str = "unknown"  # "client_to_server" or "server_to_client"
    encryption: EncryptionType = EncryptionType.NONE
    confidence: float = 0.8
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def size(self) -> int:
        return len(self.raw_data)
    
    @property
    def data_hash(self) -> str:
        return hashlib.md5(self.raw_data).hexdigest()[:8]


@dataclass
class CommandPattern:
    """Pattern for a command type"""
    command_id: int
    name: str
    message_type: MessageType
    typical_size_range: Tuple[int, int]
    field_patterns: List[Dict[str, Any]]
    frequency: int = 0
    last_seen: float = 0.0


@dataclass
class ProtocolSession:
    """A captured protocol session"""
    messages: List[ProtocolMessage]
    start_time: float
    end_time: float
    client_ip: str = ""
    server_ip: str = ""
    
    @property
    def duration(self) -> float:
        return self.end_time - self.start_time
    
    @property
    def message_count(self) -> int:
        return len(self.messages)


@dataclass 
class AnalysisReport:
    """Protocol analysis report"""
    total_messages: int
    unique_commands: int
    message_types: Dict[MessageType, int]
    command_patterns: List[CommandPattern]
    encryption_detected: EncryptionType
    anomalies: List[str]
    recommendations: List[str]
    state_machine: Dict[str, List[str]]


class ProtocolAnalyzer:
    """
    ML-powered analyzer for game protocol traffic.
    
    Capabilities:
    - Command ID classification
    - Message structure inference
    - Encryption detection
    - State machine extraction
    - Anomaly detection
    """
    
    # Known Evony command ID ranges
    COMMAND_RANGES = {
        MessageType.LOGIN: (10000, 10999),
        MessageType.HEARTBEAT: (11000, 11999),
        MessageType.COMMAND: (30000, 39999),
        MessageType.RESPONSE: (40000, 49999),
        MessageType.EVENT: (50000, 59999),
        MessageType.CHAT: (60000, 60999),
        MessageType.BATTLE: (31000, 31999),
        MessageType.RESOURCE: (32000, 32999),
        MessageType.ALLIANCE: (33000, 33999),
        MessageType.SYSTEM: (90000, 99999),
    }
    
    # Known command patterns
    KNOWN_COMMANDS = {
        10001: ("login", MessageType.LOGIN),
        10002: ("logout", MessageType.LOGIN),
        10003: ("create_account", MessageType.LOGIN),
        11001: ("heartbeat", MessageType.HEARTBEAT),
        11002: ("ping", MessageType.HEARTBEAT),
        30101: ("attack", MessageType.BATTLE),
        30102: ("scout", MessageType.BATTLE),
        30103: ("reinforce", MessageType.BATTLE),
        30201: ("build", MessageType.COMMAND),
        30202: ("upgrade", MessageType.COMMAND),
        30203: ("research", MessageType.COMMAND),
        30301: ("train_troops", MessageType.COMMAND),
        30302: ("dismiss_troops", MessageType.COMMAND),
        32001: ("collect_resource", MessageType.RESOURCE),
        32002: ("use_item", MessageType.RESOURCE),
        33001: ("join_alliance", MessageType.ALLIANCE),
        33002: ("leave_alliance", MessageType.ALLIANCE),
        60001: ("send_chat", MessageType.CHAT),
        60002: ("receive_chat", MessageType.CHAT),
    }
    
    # AMF markers
    AMF_MARKERS = {
        0x00: "number",
        0x01: "boolean",
        0x02: "string",
        0x03: "object",
        0x05: "null",
        0x06: "undefined",
        0x08: "ecma_array",
        0x09: "object_end",
        0x0a: "strict_array",
        0x0b: "date",
        0x0c: "long_string",
    }
    
    def __init__(self):
        self.learned_patterns: Dict[int, CommandPattern] = {}
        self.message_history: List[ProtocolMessage] = []
        self.state_transitions: Dict[str, Counter] = defaultdict(Counter)
        self._encryption_samples: List[bytes] = []
        
    def analyze_message(self, data: bytes, direction: str = "unknown",
                        timestamp: float = 0.0) -> ProtocolMessage:
        """
        Analyze a single protocol message.
        
        Args:
            data: Raw message bytes
            direction: Message direction
            timestamp: Message timestamp
            
        Returns:
            Parsed ProtocolMessage
        """
        # Detect encryption
        encryption = self._detect_encryption(data)
        
        # Extract command ID
        command_id = self._extract_command_id(data)
        
        # Classify message type
        message_type = self._classify_message(command_id, data)
        
        # Parse fields
        fields = self._parse_fields(data, encryption)
        
        # Calculate confidence
        confidence = self._calculate_confidence(command_id, message_type, fields)
        
        message = ProtocolMessage(
            raw_data=data,
            message_type=message_type,
            command_id=command_id,
            fields=fields,
            timestamp=timestamp,
            direction=direction,
            encryption=encryption,
            confidence=confidence,
        )
        
        # Update learned patterns
        self._update_patterns(message)
        self.message_history.append(message)
        
        return message
    
    def analyze_session(self, messages: List[bytes], 
                        timestamps: Optional[List[float]] = None) -> AnalysisReport:
        """
        Analyze a complete protocol session.
        
        Args:
            messages: List of raw message bytes
            timestamps: Optional timestamps for each message
            
        Returns:
            AnalysisReport with findings
        """
        if timestamps is None:
            timestamps = [float(i) for i in range(len(messages))]
            
        parsed = []
        for i, (data, ts) in enumerate(zip(messages, timestamps)):
            direction = "client_to_server" if i % 2 == 0 else "server_to_client"
            msg = self.analyze_message(data, direction, ts)
            parsed.append(msg)
            
        # Aggregate statistics
        type_counts = Counter(m.message_type for m in parsed)
        unique_cmds = len(set(m.command_id for m in parsed))
        
        # Detect overall encryption
        encryptions = [m.encryption for m in parsed if m.encryption != EncryptionType.NONE]
        overall_encryption = encryptions[0] if encryptions else EncryptionType.NONE
        
        # Extract state machine
        state_machine = self._extract_state_machine(parsed)
        
        # Find anomalies
        anomalies = self._find_anomalies(parsed)
        
        # Generate recommendations
        recommendations = self._generate_recommendations(parsed, anomalies)
        
        return AnalysisReport(
            total_messages=len(parsed),
            unique_commands=unique_cmds,
            message_types=dict(type_counts),
            command_patterns=list(self.learned_patterns.values()),
            encryption_detected=overall_encryption,
            anomalies=anomalies,
            recommendations=recommendations,
            state_machine=state_machine,
        )
    
    def _detect_encryption(self, data: bytes) -> EncryptionType:
        """Detect encryption type used in message"""
        if len(data) < 4:
            return EncryptionType.UNKNOWN
            
        # Check for AMF header (unencrypted)
        if data[:2] in (b'\x00\x00', b'\x00\x03'):
            return EncryptionType.NONE
            
        # Calculate entropy
        entropy = self._calculate_entropy(data)
        
        # High entropy suggests encryption
        if entropy > 7.5:
            # Check for XOR patterns
            if self._detect_xor_pattern(data):
                return EncryptionType.XOR
            # Check for AES block patterns
            if len(data) % 16 == 0 and entropy > 7.8:
                return EncryptionType.AES
            return EncryptionType.CUSTOM
            
        # Medium entropy might be partial encryption
        if entropy > 6.0:
            return EncryptionType.CUSTOM
            
        return EncryptionType.NONE
    
    def _calculate_entropy(self, data: bytes) -> float:
        """Calculate Shannon entropy of data"""
        if not data:
            return 0.0
            
        freq = Counter(data)
        length = len(data)
        
        import math
        return -sum((count/length) * math.log2(count/length) 
                   for count in freq.values())
    
    def _detect_xor_pattern(self, data: bytes) -> bool:
        """Detect XOR encryption pattern"""
        if len(data) < 16:
            return False
            
        # Check for repeating patterns at common key lengths
        for key_len in [1, 2, 4, 8, 16]:
            if self._check_xor_key_length(data, key_len):
                return True
        return False
    
    def _check_xor_key_length(self, data: bytes, key_len: int) -> bool:
        """Check if data might be XOR'd with key of given length"""
        if len(data) < key_len * 4:
            return False
            
        # XOR consecutive blocks and check for low entropy result
        blocks = [data[i:i+key_len] for i in range(0, len(data) - key_len, key_len)]
        if len(blocks) < 2:
            return False
            
        xored = bytes(a ^ b for a, b in zip(blocks[0], blocks[1]))
        return self._calculate_entropy(xored) < 4.0
    
    def _extract_command_id(self, data: bytes) -> int:
        """Extract command ID from message"""
        if len(data) < 4:
            return 0
            
        # Try different extraction methods
        
        # Method 1: First 4 bytes as big-endian int
        try:
            cmd = struct.unpack('>I', data[:4])[0]
            if 10000 <= cmd <= 99999:
                return cmd
        except:
            pass
            
        # Method 2: Bytes 2-5 (skip header)
        try:
            if len(data) >= 6:
                cmd = struct.unpack('>I', data[2:6])[0]
                if 10000 <= cmd <= 99999:
                    return cmd
        except:
            pass
            
        # Method 3: Look for command ID pattern in data
        for i in range(min(20, len(data) - 3)):
            try:
                cmd = struct.unpack('>I', data[i:i+4])[0]
                if 10000 <= cmd <= 99999:
                    return cmd
            except:
                continue
                
        return 0
    
    def _classify_message(self, command_id: int, data: bytes) -> MessageType:
        """Classify message type based on command ID and content"""
        # Check known commands first
        if command_id in self.KNOWN_COMMANDS:
            return self.KNOWN_COMMANDS[command_id][1]
            
        # Check command ranges
        for msg_type, (low, high) in self.COMMAND_RANGES.items():
            if low <= command_id <= high:
                return msg_type
                
        # Fallback to content-based classification
        return self._classify_by_content(data)
    
    def _classify_by_content(self, data: bytes) -> MessageType:
        """Classify message by content patterns"""
        # Check for chat message patterns
        if b'chat' in data.lower() or b'message' in data.lower():
            return MessageType.CHAT
            
        # Check for battle patterns
        if any(p in data.lower() for p in [b'attack', b'defend', b'troop', b'army']):
            return MessageType.BATTLE
            
        # Check for resource patterns
        if any(p in data.lower() for p in [b'gold', b'food', b'wood', b'stone', b'iron']):
            return MessageType.RESOURCE
            
        return MessageType.UNKNOWN
    
    def _parse_fields(self, data: bytes, 
                      encryption: EncryptionType) -> List[ProtocolField]:
        """Parse message fields"""
        fields = []
        
        if encryption != EncryptionType.NONE:
            # Can't parse encrypted data
            fields.append(ProtocolField(
                name="encrypted_payload",
                field_type="bytes",
                offset=0,
                size=len(data),
                is_encrypted=True
            ))
            return fields
            
        # Try AMF parsing
        fields = self._parse_amf_fields(data)
        if fields:
            return fields
            
        # Fallback to basic field detection
        return self._detect_basic_fields(data)
    
    def _parse_amf_fields(self, data: bytes) -> List[ProtocolField]:
        """Parse AMF-formatted fields"""
        fields = []
        offset = 0
        
        try:
            while offset < len(data):
                if offset + 1 >= len(data):
                    break
                    
                marker = data[offset]
                
                if marker not in self.AMF_MARKERS:
                    break
                    
                field_type = self.AMF_MARKERS[marker]
                field_start = offset
                
                if field_type == "number":
                    if offset + 9 <= len(data):
                        value = struct.unpack('>d', data[offset+1:offset+9])[0]
                        fields.append(ProtocolField(
                            name=f"number_{len(fields)}",
                            field_type="number",
                            offset=field_start,
                            size=9,
                            value=value
                        ))
                        offset += 9
                    else:
                        break
                        
                elif field_type == "boolean":
                    if offset + 2 <= len(data):
                        value = data[offset + 1] != 0
                        fields.append(ProtocolField(
                            name=f"bool_{len(fields)}",
                            field_type="boolean",
                            offset=field_start,
                            size=2,
                            value=value
                        ))
                        offset += 2
                    else:
                        break
                        
                elif field_type == "string":
                    if offset + 3 <= len(data):
                        str_len = struct.unpack('>H', data[offset+1:offset+3])[0]
                        if offset + 3 + str_len <= len(data):
                            value = data[offset+3:offset+3+str_len].decode('utf-8', errors='ignore')
                            fields.append(ProtocolField(
                                name=f"string_{len(fields)}",
                                field_type="string",
                                offset=field_start,
                                size=3 + str_len,
                                value=value
                            ))
                            offset += 3 + str_len
                        else:
                            break
                    else:
                        break
                        
                elif field_type in ("null", "undefined"):
                    fields.append(ProtocolField(
                        name=f"null_{len(fields)}",
                        field_type=field_type,
                        offset=field_start,
                        size=1,
                        value=None
                    ))
                    offset += 1
                    
                else:
                    # Skip unknown types
                    offset += 1
                    
        except Exception as e:
            logger.debug(f"AMF parsing error: {e}")
            
        return fields
    
    def _detect_basic_fields(self, data: bytes) -> List[ProtocolField]:
        """Detect basic fields in binary data"""
        fields = []
        
        # Look for null-terminated strings
        string_matches = list(re.finditer(rb'[\x20-\x7e]{4,}\x00', data))
        for match in string_matches:
            fields.append(ProtocolField(
                name=f"string_{len(fields)}",
                field_type="string",
                offset=match.start(),
                size=match.end() - match.start(),
                value=match.group()[:-1].decode('utf-8', errors='ignore')
            ))
            
        return fields
    
    def _calculate_confidence(self, command_id: int, 
                              message_type: MessageType,
                              fields: List[ProtocolField]) -> float:
        """Calculate confidence in classification"""
        confidence = 0.5
        
        # Known command boost
        if command_id in self.KNOWN_COMMANDS:
            confidence += 0.3
            
        # Valid command range boost
        for _, (low, high) in self.COMMAND_RANGES.items():
            if low <= command_id <= high:
                confidence += 0.1
                break
                
        # Fields parsed boost
        if fields:
            confidence += min(0.1, len(fields) * 0.02)
            
        return min(1.0, confidence)
    
    def _update_patterns(self, message: ProtocolMessage) -> None:
        """Update learned patterns with new message"""
        cmd_id = message.command_id
        
        if cmd_id not in self.learned_patterns:
            name = self.KNOWN_COMMANDS.get(cmd_id, (f"cmd_{cmd_id}", MessageType.UNKNOWN))[0]
            self.learned_patterns[cmd_id] = CommandPattern(
                command_id=cmd_id,
                name=name,
                message_type=message.message_type,
                typical_size_range=(message.size, message.size),
                field_patterns=[],
                frequency=0,
            )
            
        pattern = self.learned_patterns[cmd_id]
        pattern.frequency += 1
        pattern.last_seen = message.timestamp
        
        # Update size range
        low, high = pattern.typical_size_range
        pattern.typical_size_range = (min(low, message.size), max(high, message.size))
        
    def _extract_state_machine(self, 
                               messages: List[ProtocolMessage]) -> Dict[str, List[str]]:
        """Extract protocol state machine from message sequence"""
        transitions = defaultdict(set)
        
        prev_type = None
        for msg in messages:
            if prev_type is not None:
                key = f"{prev_type.value}"
                transitions[key].add(msg.message_type.value)
            prev_type = msg.message_type
            
        return {k: list(v) for k, v in transitions.items()}
    
    def _find_anomalies(self, messages: List[ProtocolMessage]) -> List[str]:
        """Find anomalies in message sequence"""
        anomalies = []
        
        # Check for unusual encryption
        encrypted = [m for m in messages if m.encryption != EncryptionType.NONE]
        unencrypted = [m for m in messages if m.encryption == EncryptionType.NONE]
        
        if encrypted and unencrypted:
            anomalies.append("Mixed encryption: some messages encrypted, some not")
            
        # Check for unknown commands
        unknown = [m for m in messages if m.message_type == MessageType.UNKNOWN]
        if len(unknown) > len(messages) * 0.3:
            anomalies.append(f"High percentage of unknown commands: {len(unknown)}/{len(messages)}")
            
        # Check for unusual message sizes
        sizes = [m.size for m in messages]
        if sizes:
            avg_size = sum(sizes) / len(sizes)
            large = [s for s in sizes if s > avg_size * 5]
            if large:
                anomalies.append(f"{len(large)} unusually large messages detected")
                
        # Check for low confidence classifications
        low_conf = [m for m in messages if m.confidence < 0.5]
        if len(low_conf) > len(messages) * 0.2:
            anomalies.append(f"Many low-confidence classifications: {len(low_conf)}")
            
        return anomalies
    
    def _generate_recommendations(self, messages: List[ProtocolMessage],
                                   anomalies: List[str]) -> List[str]:
        """Generate recommendations based on analysis"""
        recommendations = []
        
        # Encryption recommendations
        encryptions = set(m.encryption for m in messages)
        if EncryptionType.NONE in encryptions:
            recommendations.append("Consider encrypting all protocol messages")
        if EncryptionType.XOR in encryptions:
            recommendations.append("XOR encryption detected - consider stronger encryption")
            
        # Command coverage
        known_count = sum(1 for m in messages if m.command_id in self.KNOWN_COMMANDS)
        if known_count < len(messages) * 0.5:
            recommendations.append("Many unknown commands - consider expanding command database")
            
        # Based on anomalies
        if any("mixed encryption" in a.lower() for a in anomalies):
            recommendations.append("Standardize encryption across all messages")
            
        return recommendations
    
    def get_command_info(self, command_id: int) -> Optional[Dict[str, Any]]:
        """Get information about a specific command"""
        if command_id in self.KNOWN_COMMANDS:
            name, msg_type = self.KNOWN_COMMANDS[command_id]
            return {
                "command_id": command_id,
                "name": name,
                "type": msg_type.value,
                "known": True,
            }
            
        if command_id in self.learned_patterns:
            pattern = self.learned_patterns[command_id]
            return {
                "command_id": command_id,
                "name": pattern.name,
                "type": pattern.message_type.value,
                "known": False,
                "frequency": pattern.frequency,
                "size_range": pattern.typical_size_range,
            }
            
        return None
    
    def export_patterns(self) -> Dict[str, Any]:
        """Export learned patterns"""
        return {
            "known_commands": {
                str(k): {"name": v[0], "type": v[1].value}
                for k, v in self.KNOWN_COMMANDS.items()
            },
            "learned_patterns": {
                str(k): {
                    "name": v.name,
                    "type": v.message_type.value,
                    "frequency": v.frequency,
                    "size_range": v.typical_size_range,
                }
                for k, v in self.learned_patterns.items()
            },
            "total_messages_analyzed": len(self.message_history),
        }
    
    def clear_history(self) -> None:
        """Clear message history"""
        self.message_history.clear()
        self.learned_patterns.clear()
        self.state_transitions.clear()
        
    def get_statistics(self) -> Dict[str, Any]:
        """Get analyzer statistics"""
        return {
            "known_commands": len(self.KNOWN_COMMANDS),
            "learned_patterns": len(self.learned_patterns),
            "messages_analyzed": len(self.message_history),
            "command_ranges": len(self.COMMAND_RANGES),
        }


# Singleton
_analyzer: Optional[ProtocolAnalyzer] = None

def get_protocol_analyzer() -> ProtocolAnalyzer:
    """Get singleton protocol analyzer instance"""
    global _analyzer
    if _analyzer is None:
        _analyzer = ProtocolAnalyzer()
    return _analyzer
