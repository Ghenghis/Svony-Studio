# SWF File Format Reference

> **"Understanding Flash Binary Structure"** - Deep Dive into SWF Files

---

## Overview

SWF (Small Web Format) is the binary format for Flash content. Understanding its structure is essential for reverse engineering Flash games like Evony.

---

## File Header

### Signature (3 bytes)

| Signature | Compression | Description |
|-----------|-------------|-------------|
| `FWS` | None | Uncompressed SWF |
| `CWS` | ZLIB | ZLIB compressed |
| `ZWS` | LZMA | LZMA compressed (Flash 13+) |

**Note**: Evony uses `ZWS` (LZMA compression).

### Header Structure

```
┌─────────────┬─────────────┬──────────────┬──────────────┐
│ Signature   │ Version     │ File Length  │ (Compressed  │
│ (3 bytes)   │ (1 byte)    │ (4 bytes LE) │  if CWS/ZWS) │
└─────────────┴─────────────┴──────────────┴──────────────┘

After decompression:
┌─────────────┬─────────────┬──────────────┬──────────────┐
│ Frame Size  │ Frame Rate  │ Frame Count  │ Tags...      │
│ (RECT)      │ (8.8 fixed) │ (2 bytes)    │              │
└─────────────┴─────────────┴──────────────┴──────────────┘
```

### Example (Evony Client)

```
5A 57 53         // "ZWS" - LZMA compressed
0B               // Version 11
A4 3F 42 00      // File length: 4,341,668 bytes
[LZMA data...]   // Compressed content
```

---

## Tag Structure

SWF content is organized as a series of tags.

### Tag Record Header

```
Short Header (2 bytes) - for tags < 63 bytes:
┌────────────────────────┬───────────────┐
│ Tag Type (10 bits)     │ Length (6 bits)│
└────────────────────────┴───────────────┘

Long Header (6 bytes) - for tags ≥ 63 bytes:
┌────────────────────────┬─────────────────────────────────┐
│ Tag Type (10 bits)     │ 0x3F (6 bits)  │ Length (4 bytes)│
└────────────────────────┴─────────────────────────────────┘
```

---

## Important Tag Types

### Control Tags

| Tag | ID | Description |
|-----|-----|-------------|
| End | 0 | End of file |
| ShowFrame | 1 | Advance frame |
| SetBackgroundColor | 9 | Background color |
| FileAttributes | 69 | SWF attributes |
| Metadata | 77 | XML metadata |
| EnableDebugger2 | 64 | Debug password |
| ScriptLimits | 65 | Recursion/timeout limits |

### Definition Tags

| Tag | ID | Description |
|-----|-----|-------------|
| DefineShape | 2, 22, 32, 46 | Vector shapes |
| DefineBits | 6, 21, 35, 36 | Bitmap images |
| DefineSprite | 39 | Animated sprite |
| DefineText | 11, 33 | Static text |
| DefineFont | 10, 48, 75 | Font definitions |
| DefineSound | 14 | Audio data |
| DefineBinaryData | 87 | Embedded resources |

### ActionScript Tags

| Tag | ID | Description |
|-----|-----|-------------|
| DoABC | 82 | ActionScript 3 bytecode |
| DoABC2 | 72 | AS3 bytecode (named) |
| SymbolClass | 76 | AS3 class mapping |

---

## ABC (ActionScript Bytecode)

The DoABC tag contains compiled ActionScript 3 code.

### ABC File Structure

```
┌────────────────────────────────────────────────────┐
│  minor_version (2 bytes)                           │
│  major_version (2 bytes)                           │
├────────────────────────────────────────────────────┤
│  constant_pool                                     │
│    ├── int_count, int_pool[]                      │
│    ├── uint_count, uint_pool[]                    │
│    ├── double_count, double_pool[]                │
│    ├── string_count, string_pool[]                │
│    ├── namespace_count, namespace_pool[]          │
│    ├── ns_set_count, ns_set_pool[]                │
│    └── multiname_count, multiname_pool[]          │
├────────────────────────────────────────────────────┤
│  method_count, method_pool[]                       │
│  metadata_count, metadata_pool[]                   │
│  class_count                                       │
│    ├── instance_pool[]                            │
│    └── class_pool[]                               │
│  script_count, script_pool[]                       │
│  method_body_count, method_body_pool[]             │
└────────────────────────────────────────────────────┘
```

### Key Elements for RE

1. **String Pool**: Contains all string constants
   - Class names (`com.evony.client.Main`)
   - Function names
   - String literals

2. **Multiname Pool**: Type references
   - Package names
   - Class references
   - Property names

3. **Method Bodies**: Actual bytecode
   - AVM2 instructions
   - Local variable indices
   - Exception handlers

---

## Evony-Specific Structure

### Package Layout

```
com.evony.client/
├── Main.as              // Entry point
├── LoginManager.as      // Authentication
├── SessionManager.as    // Session handling
├── view/                // UI components
│   ├── MainView.as
│   ├── MapView.as
│   └── ChatView.as
├── model/               // Data models
│   ├── PlayerBean.as
│   ├── CityBean.as
│   └── ArmyBean.as
└── net/                 // Networking
    ├── SocketHandler.as
    └── CommandFactory.as

com.evony.common/
├── constants/           // Game constants
├── utils/               // Utility classes
└── vo/                  // Value objects

autoevony/               // Bot package
├── cmds/
├── scripts/
└── data/
```

### Key Classes to Analyze

| Class | Purpose | RE Value |
|-------|---------|----------|
| `Main` | Entry point | Initialization flow |
| `LoginManager` | Authentication | Credential handling |
| `SessionManager` | Connection | Server communication |
| `SocketHandler` | Network | Protocol implementation |
| `SharedObject` usage | Storage | Account data extraction |

---

## Extraction Commands

### FFDec CLI

```bash
# Dump all tags
ffdec -dumpSWF input.swf > dump.txt

# Export scripts
ffdec -export script ./scripts input.swf

# Export images
ffdec -export image ./images input.swf

# Export sounds
ffdec -export sound ./sounds input.swf

# Export all
ffdec -export all ./output input.swf
```

### SWFTools

```bash
# Dump structure
swfdump -a input.swf > structure.txt

# Extract strings
swfstrings input.swf > strings.txt
```

---

## Compression Handling

### ZLIB (CWS)

```python
import zlib

with open('file.swf', 'rb') as f:
    header = f.read(8)
    compressed = f.read()
    
decompressed = header[:3] + zlib.decompress(compressed)
```

### LZMA (ZWS)

```python
import lzma

with open('file.swf', 'rb') as f:
    signature = f.read(3)  # ZWS
    version = f.read(1)
    file_length = f.read(4)
    lzma_props = f.read(5)  # LZMA properties
    compressed = f.read()

# Decompress with LZMA
decompressor = lzma.LZMADecompressor()
decompressed = decompressor.decompress(lzma_props + compressed)
```

---

## Related Diagrams

- `swf_structure.svg` - Visual format breakdown
- `architecture.svg` - System architecture
- `data_flow.svg` - Processing pipeline

---

*Document Version: 1.0.0 | Reference: Adobe SWF Specification*
