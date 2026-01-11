# Svony Studio - Project Tracking Document

## Overview
This document tracks the implementation progress of Svony Studio, a comprehensive Flash/SWF reverse engineering toolkit for Evony game analysis.

## Implementation Phases

### Phase 1: FFDec Extended Integration ✅ COMPLETE
**File:** `src/core/ffdec_extended.py`
**Status:** 66+ CLI commands implemented

#### Implemented Features:
- Core SWF operations (info, dump, compress, decompress)
- Script export/import (AS2, AS3, P-code)
- Asset export/import (images, shapes, sounds, fonts, movies)
- XML round-trip conversion
- Deobfuscation and identifier renaming
- ABC bytecode operations (dump, merge, clean, extract, inject)
- Text export/import
- Debug enabling and line injection
- SymbolClass mapping
- Link report generation
- Header modification
- Projector creation
- Batch processing with progress callbacks
- FLA/XFL export
- HTML5/SVG/PDF conversion
- Tag manipulation (list, get, set, remove, add)
- Metadata operations
- Protection/unprotection
- Optimization and fixing
- Telemetry control
- Class hierarchy and interface analysis
- SWF merging and extraction from EXE

---

### Phase 2: ABC Bytecode Tools ✅ COMPLETE
**Files:**
- `src/core/rabcdasm.py` - RABCDAsm wrapper
- `src/core/abc_analyzer.py` - ABC analysis tools

#### RABCDAsm Features:
- ABC disassembly/assembly
- SWF ABC block export/replace
- SWF decompression
- Bytecode patching system
- ASASM structure parsing
- String extraction from bytecode
- Method call finding
- Call graph generation

#### ABC Analyzer Features:
- Version comparison between Evony clients
- Encryption routine detection (XOR, AES, RC4, custom)
- Data flow tracing
- Protocol stub generation (Python)
- Obfuscation pattern detection
- Evony-specific class categorization

---

### Phase 3: SOL Manager v2.0 ✅ COMPLETE
**File:** `src/core/sol_manager.py`

#### Original Features:
- SOL file scanning and parsing
- Account extraction from Flash cookies
- Database storage for accounts
- Backup and restore
- JSON export/import

#### v2.0 Enhancements:
- `SOLDiff` - Compare two SOL files
- `SOLMerger` - Merge multiple SOL files
- `SOLWatcher` - Watch for SOL file changes
- `SOLValidator` - Validate SOL structure
- `SOLEncryption` - Encrypt/decrypt SOL data

---

### Phase 4: Protocol Analyzer ✅ COMPLETE
**File:** `src/core/protocol_analyzer.py`

#### Features:
- AMF3 message decoding/encoding (requires PyAMF)
- Transparent proxy for traffic capture
- Bidirectional data forwarding with capture
- Message type identification
- Command ID extraction
- Message replay functionality
- Session save/load (JSON format)
- Protocol documentation generation
- Command handler registration
- Known Evony command mapping

---

### Phase 5: Bot Infrastructure ✅ COMPLETE
**Files:**
- `src/core/bot_launcher.py` - Bot launcher v2.0
- `src/core/tor_manager.py` - Tor network manager

#### Bot Launcher v2.0 Features:
- Port assignment (9000-9999 range)
- Tor node management
- `BotProcess` - Process tracking dataclass
- `BotSchedule` - Scheduled launch dataclass
- `BotMonitor` - Process monitoring with psutil
- `BotScheduler` - Scheduled launches with repeat
- `BotLauncherV2` - Enhanced launcher class

#### Tor Manager Features:
- Tor process lifecycle management
- Auto-detection of Tor installation
- Circuit rotation for IP changes
- SOCKS5 proxy configuration
- Identity/exit node tracking
- Connection health monitoring
- Stem library integration for control

---

## File Summary

| File | Lines | Status | Description |
|------|-------|--------|-------------|
| `ffdec_extended.py` | ~1885 | ✅ | Complete FFDec CLI wrapper |
| `rabcdasm.py` | ~586 | ✅ | RABCDAsm bytecode tools |
| `abc_analyzer.py` | ~470 | ✅ | ABC analysis and RE tools |
| `sol_manager.py` | ~820 | ✅ | SOL management v2.0 |
| `protocol_analyzer.py` | ~576 | ✅ | AMF protocol analysis |
| `bot_launcher.py` | ~516 | ✅ | Bot launcher v2.0 |
| `tor_manager.py` | ~409 | ✅ | Tor network manager |

---

## Dependencies

### Required:
- Python 3.8+
- FFDec (JPEXS Free Flash Decompiler)
- Java 8+ (for FFDec)

### Optional:
- PyAMF - AMF encoding/decoding
- Stem - Tor control
- psutil - Process monitoring
- RABCDAsm - ABC bytecode manipulation

---

## Next Steps

### Phase 6: UI Integration (In Progress - 50%)
| Component | Status | Notes |
|-----------|--------|-------|
| ThemeManager integration | ✅ Done | In main.py |
| SOLEditorDialog wiring | ✅ Done | _edit_sol() |
| SettingsDialog wiring | ✅ Done | _show_settings() |
| ProjectWizard wiring | ✅ Done | _new_project() |
| ThemeDialog creation | ⬜ TODO | Color pickers needed |
| Panel replacements | ⬜ TODO | 3 panels to integrate |
| Widget replacements | ⬜ TODO | 3 widgets to integrate |

### Phase 7: Bot Features (30%)
| Feature | Status | Priority |
|---------|--------|----------|
| Account table | ⬜ TODO | HIGH |
| Tor Network Status | ⬜ TODO | HIGH |
| Running Bots panel | ⬜ TODO | HIGH |
| Protocol Analyzer UI | ⬜ TODO | MEDIUM |

### Phase 8: Polish (0%)
- Application icons and images
- Theme preset JSON exports
- Final testing
- Performance optimization

---

## Documentation Status

| Category | Count | Status |
|----------|-------|--------|
| Markdown docs | 47 | ✅ Complete |
| SVG diagrams | 49 | ✅ Complete |
| Evony docs | 9 | ✅ Complete |
| Format specs | 3 | ✅ Complete |

---

## Notes

- All files include comprehensive docstrings
- Type hints used throughout
- Logging configured for debugging
- Error handling with graceful fallbacks
- Cross-platform support (Windows/Linux/macOS)
- Documentation fully complete with 49 diagrams

