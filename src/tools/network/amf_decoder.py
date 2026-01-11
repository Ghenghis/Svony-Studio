"""
Svony Studio - AMF Decoder
Decode and encode Action Message Format (AMF0/AMF3) data
Used for Evony game protocol analysis
"""
import struct
from typing import Any, Dict, List, Tuple, Optional, Union
from dataclasses import dataclass
from enum import IntEnum
import io


class AMF0Type(IntEnum):
    """AMF0 data type markers"""
    NUMBER = 0x00
    BOOLEAN = 0x01
    STRING = 0x02
    OBJECT = 0x03
    MOVIECLIP = 0x04  # Reserved
    NULL = 0x05
    UNDEFINED = 0x06
    REFERENCE = 0x07
    ECMA_ARRAY = 0x08
    OBJECT_END = 0x09
    STRICT_ARRAY = 0x0A
    DATE = 0x0B
    LONG_STRING = 0x0C
    UNSUPPORTED = 0x0D
    RECORDSET = 0x0E  # Reserved
    XML_DOC = 0x0F
    TYPED_OBJECT = 0x10
    AVMPLUS = 0x11  # Switch to AMF3


class AMF3Type(IntEnum):
    """AMF3 data type markers"""
    UNDEFINED = 0x00
    NULL = 0x01
    FALSE = 0x02
    TRUE = 0x03
    INTEGER = 0x04
    DOUBLE = 0x05
    STRING = 0x06
    XML_DOC = 0x07
    DATE = 0x08
    ARRAY = 0x09
    OBJECT = 0x0A
    XML = 0x0B
    BYTEARRAY = 0x0C
    VECTOR_INT = 0x0D
    VECTOR_UINT = 0x0E
    VECTOR_DOUBLE = 0x0F
    VECTOR_OBJECT = 0x10
    DICTIONARY = 0x11


@dataclass
class AMFMessage:
    """Represents a decoded AMF message"""
    target_uri: str
    response_uri: str
    data: Any
    
    def to_dict(self) -> Dict:
        return {
            "target_uri": self.target_uri,
            "response_uri": self.response_uri,
            "data": self.data
        }


@dataclass
class AMFPacket:
    """Represents a complete AMF packet"""
    version: int
    headers: List[Dict]
    messages: List[AMFMessage]
    
    def to_dict(self) -> Dict:
        return {
            "version": self.version,
            "headers": self.headers,
            "messages": [m.to_dict() for m in self.messages]
        }


