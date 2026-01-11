# AMF3 Encoding Reference

> **"Action Message Format"** - Binary Serialization for Flash

---

## Overview

AMF3 (Action Message Format version 3) is the binary serialization format used by Flash for efficient data transfer. Evony uses AMF3 for all client-server communication.

---

## Type Markers

| Marker | Hex | Type | Description |
|--------|-----|------|-------------|
| 0 | 0x00 | undefined | Undefined value |
| 1 | 0x01 | null | Null value |
| 2 | 0x02 | false | Boolean false |
| 3 | 0x03 | true | Boolean true |
| 4 | 0x04 | integer | 29-bit signed integer |
| 5 | 0x05 | double | 64-bit IEEE 754 |
| 6 | 0x06 | string | UTF-8 string |
| 7 | 0x07 | xmlDoc | XML document (legacy) |
| 8 | 0x08 | date | Date/timestamp |
| 9 | 0x09 | array | Ordered array |
| 10 | 0x0A | object | Dynamic object |
| 11 | 0x0B | xml | E4X XML |
| 12 | 0x0C | byteArray | Raw bytes |

---

## Variable-Length Integer (U29)

AMF3 uses a variable-length encoding for integers up to 29 bits.

### Encoding Rules

```
Bits needed    Bytes    Format
-----------    -----    ------
0-7            1        0xxxxxxx
8-14           2        1xxxxxxx 0xxxxxxx
15-21          3        1xxxxxxx 1xxxxxxx 0xxxxxxx
22-29          4        1xxxxxxx 1xxxxxxx 1xxxxxxx xxxxxxxx
```

### Examples

```
Value: 0         → 0x00 (1 byte)
Value: 127       → 0x7F (1 byte)
Value: 128       → 0x81 0x00 (2 bytes)
Value: 16383     → 0xFF 0x7F (2 bytes)
Value: 16384     → 0x81 0x80 0x00 (3 bytes)
Value: 268435455 → 0xFF 0xFF 0xFF 0xFF (4 bytes, max)
```

### Python Implementation

```python
def encode_u29(value: int) -> bytes:
    """Encode integer as U29."""
    if value < 0x80:
        return bytes([value])
    elif value < 0x4000:
        return bytes([
            (value >> 7) | 0x80,
            value & 0x7F
        ])
    elif value < 0x200000:
        return bytes([
            (value >> 14) | 0x80,
            (value >> 7) | 0x80,
            value & 0x7F
        ])
    else:
        return bytes([
            (value >> 22) | 0x80,
            (value >> 15) | 0x80,
            (value >> 8) | 0x80,
            value & 0xFF
        ])

def decode_u29(data: bytes, offset: int = 0) -> tuple[int, int]:
    """Decode U29, return (value, bytes_consumed)."""
    n = 0
    result = 0
    
    for i in range(4):
        b = data[offset + i]
        if i < 3:
            result = (result << 7) | (b & 0x7F)
            n += 1
            if not (b & 0x80):
                break
        else:
            result = (result << 8) | b
            n += 1
    
    return result, n
```

---

## String Encoding

### Format

```
┌──────────┬─────────────────────────────────────┐
│ 0x06     │  U29S                               │
│ (marker) │  bit 0: 0=ref, 1=inline             │
│          │  bits 1+: length or ref index       │
└──────────┴─────────────────────────────────────┘

If inline (bit 0 = 1):
┌──────────┬──────────────────┬──────────────────┐
│ 0x06     │ U29 (len << 1|1) │ UTF-8 bytes      │
└──────────┴──────────────────┴──────────────────┘

If reference (bit 0 = 0):
┌──────────┬──────────────────┐
│ 0x06     │ U29 (idx << 1|0) │
└──────────┴──────────────────┘
```

### String Table

AMF3 maintains a string reference table to avoid duplication:

```
First occurrence:  "hello" → inline, added to table at index 0
Second occurrence: "hello" → reference to index 0
```

### Python Implementation

```python
class AMFStringTable:
    def __init__(self):
        self.strings = []
        self.index = {}
    
    def get_or_add(self, s: str) -> tuple[bool, int]:
        """Returns (is_new, index)."""
        if s in self.index:
            return False, self.index[s]
        idx = len(self.strings)
        self.strings.append(s)
        self.index[s] = idx
        return True, idx

def encode_string(s: str, table: AMFStringTable) -> bytes:
    """Encode string with reference table."""
    if not s:  # Empty string
        return bytes([0x06, 0x01])
    
    is_new, idx = table.get_or_add(s)
    
    if is_new:
        utf8 = s.encode('utf-8')
        length = len(utf8)
        return bytes([0x06]) + encode_u29((length << 1) | 1) + utf8
    else:
        return bytes([0x06]) + encode_u29(idx << 1)
```

---

## Object Encoding

### Traits

Objects have "traits" that describe their structure:

```
┌──────────┬─────────────────────────────────────────┐
│ U29O     │ Traits flags + info                     │
│          │ bit 0: 0=ref, 1=inline                  │
│          │ bit 1: 0=not externalizable, 1=extern  │
│          │ bit 2: 0=not dynamic, 1=dynamic        │
│          │ bit 3+: sealed property count          │
└──────────┴─────────────────────────────────────────┘
```

### Object Structure

