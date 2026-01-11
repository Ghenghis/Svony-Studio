"""
RTMP Codec - Real-Time Messaging Protocol
==========================================

Encode/decode RTMP messages for Flash game streaming and commands.
Used for real-time game communication, video streaming, and RPC.

Features:
- RTMP handshake handling
- Chunk stream parsing
- AMF0/AMF3 command encoding
- Message type handling
- Connection management
"""

import struct
import io
import time
import random
import hashlib
import hmac
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple, Union
from dataclasses import dataclass, field
from enum import IntEnum
from datetime import datetime

# Import our AMF codec
try:
    from .sol_codec import AMF0Type, AMF3Type
except ImportError:
    from sol_codec import AMF0Type, AMF3Type


class RTMPMessageType(IntEnum):
    """RTMP message types"""
    SET_CHUNK_SIZE = 1
    ABORT = 2
    ACK = 3
    USER_CONTROL = 4
    WINDOW_ACK_SIZE = 5
    SET_PEER_BANDWIDTH = 6
    AUDIO = 8
    VIDEO = 9
    DATA_AMF3 = 15
    SHARED_OBJECT_AMF3 = 16
    COMMAND_AMF3 = 17
    DATA_AMF0 = 18
    SHARED_OBJECT_AMF0 = 19
    COMMAND_AMF0 = 20
    AGGREGATE = 22


class UserControlType(IntEnum):
    """User control event types"""
    STREAM_BEGIN = 0
    STREAM_EOF = 1
    STREAM_DRY = 2
    SET_BUFFER_LENGTH = 3
    STREAM_IS_RECORDED = 4
    PING_REQUEST = 6
    PING_RESPONSE = 7


@dataclass
class RTMPChunk:
    """RTMP chunk"""
    chunk_stream_id: int
    timestamp: int
    message_length: int
    message_type: int
    message_stream_id: int
    data: bytes = b""
    extended_timestamp: bool = False
    
    def __repr__(self):
        try:
            msg_type = RTMPMessageType(self.message_type).name
        except ValueError:
            msg_type = f"TYPE_{self.message_type}"
        return f"RTMPChunk(csid={self.chunk_stream_id}, type={msg_type}, len={self.message_length})"


@dataclass
class RTMPMessage:
    """Complete RTMP message"""
    message_type: int
    message_stream_id: int
    timestamp: int
    data: bytes
    decoded: Any = None
    
    @property
    def type_name(self) -> str:
        try:
            return RTMPMessageType(self.message_type).name
        except ValueError:
            return f"TYPE_{self.message_type}"
    
    def __repr__(self):
        return f"RTMPMessage({self.type_name}, stream={self.message_stream_id}, len={len(self.data)})"


@dataclass
class RTMPCommand:
    """RTMP command message"""
    name: str
    transaction_id: float
    command_object: Any = None
    arguments: List[Any] = field(default_factory=list)
    
    def __repr__(self):
        return f"RTMPCommand({self.name}, txn={self.transaction_id})"


@dataclass  
class RTMPConnection:
    """RTMP connection state"""
    chunk_size: int = 128
    window_ack_size: int = 2500000
    peer_bandwidth: int = 2500000
    last_read_chunk: Dict[int, RTMPChunk] = field(default_factory=dict)
    last_write_chunk: Dict[int, RTMPChunk] = field(default_factory=dict)
    transaction_id: int = 1
    connected: bool = False
    app: str = ""
    
    def next_transaction_id(self) -> int:
        tid = self.transaction_id
        self.transaction_id += 1
        return tid


