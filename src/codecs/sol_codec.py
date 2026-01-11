"""
SOL Codec - Flash Local SharedObject Parser
============================================

Parses and writes Flash .sol files (Local Shared Objects).
These files store credentials, session tokens, game state, and preferences.

Features:
- Full AMF0/AMF3 value parsing
- Read/write .sol files
- Extract credentials and tokens
- Modify saved game state
- Batch processing of SOL directories

SOL File Format:
- Header: 0x00 0xBF (magic), length, "TCSO" marker
- AMF encoded key-value pairs
"""

import struct
import io
import zlib
import hashlib
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple, Union
from dataclasses import dataclass, field
from enum import IntEnum


class AMF0Type(IntEnum):
    """AMF0 data type markers"""
    NUMBER = 0x00
    BOOLEAN = 0x01
    STRING = 0x02
    OBJECT = 0x03
    MOVIECLIP = 0x04
    NULL = 0x05
    UNDEFINED = 0x06
    REFERENCE = 0x07
    ECMA_ARRAY = 0x08
    OBJECT_END = 0x09
    STRICT_ARRAY = 0x0A
    DATE = 0x0B
    LONG_STRING = 0x0C
    UNSUPPORTED = 0x0D
    RECORDSET = 0x0E
    XML_DOC = 0x0F
    TYPED_OBJECT = 0x10
    AVMPLUS = 0x11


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
class SOLValue:
    """A value stored in a SOL file"""
    name: str
    value: Any
    amf_type: int = 0
    
    def __repr__(self):
        val_repr = repr(self.value)
        if len(val_repr) > 50:
            val_repr = val_repr[:50] + "..."
        return f"SOLValue({self.name}={val_repr})"