```
┌──────────┬──────────┬────────────┬──────────────┬──────────────┐
│ 0x0A     │ U29O     │ Class Name │ Prop Names   │ Values       │
│ (marker) │ (traits) │ (string)   │ (strings)    │ (AMF values) │
└──────────┴──────────┴────────────┴──────────────┴──────────────┘
```

### Example: Login Command

```python
# Command object
{
    "cmd": "login.login",
    "username": "BorgKing",
    "password": "5f4dcc3b5aa765d61d8327deb882cf99"
}

# Encoded (hex):
0A                    # Object marker
2B                    # Traits: inline, dynamic, 0 sealed props
01                    # Empty class name
# Dynamic properties:
07 63 6D 64           # "cmd" (length 3, inline)
0D 6C 6F 67 69 6E ... # "login.login"
11 75 73 65 72 ...    # "username": "BorgKing"
13 70 61 73 73 ...    # "password": "..."
01                    # End of dynamic properties
```

---

## Array Encoding

### Dense Array

```
┌──────────┬──────────┬──────────────┐
│ 0x09     │ U29A     │ Elements     │
│ (marker) │ (count)  │ (AMF values) │
└──────────┴──────────┴──────────────┘
```

### Associative Array

```
┌──────────┬──────────┬──────────────┬──────────────┐
│ 0x09     │ U29A     │ Key-Values   │ 0x01 (end)   │
│ (marker) │ (count)  │ (string:AMF) │              │
└──────────┴──────────┴──────────────┴──────────────┘
```

---

## Date Encoding

```
┌──────────┬──────────┬──────────────────────────────┐
│ 0x08     │ U29D     │ Double (milliseconds UTC)    │
│ (marker) │ (flags)  │ 8 bytes IEEE 754             │
└──────────┴──────────┴──────────────────────────────┘
```

---

## ByteArray Encoding

```
┌──────────┬──────────┬──────────────┐
│ 0x0C     │ U29BA    │ Raw bytes    │
│ (marker) │ (length) │              │
└──────────┴──────────┴──────────────┘
```

---

## Complete Python Decoder

```python
import struct
from typing import Any

class AMF3Decoder:
    def __init__(self, data: bytes):
        self.data = data
        self.pos = 0
        self.strings = []
        self.objects = []
        self.traits = []
    
    def read_byte(self) -> int:
        b = self.data[self.pos]
        self.pos += 1
        return b
    
    def read_u29(self) -> int:
        result = 0
        for i in range(4):
            b = self.read_byte()
            if i < 3:
                result = (result << 7) | (b & 0x7F)
                if not (b & 0x80):
                    break
            else:
                result = (result << 8) | b
        return result
    
    def read_double(self) -> float:
        data = self.data[self.pos:self.pos+8]
        self.pos += 8
        return struct.unpack('>d', data)[0]
    
    def read_string(self) -> str:
        u29 = self.read_u29()
        if u29 & 1:  # Inline
            length = u29 >> 1
            if length == 0:
                return ""
            s = self.data[self.pos:self.pos+length].decode('utf-8')
            self.pos += length
            self.strings.append(s)
            return s
        else:  # Reference
            return self.strings[u29 >> 1]
    
    def decode(self) -> Any:
        marker = self.read_byte()
        
        if marker == 0x00:
            return None  # undefined
        elif marker == 0x01:
            return None  # null
        elif marker == 0x02:
            return False
        elif marker == 0x03:
            return True
        elif marker == 0x04:
            return self.read_u29()
        elif marker == 0x05:
            return self.read_double()
        elif marker == 0x06:
            self.pos -= 1  # Re-read for string method
            self.read_byte()
            return self.read_string()
        elif marker == 0x09:
            return self.decode_array()
        elif marker == 0x0A:
            return self.decode_object()
        # ... more types
        
        raise ValueError(f"Unknown marker: {marker}")
    
    def decode_object(self) -> dict:
        u29 = self.read_u29()
        if not (u29 & 1):  # Reference
            return self.objects[u29 >> 1]
        
        # Inline
        traits_ref = u29 >> 1
        if not (traits_ref & 1):  # Traits reference
            traits = self.traits[traits_ref >> 1]
        else:
            # Inline traits
            externalizable = bool((traits_ref >> 1) & 1)
            dynamic = bool((traits_ref >> 2) & 1)
            sealed_count = traits_ref >> 3
            
            class_name = self.read_string()
            prop_names = [self.read_string() for _ in range(sealed_count)]
            
            traits = {
                'class': class_name,
                'props': prop_names,
                'dynamic': dynamic,
                'ext': externalizable
            }
            self.traits.append(traits)
        
        obj = {}
        self.objects.append(obj)
        
        # Read sealed properties
        for name in traits['props']:
            obj[name] = self.decode()
        
        # Read dynamic properties
        if traits['dynamic']:
            while True:
                key = self.read_string()
                if not key:
                    break
                obj[key] = self.decode()
        
        return obj
```

---

## Tools for AMF

| Tool | Description |
|------|-------------|
| Py3AMF | Python AMF library |
| Charles Proxy | HTTP/AMF inspection |
| Wireshark | Packet capture |
| FFDec | SWF decompiler |

---

## Related Documentation

- `amf_protocol.svg` - Visual AMF structure
- `network_protocol.svg` - Protocol flow
- `EVONY_PROTOCOL.md` - Evony command format

---

*Document Version: 1.0.0 | Reference: AMF3 Specification*