class RTMPCodec:
    """
    RTMP Protocol Codec
    
    Usage:
        codec = RTMPCodec()
        conn = RTMPConnection()
        
        # Generate handshake
        c0c1 = codec.create_handshake_c0c1()
        # Send c0c1, receive s0s1s2
        c2 = codec.create_handshake_c2(s0s1s2)
        
        # Connect command
        connect_msg = codec.encode_connect("rtmp://server/app")
        
        # Parse incoming
        messages = codec.decode_chunks(data, conn)
        for msg in messages:
            if msg.message_type == RTMPMessageType.COMMAND_AMF0:
                cmd = codec.decode_command(msg.data)
    """
    
    # RTMP handshake constants
    RTMP_VERSION = 3
    HANDSHAKE_SIZE = 1536
    
    def __init__(self):
        self._amf_string_refs: List[str] = []
        self._amf_object_refs: List[Any] = []
    
    # ==================== Handshake ====================
    
    def create_handshake_c0c1(self) -> bytes:
        """Create C0 + C1 handshake packets"""
        # C0: version byte
        c0 = bytes([self.RTMP_VERSION])
        
        # C1: timestamp (4) + zero (4) + random (1528)
        timestamp = int(time.time()) & 0xFFFFFFFF
        c1 = struct.pack('>I', timestamp)
        c1 += b'\x00\x00\x00\x00'  # Zero
        c1 += bytes([random.randint(0, 255) for _ in range(self.HANDSHAKE_SIZE - 8)])
        
        return c0 + c1
    
    def create_handshake_c2(self, s0s1s2: bytes) -> bytes:
        """Create C2 handshake response from S0S1S2"""
        # C2 should echo S1
        if len(s0s1s2) >= 1 + self.HANDSHAKE_SIZE:
            s1 = s0s1s2[1:1 + self.HANDSHAKE_SIZE]
            # Echo S1's timestamp and random data
            timestamp = struct.unpack('>I', s1[:4])[0]
            time2 = int(time.time()) & 0xFFFFFFFF
            c2 = struct.pack('>I', timestamp)
            c2 += struct.pack('>I', time2)
            c2 += s1[8:]  # Echo random data
            return c2
        return b'\x00' * self.HANDSHAKE_SIZE
    
    def validate_handshake(self, s0s1s2: bytes) -> bool:
        """Validate server handshake response"""
        if len(s0s1s2) < 1 + self.HANDSHAKE_SIZE * 2:
            return False
        
        s0 = s0s1s2[0]
        if s0 != self.RTMP_VERSION:
            return False
        
        return True
    
    # ==================== Chunk Encoding ====================
    
    def encode_chunk(self, msg: RTMPMessage, conn: RTMPConnection,
                     chunk_stream_id: int = 3) -> bytes:
        """Encode message into RTMP chunks"""
        result = io.BytesIO()
        
        # Determine chunk header format
        last_chunk = conn.last_write_chunk.get(chunk_stream_id)
        
        if last_chunk is None:
            # Type 0: Full header
            fmt = 0
        elif (last_chunk.message_stream_id == msg.message_stream_id and
              last_chunk.message_type == msg.message_type and
              last_chunk.message_length == len(msg.data)):
            # Type 3: No header (same as last)
            fmt = 3
        elif (last_chunk.message_stream_id == msg.message_stream_id and
              last_chunk.message_type == msg.message_type):
            # Type 2: New length
            fmt = 2
        else:
            # Type 1: New type/length
            fmt = 1
        
        # Extended timestamp needed?
        timestamp = msg.timestamp
        extended_ts = timestamp >= 0xFFFFFF
        ts_field = 0xFFFFFF if extended_ts else timestamp
        
        # Write chunks
        data = msg.data
        offset = 0
        first = True
        
        while offset < len(data):
            chunk_data = data[offset:offset + conn.chunk_size]
            
            if first:
                # Write header based on format
                if fmt == 0:
                    result.write(self._encode_basic_header(fmt, chunk_stream_id))
                    result.write(struct.pack('>I', ts_field)[1:])  # 3 bytes
                    result.write(struct.pack('>I', len(data))[1:])  # 3 bytes
                    result.write(struct.pack('B', msg.message_type))
                    result.write(struct.pack('<I', msg.message_stream_id))
                    if extended_ts:
                        result.write(struct.pack('>I', timestamp))
                elif fmt == 1:
                    result.write(self._encode_basic_header(fmt, chunk_stream_id))
                    result.write(struct.pack('>I', ts_field)[1:])
                    result.write(struct.pack('>I', len(data))[1:])
                    result.write(struct.pack('B', msg.message_type))
                    if extended_ts:
                        result.write(struct.pack('>I', timestamp))
                elif fmt == 2:
                    result.write(self._encode_basic_header(fmt, chunk_stream_id))
                    result.write(struct.pack('>I', ts_field)[1:])
                    if extended_ts:
                        result.write(struct.pack('>I', timestamp))
                else:
                    result.write(self._encode_basic_header(fmt, chunk_stream_id))
                first = False
            else:
                # Continuation chunks use type 3
                result.write(self._encode_basic_header(3, chunk_stream_id))
            
            result.write(chunk_data)
            offset += conn.chunk_size
        
        # Update last chunk
        conn.last_write_chunk[chunk_stream_id] = RTMPChunk(
            chunk_stream_id=chunk_stream_id,
            timestamp=timestamp,
            message_length=len(data),
            message_type=msg.message_type,
            message_stream_id=msg.message_stream_id,
        )
        
        return result.getvalue()
    
    def _encode_basic_header(self, fmt: int, csid: int) -> bytes:
        """Encode chunk basic header"""
        if csid < 64:
            return bytes([(fmt << 6) | csid])
        elif csid < 320:
            return bytes([(fmt << 6), csid - 64])
        else:
            return bytes([(fmt << 6) | 1, (csid - 64) & 0xFF, ((csid - 64) >> 8) & 0xFF])
    
    # ==================== Chunk Decoding ====================
    
    def decode_chunks(self, data: bytes, conn: RTMPConnection) -> List[RTMPMessage]:
        """Decode RTMP chunks into messages"""
        messages = []
        stream = io.BytesIO(data)
        incomplete = {}  # chunk_stream_id -> accumulated data
        
        while stream.tell() < len(data):
            try:
                chunk = self._decode_chunk_header(stream, conn)
                if chunk is None:
                    break
                
                # Read chunk data
                remaining = chunk.message_length - len(incomplete.get(chunk.chunk_stream_id, b''))
                to_read = min(remaining, conn.chunk_size)
                chunk_data = stream.read(to_read)
                
                if len(chunk_data) < to_read:
                    break
                
                # Accumulate data
                if chunk.chunk_stream_id in incomplete:
                    incomplete[chunk.chunk_stream_id] += chunk_data
                else:
                    incomplete[chunk.chunk_stream_id] = chunk_data
                
                # Check if message complete
                if len(incomplete[chunk.chunk_stream_id]) >= chunk.message_length:
                    msg_data = incomplete.pop(chunk.chunk_stream_id)[:chunk.message_length]
                    msg = RTMPMessage(
                        message_type=chunk.message_type,
                        message_stream_id=chunk.message_stream_id,
                        timestamp=chunk.timestamp,
                        data=msg_data,
                    )
                    
                    # Handle protocol messages
                    self._handle_protocol_message(msg, conn)
                    
                    messages.append(msg)
                
            except Exception as e:
                break
        
        return messages
    
    def _decode_chunk_header(self, stream: io.BytesIO, conn: RTMPConnection) -> Optional[RTMPChunk]:
        """Decode chunk header"""
        first_byte = stream.read(1)
        if not first_byte:
            return None
        
        first_byte = first_byte[0]
        fmt = (first_byte >> 6) & 0x03
        csid = first_byte & 0x3F
        
        # Extended chunk stream ID
        if csid == 0:
            csid = stream.read(1)[0] + 64
        elif csid == 1:
            b = stream.read(2)
            csid = b[0] + (b[1] << 8) + 64
        
        # Get previous chunk for this stream
        last = conn.last_read_chunk.get(csid, RTMPChunk(
            chunk_stream_id=csid, timestamp=0, message_length=0,
            message_type=0, message_stream_id=0
        ))
        
        chunk = RTMPChunk(
            chunk_stream_id=csid,
            timestamp=last.timestamp,
            message_length=last.message_length,
            message_type=last.message_type,
            message_stream_id=last.message_stream_id,
        )
        
        if fmt <= 2:
            # Read timestamp (delta or absolute)
            ts_bytes = stream.read(3)
            timestamp = (ts_bytes[0] << 16) | (ts_bytes[1] << 8) | ts_bytes[2]
            chunk.extended_timestamp = (timestamp == 0xFFFFFF)
            
            if fmt == 0:
                chunk.timestamp = timestamp
            else:
                chunk.timestamp = last.timestamp + timestamp
        
        if fmt <= 1:
            # Read message length and type
            len_bytes = stream.read(3)
            chunk.message_length = (len_bytes[0] << 16) | (len_bytes[1] << 8) | len_bytes[2]
            chunk.message_type = stream.read(1)[0]
        
        if fmt == 0:
            # Read message stream ID (little endian)
            msid_bytes = stream.read(4)
            chunk.message_stream_id = struct.unpack('<I', msid_bytes)[0]
        
        # Extended timestamp
        if chunk.extended_timestamp:
            ext_ts = struct.unpack('>I', stream.read(4))[0]
            if fmt == 0:
                chunk.timestamp = ext_ts
            else:
                chunk.timestamp = last.timestamp + ext_ts
        
        conn.last_read_chunk[csid] = chunk
        return chunk
    
    def _handle_protocol_message(self, msg: RTMPMessage, conn: RTMPConnection):
        """Handle protocol control messages"""
        if msg.message_type == RTMPMessageType.SET_CHUNK_SIZE:
            conn.chunk_size = struct.unpack('>I', msg.data)[0]
        elif msg.message_type == RTMPMessageType.WINDOW_ACK_SIZE:
            conn.window_ack_size = struct.unpack('>I', msg.data)[0]
        elif msg.message_type == RTMPMessageType.SET_PEER_BANDWIDTH:
            conn.peer_bandwidth = struct.unpack('>I', msg.data[:4])[0]
    
    # ==================== AMF Command Encoding ====================
    
    def encode_connect(self, url: str, app: str = None, 
                       flash_ver: str = "WIN 32,0,0,100",
                       swf_url: str = None,
                       tc_url: str = None) -> bytes:
        """Encode RTMP connect command"""
        if app is None:
            # Extract app from URL
            parts = url.replace("rtmp://", "").split("/")
            app = parts[1] if len(parts) > 1 else ""
        
        cmd_obj = {
            'app': app,
            'flashVer': flash_ver,
            'swfUrl': swf_url or url,
            'tcUrl': tc_url or url,
            'fpad': False,
            'capabilities': 239.0,
            'audioCodecs': 3575.0,
            'videoCodecs': 252.0,
            'videoFunction': 1.0,
            'objectEncoding': 0.0,
        }
        
        return self.encode_command('connect', 1, cmd_obj)
    
    def encode_command(self, name: str, transaction_id: float,
                       command_object: Any = None,
                       *args) -> bytes:
        """Encode AMF0 command"""
        stream = io.BytesIO()
        
        # Command name
        self._write_amf0_string(stream, name)
        
        # Transaction ID
        self._write_amf0_number(stream, transaction_id)
        
        # Command object
        if command_object is None:
            stream.write(bytes([AMF0Type.NULL]))
        else:
            self._write_amf0_value(stream, command_object)
        
        # Additional arguments
        for arg in args:
            self._write_amf0_value(stream, arg)
        
        return stream.getvalue()
    
    def encode_call(self, method: str, transaction_id: float, *args) -> bytes:
        """Encode AMF0 call (RPC)"""
        return self.encode_command(method, transaction_id, None, *args)
    
    def encode_create_stream(self, transaction_id: float) -> bytes:
        """Encode createStream command"""
        return self.encode_command('createStream', transaction_id, None)
    
    def encode_play(self, stream_name: str, transaction_id: float = 0,
                    start: float = -2, duration: float = -1,
                    reset: bool = True) -> bytes:
        """Encode play command"""
        return self.encode_command('play', transaction_id, None,
                                   stream_name, start, duration, reset)
    
    def encode_publish(self, stream_name: str, publish_type: str = "live",
                       transaction_id: float = 0) -> bytes:
        """Encode publish command"""
        return self.encode_command('publish', transaction_id, None,
                                   stream_name, publish_type)
    
    # ==================== AMF Command Decoding ====================
    
    def decode_command(self, data: bytes) -> RTMPCommand:
        """Decode AMF0 command"""
        self._amf_string_refs = []
        self._amf_object_refs = []
        stream = io.BytesIO(data)
        
        name = self._read_amf0_value(stream)
        transaction_id = self._read_amf0_value(stream)
        command_object = self._read_amf0_value(stream)
        
        arguments = []
        while stream.tell() < len(data):
            try:
                arguments.append(self._read_amf0_value(stream))
            except:
                break
        
        return RTMPCommand(
            name=str(name),
            transaction_id=float(transaction_id) if transaction_id else 0,
            command_object=command_object,
            arguments=arguments,
        )
    
    # ==================== AMF0 Encoding ====================
    
    def _write_amf0_value(self, stream: io.BytesIO, value: Any):
        """Write AMF0 value"""
        if value is None:
            stream.write(bytes([AMF0Type.NULL]))
        elif isinstance(value, bool):
            stream.write(bytes([AMF0Type.BOOLEAN, 1 if value else 0]))
        elif isinstance(value, (int, float)):
            self._write_amf0_number(stream, value)
        elif isinstance(value, str):
            self._write_amf0_string(stream, value)
        elif isinstance(value, list):
            stream.write(bytes([AMF0Type.STRICT_ARRAY]))
            stream.write(struct.pack('>I', len(value)))
            for item in value:
                self._write_amf0_value(stream, item)
        elif isinstance(value, dict):
            stream.write(bytes([AMF0Type.OBJECT]))
            for k, v in value.items():
                key_bytes = k.encode('utf-8')
                stream.write(struct.pack('>H', len(key_bytes)))
                stream.write(key_bytes)
                self._write_amf0_value(stream, v)
            stream.write(b'\x00\x00')
            stream.write(bytes([AMF0Type.OBJECT_END]))
    
    def _write_amf0_number(self, stream: io.BytesIO, value: float):
        """Write AMF0 number"""
        stream.write(bytes([AMF0Type.NUMBER]))
        stream.write(struct.pack('>d', float(value)))
    
    def _write_amf0_string(self, stream: io.BytesIO, value: str):
        """Write AMF0 string"""
        data = value.encode('utf-8')
        if len(data) > 65535:
            stream.write(bytes([AMF0Type.LONG_STRING]))
            stream.write(struct.pack('>I', len(data)))
        else:
            stream.write(bytes([AMF0Type.STRING]))
            stream.write(struct.pack('>H', len(data)))
        stream.write(data)
    
    # ==================== AMF0 Decoding ====================
    
    def _read_amf0_value(self, stream: io.BytesIO) -> Any:
        """Read AMF0 value"""
        type_marker = stream.read(1)[0]
        
        if type_marker == AMF0Type.NUMBER:
            return struct.unpack('>d', stream.read(8))[0]
        elif type_marker == AMF0Type.BOOLEAN:
            return stream.read(1)[0] != 0
        elif type_marker == AMF0Type.STRING:
            length = struct.unpack('>H', stream.read(2))[0]
            return stream.read(length).decode('utf-8')
        elif type_marker == AMF0Type.OBJECT:
            return self._read_amf0_object(stream)
        elif type_marker == AMF0Type.NULL:
            return None
        elif type_marker == AMF0Type.UNDEFINED:
            return None
        elif type_marker == AMF0Type.REFERENCE:
            ref = struct.unpack('>H', stream.read(2))[0]
            return self._amf_object_refs[ref] if ref < len(self._amf_object_refs) else None
        elif type_marker == AMF0Type.ECMA_ARRAY:
            stream.read(4)
            return self._read_amf0_object(stream)
        elif type_marker == AMF0Type.STRICT_ARRAY:
            count = struct.unpack('>I', stream.read(4))[0]
            return [self._read_amf0_value(stream) for _ in range(count)]
        elif type_marker == AMF0Type.DATE:
            timestamp = struct.unpack('>d', stream.read(8))[0]
            stream.read(2)
            return timestamp
        elif type_marker == AMF0Type.LONG_STRING:
            length = struct.unpack('>I', stream.read(4))[0]
            return stream.read(length).decode('utf-8')
        elif type_marker == AMF0Type.TYPED_OBJECT:
            class_len = struct.unpack('>H', stream.read(2))[0]
            class_name = stream.read(class_len).decode('utf-8')
            obj = self._read_amf0_object(stream)
            obj['__class__'] = class_name
            return obj
        
        return None
    
    def _read_amf0_object(self, stream: io.BytesIO) -> Dict:
        """Read AMF0 object"""
        obj = {}
        self._amf_object_refs.append(obj)
        
        while True:
            key_len = struct.unpack('>H', stream.read(2))[0]
            if key_len == 0:
                marker = stream.read(1)[0]
                if marker == AMF0Type.OBJECT_END:
                    break
                stream.seek(-1, 1)
            key = stream.read(key_len).decode('utf-8')
            obj[key] = self._read_amf0_value(stream)
        
        return obj
    
    # ==================== Protocol Messages ====================
    
    def encode_set_chunk_size(self, size: int) -> bytes:
        """Encode SetChunkSize message"""
        return struct.pack('>I', size)
    
    def encode_window_ack_size(self, size: int) -> bytes:
        """Encode WindowAckSize message"""
        return struct.pack('>I', size)
    
    def encode_user_control(self, event_type: int, *data) -> bytes:
        """Encode UserControl message"""
        result = struct.pack('>H', event_type)
        for d in data:
            result += struct.pack('>I', d)
        return result


