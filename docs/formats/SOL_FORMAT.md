# SOL (SharedObject) File Format Reference

> **"Flash Cookie Structure"** - Understanding Local Shared Objects

---

## Overview

SOL files are Flash's equivalent of browser cookies. They store persistent data like user preferences, game saves, and login credentials. Evony stores account information in SOL files.

---

## File Location

### Windows

```
%APPDATA%\Macromedia\Flash Player\#SharedObjects\<random>\<domain>\<name>.sol
```

Example:
```
C:\Users\Dave\AppData\Roaming\Macromedia\Flash Player\
  #SharedObjects\A8B7C6D5\evony.com\cevony_sol.sol
```

### macOS

```
~/Library/Preferences/Macromedia/Flash Player/#SharedObjects/<random>/<domain>/<name>.sol
```

### Linux

```
~/.macromedia/Flash_Player/#SharedObjects/<random>/<domain>/<name>.sol
```

---

## File Structure

### Header

```
┌────────────────────────────────────────────────────────────────┐
│ Magic Number  │ Length      │ Signature   │ Version           │
│ 0x00 0xBF     │ 4 bytes BE  │ "TCSO"      │ 0x00 0x04 0x00... │
└────────────────────────────────────────────────────────────────┘
```

| Field | Size | Description |
|-------|------|-------------|
| Magic | 2 bytes | Always `0x00 0xBF` |
| Length | 4 bytes | File length (big-endian) |
| Signature | 4 bytes | "TCSO" |
| Version | Variable | AMF version marker |

### Object Name

After header, the SharedObject name appears:

```
┌───────────────┬────────────────────────────┐
│ Name Length   │ Name String                │
│ (2 bytes)     │ (e.g., "cevony_sol")       │
└───────────────┴────────────────────────────┘
```

### Data Section

AMF3-encoded key-value pairs:

```
┌─────────────────┬──────────────┬─────────────────┐
│ Key Length      │ Key Name     │ AMF3 Value      │
│ (U29)           │ (UTF-8)      │ (typed data)    │
└─────────────────┴──────────────┴─────────────────┘
[... repeat for each property ...]
```

---

## Evony SOL Structure

### File: `cevony_sol.sol`

```javascript
{
    // Account Information
    "username": "BorgKing",          // String
    "password": "5f4dcc3b5aa765d61", // MD5 hash
    "server": "svr12.evony.com",     // String
    "serverIp": "203.0.113.42",      // String
    
    // Player Data
    "playerId": 1284756392,          // Integer
    "playerName": "BorgKing",        // String
    "alliance": "The Collective",     // String
    
    // Session
    "lastLogin": 1704212400000,      // Timestamp (ms)
    "sessionToken": "abc123...",      // String
    
    // Preferences
    "autoLogin": true,               // Boolean
    "rememberPass": true,            // Boolean
    
    // Settings
    "settings": {                    // Object
        "sound": true,
        "music": false,
        "quality": "high"
    },
    
    // Cache
    "cache": {...}                   // Object
}
```

---

## AMF3 Data Types

### Type Markers

| Marker | Type | Description |
|--------|------|-------------|
| 0x00 | Undefined | undefined value |
| 0x01 | Null | null value |
| 0x02 | False | boolean false |
| 0x03 | True | boolean true |
| 0x04 | Integer | 29-bit signed integer |
| 0x05 | Double | 64-bit IEEE 754 |
| 0x06 | String | UTF-8 string |
| 0x08 | Date | Timestamp |
| 0x09 | Array | Ordered array |
| 0x0A | Object | Key-value object |
| 0x0C | ByteArray | Raw bytes |

### Integer Encoding (U29)

Variable-length encoding for integers up to 29 bits:

```
1 byte:  0xxxxxxx              (0-127)
2 bytes: 1xxxxxxx 0xxxxxxx     (128-16,383)
3 bytes: 1xxxxxxx 1xxxxxxx 0xxxxxxx  
4 bytes: 1xxxxxxx 1xxxxxxx 1xxxxxxx xxxxxxxx
```

### String Encoding

```
┌─────────────────────────────────────────────────┐
│ Type (0x06) │ U29 Length │ UTF-8 Bytes         │
└─────────────────────────────────────────────────┘
```

Low bit of U29:
- `0`: Reference to previous string
- `1`: Inline string (length = U29 >> 1)

---

## Parsing SOL Files

### Python Example

```python
import struct
from pyamf import sol

def parse_sol(filepath):
    """Parse a SOL file and return its contents."""
    with open(filepath, 'rb') as f:
        # Read header
        magic = f.read(2)
        assert magic == b'\x00\xbf', "Invalid SOL file"
        
        length = struct.unpack('>I', f.read(4))[0]
        
        # Use pyamf's sol module
        data = sol.load(filepath)
        return data

# Example usage
accounts = parse_sol('cevony_sol.sol')
print(f"Username: {accounts.get('username')}")
print(f"Server: {accounts.get('server')}")
```

### Py3AMF Example

```python
import py3amf.sol

# Load SOL file
with open('cevony_sol.sol', 'rb') as f:
    data = py3amf.sol.decode(f)

# Access data
print(data.name)  # "cevony_sol"
for key, value in data.items():
    print(f"{key}: {value}")
```

---

## Writing SOL Files

```python
import py3amf.sol

# Create new SOL
sol_data = py3amf.sol.SOL('cevony_sol')

# Set values
sol_data['username'] = 'NewPlayer'
sol_data['server'] = 'svr1.evony.com'
sol_data['autoLogin'] = True
sol_data['lastLogin'] = int(time.time() * 1000)

# Save
with open('cevony_sol.sol', 'wb') as f:
    py3amf.sol.encode(sol_data, f)
```

---

## Svony Studio SOL Operations

### Scanning

```python
class SOLManager:
    def scan_sol_directories(self):
        """Find all Evony-related SOL files."""
        patterns = [
            "evony.com",
            "cevony",
            "localhost",
            "127.0.0.1"
        ]
        # Search %APPDATA%/Macromedia/Flash Player/...
```

### Extracting Accounts

```python
def extract_accounts(self, sol_path):
    """Extract account credentials from SOL."""
    data = self.parse_sol(sol_path)
    
    return {
        'username': data.get('username'),
        'password': data.get('password'),  # MD5
        'server': data.get('server'),
        'lastLogin': data.get('lastLogin'),
        'autoLogin': data.get('autoLogin', False)
    }
```

### Exporting to JSON

```python
import json

def export_json(self, sol_data, output_path):
    """Export SOL data as JSON."""
    # Convert AMF types to JSON-serializable
    json_data = self._convert_amf_to_json(sol_data)
    
    with open(output_path, 'w') as f:
        json.dump(json_data, f, indent=2)
```

---

## Security Considerations

### Password Storage

- Evony stores passwords as MD5 hashes
- MD5 is **not secure** for password storage
- Hash can be used to log in directly (pass-the-hash)

### SOL File Protection

- SOL files are not encrypted
- Anyone with file access can read credentials
- Malware often targets SOL files

### Best Practices

1. Clear SOL files when done
2. Don't share SOL files
3. Use unique passwords
4. Enable 2FA if available

---

## Related Diagrams

- `sol_structure.svg` - Visual format breakdown
- `sol_manager_panel.svg` - UI panel layout
- `amf_protocol.svg` - AMF encoding details

---

*Document Version: 1.0.0 | Reference: AMF3 Specification*