class AMFDecoder:
    """Decode AMF0 and AMF3 binary data"""
    
    def __init__(self):
        self.string_refs: List[str] = []
        self.object_refs: List[Any] = []
        self.trait_refs: List[Dict] = []
        self.amf3_mode = False
    
    def decode(self, data: bytes) -> AMFPacket:
        """Decode a complete AMF packet"""
        self._reset()
        stream = io.BytesIO(data)
        
        # Read version
        version = struct.unpack('>H', stream.read(2))[0]
        
        # Read headers
        header_count = struct.unpack('>H', stream.read(2))[0]
        headers = []
        for _ in range(header_count):
            headers.append(self._read_header(stream))
        
        # Read messages
        message_count = struct.unpack('>H', stream.read(2))[0]
        messages = []
        for _ in range(message_count):
            messages.append(self._read_message(stream))
        
        return AMFPacket(version=version, headers=headers, messages=messages)
    
    def decode_value(self, data: bytes, amf3: bool = False) -> Any:
        """Decode a single AMF value"""
        self._reset()
        self.amf3_mode = amf3
        stream = io.BytesIO(data)
        
        if amf3:
            return self._read_amf3_value(stream)
        return self._read_amf0_value(stream)
    
    def _reset(self):
        """Reset decoder state"""
        self.string_refs = []
        self.object_refs = []
        self.trait_refs = []
        self.amf3_mode = False
    
    def _read_header(self, stream: io.BytesIO) -> Dict:
        """Read AMF header"""
        name = self._read_amf0_string(stream)
        must_understand = struct.unpack('B', stream.read(1))[0] != 0
        length = struct.unpack('>I', stream.read(4))[0]
        value = self._read_amf0_value(stream)
        
        return {
            "name": name,
            "must_understand": must_understand,
            "value": value
        }
    
    def _read_message(self, stream: io.BytesIO) -> AMFMessage:
        """Read AMF message"""
        target_uri = self._read_amf0_string(stream)
        response_uri = self._read_amf0_string(stream)
        length = struct.unpack('>I', stream.read(4))[0]
        data = self._read_amf0_value(stream)
        
        return AMFMessage(target_uri=target_uri, response_uri=response_uri, data=data)
    
    def _read_amf0_value(self, stream: io.BytesIO) -> Any:
        """Read AMF0 typed value"""
        type_marker = struct.unpack('B', stream.read(1))[0]
        
        if type_marker == AMF0Type.NUMBER:
            return struct.unpack('>d', stream.read(8))[0]
        
        elif type_marker == AMF0Type.BOOLEAN:
            return struct.unpack('B', stream.read(1))[0] != 0
        
        elif type_marker == AMF0Type.STRING:
            return self._read_amf0_string(stream)
        
        elif type_marker == AMF0Type.OBJECT:
            return self._read_amf0_object(stream)
        
        elif type_marker == AMF0Type.NULL:
            return None
        
        elif type_marker == AMF0Type.UNDEFINED:
            return None
        
        elif type_marker == AMF0Type.REFERENCE:
            ref = struct.unpack('>H', stream.read(2))[0]
            return self.object_refs[ref] if ref < len(self.object_refs) else None
        
        elif type_marker == AMF0Type.ECMA_ARRAY:
            count = struct.unpack('>I', stream.read(4))[0]
            return self._read_amf0_object(stream)
        
        elif type_marker == AMF0Type.STRICT_ARRAY:
            count = struct.unpack('>I', stream.read(4))[0]
            arr = []
            for _ in range(count):
                arr.append(self._read_amf0_value(stream))
            return arr
        
        elif type_marker == AMF0Type.DATE:
            timestamp = struct.unpack('>d', stream.read(8))[0]
            timezone = struct.unpack('>h', stream.read(2))[0]
            return {"timestamp": timestamp, "timezone": timezone}
        
        elif type_marker == AMF0Type.LONG_STRING:
            length = struct.unpack('>I', stream.read(4))[0]
            return stream.read(length).decode('utf-8')
        
        elif type_marker == AMF0Type.TYPED_OBJECT:
            class_name = self._read_amf0_string(stream)
            obj = self._read_amf0_object(stream)
            obj["__class__"] = class_name
            return obj
        
        elif type_marker == AMF0Type.AVMPLUS:
            self.amf3_mode = True
            return self._read_amf3_value(stream)
        
        return None
    
    def _read_amf0_string(self, stream: io.BytesIO) -> str:
        """Read AMF0 string"""
        length = struct.unpack('>H', stream.read(2))[0]
        if length == 0:
            return ""
        return stream.read(length).decode('utf-8')
    
    def _read_amf0_object(self, stream: io.BytesIO) -> Dict:
        """Read AMF0 object"""
        obj = {}
        self.object_refs.append(obj)
        
        while True:
            name = self._read_amf0_string(stream)
            type_marker = struct.unpack('B', stream.read(1))[0]
            
            if type_marker == AMF0Type.OBJECT_END:
                break
            
            # Put back the type marker
            stream.seek(-1, 1)
            obj[name] = self._read_amf0_value(stream)
        
        return obj
    
    def _read_amf3_value(self, stream: io.BytesIO) -> Any:
        """Read AMF3 typed value"""
        type_marker = struct.unpack('B', stream.read(1))[0]
        
        if type_marker == AMF3Type.UNDEFINED:
            return None
        
        elif type_marker == AMF3Type.NULL:
            return None
        
        elif type_marker == AMF3Type.FALSE:
            return False
        
        elif type_marker == AMF3Type.TRUE:
            return True
        
        elif type_marker == AMF3Type.INTEGER:
            return self._read_amf3_int(stream)
        
        elif type_marker == AMF3Type.DOUBLE:
            return struct.unpack('>d', stream.read(8))[0]
        
        elif type_marker == AMF3Type.STRING:
            return self._read_amf3_string(stream)
        
        elif type_marker == AMF3Type.ARRAY:
            return self._read_amf3_array(stream)
        
        elif type_marker == AMF3Type.OBJECT:
            return self._read_amf3_object(stream)
        
        elif type_marker == AMF3Type.BYTEARRAY:
            return self._read_amf3_bytearray(stream)
        
        elif type_marker == AMF3Type.DATE:
            return self._read_amf3_date(stream)
        
        return None
    
    def _read_amf3_int(self, stream: io.BytesIO) -> int:
        """Read AMF3 variable-length integer (U29)"""
        result = 0
        for i in range(4):
            b = struct.unpack('B', stream.read(1))[0]
            if i < 3:
                result = (result << 7) | (b & 0x7F)
                if not (b & 0x80):
                    break
            else:
                result = (result << 8) | b
        
        # Sign extend if negative
        if result & 0x10000000:
            result -= 0x20000000
        
        return result
    
    def _read_amf3_string(self, stream: io.BytesIO) -> str:
        """Read AMF3 string"""
        ref = self._read_amf3_int(stream)
        
        if ref & 1:
            # Inline string
            length = ref >> 1
            if length == 0:
                return ""
            s = stream.read(length).decode('utf-8')
            self.string_refs.append(s)
            return s
        else:
            # Reference
            return self.string_refs[ref >> 1] if (ref >> 1) < len(self.string_refs) else ""
    
    def _read_amf3_array(self, stream: io.BytesIO) -> Union[List, Dict]:
        """Read AMF3 array"""
        ref = self._read_amf3_int(stream)
        
        if not (ref & 1):
            # Reference
            return self.object_refs[ref >> 1] if (ref >> 1) < len(self.object_refs) else []
        
        count = ref >> 1
        
        # Read associative portion
        assoc = {}
        while True:
            key = self._read_amf3_string(stream)
            if not key:
                break
            assoc[key] = self._read_amf3_value(stream)
        
        # Read dense portion
        dense = []
        for _ in range(count):
            dense.append(self._read_amf3_value(stream))
        
        if assoc:
            result = {**assoc, "__dense__": dense}
        else:
            result = dense
        
        self.object_refs.append(result)
        return result
    
    def _read_amf3_object(self, stream: io.BytesIO) -> Dict:
        """Read AMF3 object"""
        ref = self._read_amf3_int(stream)
        
        if not (ref & 1):
            # Reference
            return self.object_refs[ref >> 1] if (ref >> 1) < len(self.object_refs) else {}
        
        # Read traits
        if ref & 2:
            # Inline traits
            externalizable = bool(ref & 4)
            dynamic = bool(ref & 8)
            sealed_count = ref >> 4
            
            class_name = self._read_amf3_string(stream)
            
            sealed_members = []
            for _ in range(sealed_count):
                sealed_members.append(self._read_amf3_string(stream))
            
            traits = {
                "class_name": class_name,
                "externalizable": externalizable,
                "dynamic": dynamic,
                "sealed_members": sealed_members
            }
            self.trait_refs.append(traits)
        else:
            # Traits reference
            traits = self.trait_refs[ref >> 2] if (ref >> 2) < len(self.trait_refs) else {}
        
        obj = {}
        if traits.get("class_name"):
            obj["__class__"] = traits["class_name"]
        
        self.object_refs.append(obj)
        
        # Read sealed members
        for member in traits.get("sealed_members", []):
            obj[member] = self._read_amf3_value(stream)
        
        # Read dynamic members
        if traits.get("dynamic"):
            while True:
                key = self._read_amf3_string(stream)
                if not key:
                    break
                obj[key] = self._read_amf3_value(stream)
        
        return obj
    
    def _read_amf3_bytearray(self, stream: io.BytesIO) -> bytes:
        """Read AMF3 ByteArray"""
        ref = self._read_amf3_int(stream)
        
        if not (ref & 1):
            # Reference
            return self.object_refs[ref >> 1] if (ref >> 1) < len(self.object_refs) else b""
        
        length = ref >> 1
        data = stream.read(length)
        self.object_refs.append(data)
        return data
    
    def _read_amf3_date(self, stream: io.BytesIO) -> Dict:
        """Read AMF3 date"""
        ref = self._read_amf3_int(stream)
        
        if not (ref & 1):
            # Reference
            return self.object_refs[ref >> 1] if (ref >> 1) < len(self.object_refs) else {}
        
        timestamp = struct.unpack('>d', stream.read(8))[0]
        date = {"timestamp": timestamp, "type": "date"}
        self.object_refs.append(date)
        return date