def test_rtmp_codec():
    """Test RTMP codec"""
    print("=" * 60)
    print("RTMP CODEC TEST")
    print("=" * 60)
    
    codec = RTMPCodec()
    conn = RTMPConnection()
    
    # Test handshake
    print("\n[+] Testing handshake:")
    c0c1 = codec.create_handshake_c0c1()
    print(f"    C0C1 length: {len(c0c1)} bytes (expected: {1 + codec.HANDSHAKE_SIZE})")
    
    # Test connect command
    print("\n[+] Testing connect command:")
    connect_data = codec.encode_connect("rtmp://na1.evony.com/evony", "evony")
    print(f"    Connect data: {len(connect_data)} bytes")
    print(f"    First 50 bytes: {connect_data[:50].hex()}")
    
    # Decode it back
    cmd = codec.decode_command(connect_data)
    print(f"    Decoded: {cmd.name}, txn={cmd.transaction_id}")
    print(f"    Command object keys: {list(cmd.command_object.keys()) if cmd.command_object else 'None'}")
    
    # Test call encoding
    print("\n[+] Testing RPC call:")
    call_data = codec.encode_call("troop.produceTroop", 5, 
                                   {"castleId": 12345, "troopType": 1, "num": 1000})
    print(f"    Call data: {len(call_data)} bytes")
    
    call_cmd = codec.decode_command(call_data)
    print(f"    Decoded: {call_cmd.name}")
    
    # Test message encoding
    print("\n[+] Testing chunk encoding:")
    msg = RTMPMessage(
        message_type=RTMPMessageType.COMMAND_AMF0,
        message_stream_id=0,
        timestamp=0,
        data=connect_data,
    )
    chunks = codec.encode_chunk(msg, conn)
    print(f"    Chunk data: {len(chunks)} bytes")
    
    print("\n[+] RTMP Codec ready for game communication")


if __name__ == "__main__":
    test_rtmp_codec()