@dataclass
class SOLObject:
    """Represents a parsed SOL file"""
    name: str
    values: Dict[str, SOLValue] = field(default_factory=dict)
    amf_version: int = 0
    file_path: Optional[Path] = None
    raw_size: int = 0
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get value by key"""
        if key in self.values:
            return self.values[key].value
        return default
    
    def set(self, key: str, value: Any):
        """Set value by key"""
        self.values[key] = SOLValue(name=key, value=value)
    
    def keys(self) -> List[str]:
        return list(self.values.keys())
    
    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return {
            'name': self.name,
            'amf_version': self.amf_version,
            'values': {k: v.value for k, v in self.values.items()},
            'file_path': str(self.file_path) if self.file_path else None,
        }
    
    def find_credentials(self) -> Dict[str, Any]:
        """Extract potential credentials from SOL"""
        cred_keys = ['password', 'pwd', 'pass', 'token', 'session', 'auth',
                     'user', 'username', 'email', 'login', 'key', 'secret',
                     'cookie', 'sid', 'uid', 'playerId', 'accountId']
        found = {}
        for key, sol_val in self.values.items():
            key_lower = key.lower()
            for cred_key in cred_keys:
                if cred_key in key_lower:
                    found[key] = sol_val.value
                    break
        return found


class SOLCodec:
    """
    Flash Local SharedObject (.sol) Codec
    
    Usage:
        codec = SOLCodec()
        
        # Parse SOL file
        sol = codec.parse_file("game.sol")
        print(sol.values)
        
        # Extract credentials
        creds = sol.find_credentials()
        
        # Modify and save
        sol.set('gold', 999999)
        codec.write_file(sol, "modified.sol")
        
        # Scan directory for all SOLs
        all_sols = codec.scan_directory("C:/Users/Admin/AppData/...")
    """
    
    SOL_MAGIC = b'\x00\xBF'
    TCSO_MARKER = b'TCSO'
    
    def __init__(self):
        self._string_refs: List[str] = []
        self._object_refs: List[Any] = []
        self._trait_refs: List[Dict] = []
        self._amf3_mode = False
    
    def parse_file(self, filepath: Union[str, Path]) -> SOLObject:
        """Parse a SOL file"""
        filepath = Path(filepath)
        with open(filepath, 'rb') as f:
            data = f.read()
        
        sol = self.parse_bytes(data)
        sol.file_path = filepath
        sol.raw_size = len(data)
        return sol
    
    def parse_bytes(self, data: bytes) -> SOLObject:
        """Parse SOL from bytes"""
        self._reset()
        stream = io.BytesIO(data)
        
        # Read header
        magic = stream.read(2)
        if magic != self.SOL_MAGIC:
            raise ValueError(f"Invalid SOL magic: {magic.hex()}")
        
        # Read length (big-endian)
        length = struct.unpack('>I', stream.read(4))[0]
        
        # Read TCSO marker
        marker = stream.read(4)
        if marker != self.TCSO_MARKER:
            raise ValueError(f"Invalid TCSO marker: {marker}")
        
        # Skip padding (6 bytes)
        stream.read(6)
        
        # Read object name
        name_len = struct.unpack('>H', stream.read(2))[0]
        name = stream.read(name_len).decode('utf-8')
        
        # AMF version (0 or 3)
        amf_version = struct.unpack('>I', stream.read(4))[0]
        self._amf3_mode = (amf_version == 3)
        
        sol = SOLObject(name=name, amf_version=amf_version)
        
        # Read values until end
        while stream.tell() < len(data):
            try:
                # Read key name
                key_len = struct.unpack('>H', stream.read(2))[0]
                if key_len == 0:
                    break
                key = stream.read(key_len).decode('utf-8')
                
                # Read value
                if self._amf3_mode:
                    value = self._read_amf3(stream)
                else:
                    value = self._read_amf0(stream)
                
                # Skip padding byte
                if stream.tell() < len(data):
                    stream.read(1)
                
                sol.values[key] = SOLValue(name=key, value=value)
                
            except Exception as e:
                break
        
        return sol
    
    def write_file(self, sol: SOLObject, filepath: Union[str, Path]):
        """Write SOL to file"""
        filepath = Path(filepath)
        data = self.encode(sol)
        with open(filepath, 'wb') as f:
            f.write(data)
    
    def encode(self, sol: SOLObject) -> bytes:
        """Encode SOLObject to bytes"""
        self._reset()
        self._amf3_mode = (sol.amf_version == 3)
        
        body = io.BytesIO()
        
        # Write TCSO marker
        body.write(self.TCSO_MARKER)
        
        # Padding
        body.write(b'\x00' * 6)
        
        # Object name
        name_bytes = sol.name.encode('utf-8')
        body.write(struct.pack('>H', len(name_bytes)))
        body.write(name_bytes)
        
        # AMF version
        body.write(struct.pack('>I', sol.amf_version))
        
        # Values
        for key, sol_val in sol.values.items():
            key_bytes = key.encode('utf-8')
            body.write(struct.pack('>H', len(key_bytes)))
            body.write(key_bytes)
            
            if self._amf3_mode:
                self._write_amf3(body, sol_val.value)
            else:
                self._write_amf0(body, sol_val.value)
            
            body.write(b'\x00')  # Padding
        
        body_data = body.getvalue()
        
        # Build final output
        output = io.BytesIO()
        output.write(self.SOL_MAGIC)
        output.write(struct.pack('>I', len(body_data)))
        output.write(body_data)
        
        return output.getvalue()
    
    def scan_directory(self, directory: Union[str, Path], 
                       recursive: bool = True) -> List[SOLObject]:
        """Scan directory for all SOL files"""
        directory = Path(directory)
        results = []
        
        pattern = '**/*.sol' if recursive else '*.sol'
        for sol_file in directory.glob(pattern):
            try:
                sol = self.parse_file(sol_file)
                results.append(sol)
            except Exception as e:
                print(f"[!] Failed to parse {sol_file}: {e}")
        
        return results
    
    def extract_all_credentials(self, directory: Union[str, Path]) -> Dict[str, Dict]:
        """Extract credentials from all SOL files in directory"""
        sols = self.scan_directory(directory)
        all_creds = {}
        
        for sol in sols:
            creds = sol.find_credentials()
            if creds:
                all_creds[str(sol.file_path)] = {
                    'name': sol.name,
                    'credentials': creds,
                }
        
        return all_creds
    
    def _reset(self):
        """Reset decoder state"""
        self._string_refs = []
        self._object_refs = []
        self._trait_refs = []
        self._amf3_mode = False
    
    # ==================== AMF0 Reading ====================
    
    def _read_amf0(self, stream: io.BytesIO) -> Any:
        """Read AMF0 value"""
        type_marker = struct.unpack('B', stream.read(1))[0]
        
        if type_marker == AMF0Type.NUMBER:
            return struct.unpack('>d', stream.read(8))[0]
        
        elif type_marker == AMF0Type.BOOLEAN:
            return struct.unpack('B', stream.read(1))[0] != 0
        
        elif type_marker == AMF0Type.STRING:
            length = struct.unpack('>H', stream.read(2))[0]
            return stream.read(length).decode('utf-8') if length else ""
        
        elif type_marker == AMF0Type.OBJECT:
            return self._read_amf0_object(stream)
        
        elif type_marker == AMF0Type.NULL:
            return None
        
        elif type_marker == AMF0Type.UNDEFINED:
            return None
        
        elif type_marker == AMF0Type.REFERENCE:
            ref = struct.unpack('>H', stream.read(2))[0]
            return self._object_refs[ref] if ref < len(self._object_refs) else None
        
        elif type_marker == AMF0Type.ECMA_ARRAY:
            stream.read(4)  # Skip count
            return self._read_amf0_object(stream)
        
        elif type_marker == AMF0Type.STRICT_ARRAY:
            count = struct.unpack('>I', stream.read(4))[0]
            return [self._read_amf0(stream) for _ in range(count)]
        
        elif type_marker == AMF0Type.DATE:
            timestamp = struct.unpack('>d', stream.read(8))[0]
            stream.read(2)  # timezone
            return {'__type__': 'date', 'timestamp': timestamp}
        
        elif type_marker == AMF0Type.LONG_STRING:
            length = struct.unpack('>I', stream.read(4))[0]
            return stream.read(length).decode('utf-8')
        
        elif type_marker == AMF0Type.TYPED_OBJECT:
            class_len = struct.unpack('>H', stream.read(2))[0]
            class_name = stream.read(class_len).decode('utf-8')
            obj = self._read_amf0_object(stream)
            obj['__class__'] = class_name
            return obj
        
        elif type_marker == AMF0Type.AVMPLUS:
            self._amf3_mode = True
            return self._read_amf3(stream)
        
        return None
    
    def _read_amf0_object(self, stream: io.BytesIO) -> Dict:
        """Read AMF0 object"""
        obj = {}
        self._object_refs.append(obj)
        
        while True:
            key_len = struct.unpack('>H', stream.read(2))[0]
            if key_len == 0:
                marker = struct.unpack('B', stream.read(1))[0]
                if marker == AMF0Type.OBJECT_END:
                    break
                stream.seek(-1, 1)
            
            key = stream.read(key_len).decode('utf-8')
            obj[key] = self._read_amf0(stream)
        
        return obj
    
    # ==================== AMF3 Reading ====================
    
    def _read_amf3(self, stream: io.BytesIO) -> Any:
        """Read AMF3 value"""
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
            return self._read_u29(stream)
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
            ref = self._read_u29(stream)
            if not (ref & 1):
                return self._object_refs[ref >> 1]
            timestamp = struct.unpack('>d', stream.read(8))[0]
            date = {'__type__': 'date', 'timestamp': timestamp}
            self._object_refs.append(date)
            return date
        
        return None
    
    def _read_u29(self, stream: io.BytesIO) -> int:
        """Read variable-length U29 integer"""
        result = 0
        for i in range(4):
            b = struct.unpack('B', stream.read(1))[0]
            if i < 3:
                result = (result << 7) | (b & 0x7F)
                if not (b & 0x80):
                    break
            else:
                result = (result << 8) | b
        return result
    
    def _read_amf3_string(self, stream: io.BytesIO) -> str:
        """Read AMF3 string"""
        ref = self._read_u29(stream)
        if not (ref & 1):
            return self._string_refs[ref >> 1]
        
        length = ref >> 1
        if length == 0:
            return ""
        
        s = stream.read(length).decode('utf-8')
        self._string_refs.append(s)
        return s
    
    def _read_amf3_array(self, stream: io.BytesIO) -> Union[List, Dict]:
        """Read AMF3 array"""
        ref = self._read_u29(stream)
        if not (ref & 1):
            return self._object_refs[ref >> 1]
        
        count = ref >> 1
        
        # Associative portion
        assoc = {}
        while True:
            key = self._read_amf3_string(stream)
            if not key:
                break
            assoc[key] = self._read_amf3(stream)
        
        # Dense portion
        dense = [self._read_amf3(stream) for _ in range(count)]
        
        result = {**assoc, '__dense__': dense} if assoc else dense
        self._object_refs.append(result)
        return result
    
    def _read_amf3_object(self, stream: io.BytesIO) -> Dict:
        """Read AMF3 object"""
        ref = self._read_u29(stream)
        if not (ref & 1):
            return self._object_refs[ref >> 1]
        
        if ref & 2:
            # Inline traits
            dynamic = bool(ref & 8)
            sealed_count = ref >> 4
            class_name = self._read_amf3_string(stream)
            sealed_members = [self._read_amf3_string(stream) for _ in range(sealed_count)]
            traits = {'class_name': class_name, 'dynamic': dynamic, 'sealed_members': sealed_members}
            self._trait_refs.append(traits)
        else:
            traits = self._trait_refs[ref >> 2]
        
        obj = {}
        if traits.get('class_name'):
            obj['__class__'] = traits['class_name']
        
        self._object_refs.append(obj)
        
        for member in traits.get('sealed_members', []):
            obj[member] = self._read_amf3(stream)
        
        if traits.get('dynamic'):
            while True:
                key = self._read_amf3_string(stream)
                if not key:
                    break
                obj[key] = self._read_amf3(stream)
        
        return obj
    
    def _read_amf3_bytearray(self, stream: io.BytesIO) -> bytes:
        """Read AMF3 ByteArray"""
        ref = self._read_u29(stream)
        if not (ref & 1):
            return self._object_refs[ref >> 1]
        
        length = ref >> 1
        data = stream.read(length)
        self._object_refs.append(data)
        return data
    
    # ==================== AMF0 Writing ====================
    
    def _write_amf0(self, stream: io.BytesIO, value: Any):
        """Write AMF0 value"""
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
                data = value.encode('utf-8')
                stream.write(struct.pack('>H', len(data)))
                stream.write(data)
        
        elif isinstance(value, bytes):
            stream.write(struct.pack('B', AMF0Type.STRING))
            stream.write(struct.pack('>H', len(value)))
            stream.write(value)
        
        elif isinstance(value, list):
            stream.write(struct.pack('B', AMF0Type.STRICT_ARRAY))
            stream.write(struct.pack('>I', len(value)))
            for item in value:
                self._write_amf0(stream, item)
        
        elif isinstance(value, dict):
            class_name = value.get('__class__')
            if class_name:
                stream.write(struct.pack('B', AMF0Type.TYPED_OBJECT))
                data = class_name.encode('utf-8')
                stream.write(struct.pack('>H', len(data)))
                stream.write(data)
            else:
                stream.write(struct.pack('B', AMF0Type.OBJECT))
            
            for k, v in value.items():
                if k.startswith('__'):
                    continue
                key_data = k.encode('utf-8')
                stream.write(struct.pack('>H', len(key_data)))
                stream.write(key_data)
                self._write_amf0(stream, v)
            
            stream.write(struct.pack('>H', 0))
            stream.write(struct.pack('B', AMF0Type.OBJECT_END))
    
    # ==================== AMF3 Writing ====================
    
    def _write_amf3(self, stream: io.BytesIO, value: Any):
        """Write AMF3 value"""
        if value is None:
            stream.write(struct.pack('B', AMF3Type.NULL))
        
        elif isinstance(value, bool):
            stream.write(struct.pack('B', AMF3Type.TRUE if value else AMF3Type.FALSE))
        
        elif isinstance(value, int) and -268435456 <= value <= 268435455:
            stream.write(struct.pack('B', AMF3Type.INTEGER))
            self._write_u29(stream, value & 0x1FFFFFFF)
        
        elif isinstance(value, (int, float)):
            stream.write(struct.pack('B', AMF3Type.DOUBLE))
            stream.write(struct.pack('>d', float(value)))
        
        elif isinstance(value, str):
            stream.write(struct.pack('B', AMF3Type.STRING))
            self._write_amf3_string(stream, value)
        
        elif isinstance(value, bytes):
            stream.write(struct.pack('B', AMF3Type.BYTEARRAY))
            self._write_u29(stream, (len(value) << 1) | 1)
            stream.write(value)
        
        elif isinstance(value, list):
            stream.write(struct.pack('B', AMF3Type.ARRAY))
            self._write_u29(stream, (len(value) << 1) | 1)
            stream.write(struct.pack('B', 1))  # Empty assoc
            for item in value:
                self._write_amf3(stream, item)
        
        elif isinstance(value, dict):
            stream.write(struct.pack('B', AMF3Type.OBJECT))
            self._write_u29(stream, 0x0B)  # Dynamic, no sealed
            self._write_amf3_string(stream, value.get('__class__', ''))
            
            for k, v in value.items():
                if k.startswith('__'):
                    continue
                self._write_amf3_string(stream, k)
                self._write_amf3(stream, v)
            
            self._write_amf3_string(stream, '')
    
    def _write_u29(self, stream: io.BytesIO, value: int):
        """Write U29 variable-length integer"""
        value &= 0x1FFFFFFF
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
            stream.write(struct.pack('B', 1))
            return
        
        data = value.encode('utf-8')
        self._write_u29(stream, (len(data) << 1) | 1)
        stream.write(data)


def test_sol_codec():
    """Test SOL codec with sample files"""
    print("=" * 60)
    print("SOL CODEC TEST")
    print("=" * 60)
    
    codec = SOLCodec()
    
    # Test paths
    test_paths = [
        Path(r"d:\svony_studio\libsrc\ffdec_lib\testdata\sharedobjects\data\amf0test.sol"),
        Path(r"d:\svony_studio\libsrc\ffdec_lib\testdata\sharedobjects\data\amf3test.sol"),
    ]
    
    for path in test_paths:
        if path.exists():
            print(f"\n[+] Parsing: {path.name}")
            try:
                sol = codec.parse_file(path)
                print(f"    Name: {sol.name}")
                print(f"    AMF Version: {sol.amf_version}")
                print(f"    Values: {len(sol.values)}")
                for key, val in list(sol.values.items())[:5]:
                    print(f"      - {key}: {val.value}")
                
                # Test credentials extraction
                creds = sol.find_credentials()
                if creds:
                    print(f"    Credentials found: {list(creds.keys())}")
                    
            except Exception as e:
                print(f"    [!] Error: {e}")
    
    # Scan for Flash player SOLs
    flash_dirs = [
        Path(r"d:\svony_studio\FlashBrowser\Caches\Pepper Data\Shockwave Flash\WritableRoot"),
        Path(r"C:\Users\Admin\AppData\Roaming\Macromedia\Flash Player\#SharedObjects"),
    ]
    
    for flash_dir in flash_dirs:
        if flash_dir.exists():
            print(f"\n[+] Scanning: {flash_dir}")
            sols = codec.scan_directory(flash_dir)
            print(f"    Found {len(sols)} SOL files")
            
            all_creds = codec.extract_all_credentials(flash_dir)
            if all_creds:
                print(f"    Credentials in {len(all_creds)} files")


if __name__ == "__main__":
    test_sol_codec()