class AMFEncoder:
    """Encode Python objects to AMF0/AMF3 binary"""
    
    def __init__(self, use_amf3: bool = False):
        self.use_amf3 = use_amf3
        self.string_refs: Dict[str, int] = {}
        self.object_refs: Dict[int, int] = {}
    
    def encode(self, messages: List[Dict], headers: List[Dict] = None) -> bytes:
        """Encode a complete AMF packet"""
        self._reset()
        stream = io.BytesIO()
        
        # Write version
        stream.write(struct.pack('>H', 3 if self.use_amf3 else 0))
        
        # Write headers
        headers = headers or []
        stream.write(struct.pack('>H', len(headers)))
        for header in headers:
            self._write_header(stream, header)
        
        # Write messages
        stream.write(struct.pack('>H', len(messages)))
        for msg in messages:
            self._write_message(stream, msg)
        
        return stream.getvalue()
    
    def encode_value(self, value: Any) -> bytes:
        """Encode a single value"""
        self._reset()
        stream = io.BytesIO()
        
        if self.use_amf3:
            self._write_amf3_value(stream, value)
        else:
            self._write_amf0_value(stream, value)
        
        return stream.getvalue()
    
    def _reset(self):
        """Reset encoder state"""
        self.string_refs = {}
        self.object_refs = {}
    
    def _write_header(self, stream: io.BytesIO, header: Dict):
        """Write AMF header"""
        self._write_amf0_string(stream, header.get("name", ""))
        stream.write(struct.pack('B', 1 if header.get("must_understand") else 0))
        
        value_data = self.encode_value(header.get("value"))
        stream.write(struct.pack('>I', len(value_data)))
        stream.write(value_data)
    
    def _write_message(self, stream: io.BytesIO, msg: Dict):
        """Write AMF message"""
        self._write_amf0_string(stream, msg.get("target_uri", ""))
        self._write_amf0_string(stream, msg.get("response_uri", ""))
        
        value_data = self.encode_value(msg.get("data"))
        stream.write(struct.pack('>I', len(value_data)))
        stream.write(value_data)
    
    def _write_amf0_value(self, stream: io.BytesIO, value: Any):
        """Write AMF0 typed value"""
        if value is None:
            stream.write(struct.pack('B', AMF0Type.NULL))
        
        elif isinstance(value, bool):
            stream.write(struct.pack('B', AMF0Type.BOOLEAN))
            stream.write(struct.pack('B', 1 if value else 0))
        
        elif isinstance(value, (int, float)):
            stream.write(struct.pack('B', AMF0Type.NUMBER))
            stream.write(struct.pack('>d', float(value)))
        
        elif isinstance(value, str):
            if len(value) > 65535:
                stream.write(struct.pack('B', AMF0Type.LONG_STRING))
                data = value.encode('utf-8')
                stream.write(struct.pack('>I', len(data)))
                stream.write(data)
            else:
                stream.write(struct.pack('B', AMF0Type.STRING))
                self._write_amf0_string(stream, value)
        
        elif isinstance(value, list):
            stream.write(struct.pack('B', AMF0Type.STRICT_ARRAY))
            stream.write(struct.pack('>I', len(value)))
            for item in value:
                self._write_amf0_value(stream, item)
        
        elif isinstance(value, dict):
            class_name = value.get("__class__")
            if class_name:
                stream.write(struct.pack('B', AMF0Type.TYPED_OBJECT))
                self._write_amf0_string(stream, class_name)
            else:
                stream.write(struct.pack('B', AMF0Type.OBJECT))
            
            for k, v in value.items():
                if k.startswith("__"):
                    continue
                self._write_amf0_string(stream, k)
                self._write_amf0_value(stream, v)
            
            self._write_amf0_string(stream, "")
            stream.write(struct.pack('B', AMF0Type.OBJECT_END))
    
    def _write_amf0_string(self, stream: io.BytesIO, value: str):
        """Write AMF0 string"""
        data = value.encode('utf-8')
        stream.write(struct.pack('>H', len(data)))
        stream.write(data)
    
    def _write_amf3_value(self, stream: io.BytesIO, value: Any):
        """Write AMF3 typed value"""
        if value is None:
            stream.write(struct.pack('B', AMF3Type.NULL))
        
        elif isinstance(value, bool):
            stream.write(struct.pack('B', AMF3Type.TRUE if value else AMF3Type.FALSE))
        
        elif isinstance(value, int) and -268435456 <= value <= 268435455:
            stream.write(struct.pack('B', AMF3Type.INTEGER))
            self._write_amf3_int(stream, value)
        
        elif isinstance(value, (int, float)):
            stream.write(struct.pack('B', AMF3Type.DOUBLE))
            stream.write(struct.pack('>d', float(value)))
        
        elif isinstance(value, str):
            stream.write(struct.pack('B', AMF3Type.STRING))
            self._write_amf3_string(stream, value)
        
        elif isinstance(value, bytes):
            stream.write(struct.pack('B', AMF3Type.BYTEARRAY))
            self._write_amf3_int(stream, (len(value) << 1) | 1)
            stream.write(value)
        
        elif isinstance(value, list):
            stream.write(struct.pack('B', AMF3Type.ARRAY))
            self._write_amf3_int(stream, (len(value) << 1) | 1)
            stream.write(struct.pack('B', 1))  # Empty string to end assoc
            for item in value:
                self._write_amf3_value(stream, item)
        
        elif isinstance(value, dict):
            stream.write(struct.pack('B', AMF3Type.OBJECT))
            # Dynamic object with no sealed members
            self._write_amf3_int(stream, 0x0B)  # inline, dynamic
            self._write_amf3_string(stream, value.get("__class__", ""))
            
            for k, v in value.items():
                if k.startswith("__"):
                    continue
                self._write_amf3_string(stream, k)
                self._write_amf3_value(stream, v)
            
            stream.write(struct.pack('B', 1))  # Empty string to end
    
    def _write_amf3_int(self, stream: io.BytesIO, value: int):
        """Write AMF3 variable-length integer (U29)"""
        if value < 0:
            value += 0x20000000
        
        if value < 0x80:
            stream.write(struct.pack('B', value))
        elif value < 0x4000:
            stream.write(struct.pack('B', (value >> 7) | 0x80))
            stream.write(struct.pack('B', value & 0x7F))
        elif value < 0x200000:
            stream.write(struct.pack('B', (value >> 14) | 0x80))
            stream.write(struct.pack('B', ((value >> 7) & 0x7F) | 0x80))
            stream.write(struct.pack('B', value & 0x7F))
        else:
            stream.write(struct.pack('B', (value >> 22) | 0x80))
            stream.write(struct.pack('B', ((value >> 15) & 0x7F) | 0x80))
            stream.write(struct.pack('B', ((value >> 8) & 0x7F) | 0x80))
            stream.write(struct.pack('B', value & 0xFF))
    
    def _write_amf3_string(self, stream: io.BytesIO, value: str):
        """Write AMF3 string"""
        if not value:
            stream.write(struct.pack('B', 1))  # Empty string marker
            return
        
        if value in self.string_refs:
            self._write_amf3_int(stream, self.string_refs[value] << 1)
        else:
            self.string_refs[value] = len(self.string_refs)
            data = value.encode('utf-8')
            self._write_amf3_int(stream, (len(data) << 1) | 1)
            stream.write(data)
