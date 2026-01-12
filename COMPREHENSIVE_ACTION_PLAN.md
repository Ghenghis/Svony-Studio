# Svony Studio - Comprehensive Action Plan & Audit

**Generated:** January 11, 2026  
**Status:** Active Development  
**Overall Completion:** ~72% (many components partially implemented)

---

## 📊 EXECUTIVE AUDIT SUMMARY

### Current State Assessment

| Category | Status | Completion | Notes |
|----------|--------|------------|-------|
| **Core Framework** | ✅ Functional | 85% | Main.py runs, basic features work |
| **UI Panels** | ⚠️ Partial | 60% | Many panels exist but limited functionality |
| **Tool Integrations** | ❌ Missing | 20% | Tools in folder but NOT integrated |
| **CLI Access** | ⚠️ Documented | 30% | CLI docs exist, implementation incomplete |
| **FlashLib Versions** | ✅ Complete | 100% | All versions 11-32 present |
| **External Tools** | ❌ Missing | 10% | FlashBrowser/dnSpy/Fiddler/OllyDbg not integrated |

---

## 🔧 TOOLS INTEGRATION STATUS

### User-Added Tools (in `tools/` folder)

| Tool | Location | Integration Status | Priority |
|------|----------|-------------------|----------|
| **FlashBrowser** | `tools/FlashBrowser/` | ❌ NOT INTEGRATED | **P1 - CRITICAL** |
| **dnSpy** | `tools/dnSpy/` | ❌ NOT INTEGRATED | **P1 - CRITICAL** |
| **SWFTools** | `tools/SWFTools/` | ⚠️ Partial (wrapper exists) | **P1 - CRITICAL** |
| **Fiddler** | `tools/Fiddler/` | ❌ NOT INTEGRATED | **P1 - CRITICAL** |
| **OllyDbg** | `tools/OllyDbg/` | ❌ NOT INTEGRATED | **P2 - HIGH** |
| **Wireshark** | `tools/wireshark/` | ⚠️ Scripts exist | **P2 - HIGH** |
| **Charles** | `tools/charles/` | ❌ NOT INTEGRATED | **P3 - MEDIUM** |

### Integration Requirements

#### 1. FlashBrowser Tab Integration
- **Executable:** `tools/FlashBrowser/CefFlashBrowser.exe`
- **Required:** Embed as tab in main window OR launch with communication
- **Features Needed:**
  - Load AutoEvony.swf
  - Side-by-side editing view
  - Account login support
  - Real-time asset editing
  - Communication with main app

#### 2. dnSpy Integration
- **Executable:** `tools/dnSpy/dnSpy.exe`
- **Required:** Launch from UI, pass .NET assemblies
- **Features Needed:**
  - Open .NET DLLs for analysis
  - Debug running processes
  - Decompile managed code
  - CLI integration

#### 3. SWFTools Full Integration
- **Location:** `tools/SWFTools/`
- **Available Tools:**
  - `swfdump.exe` - SWF analysis
  - `swfextract.exe` - Asset extraction
  - `swfcombine.exe` - SWF merging
  - `swfrender.exe` - SWF rendering
  - `as3compile.exe` - AS3 compilation
  - `swfstrings.exe` - String extraction
- **Required:** Full CLI wrapper with all features exposed

#### 4. Fiddler Tab Integration
- **Executable:** `tools/Fiddler/Fiddler.exe`
- **Required:** Network traffic analysis tab
- **Features Needed:**
  - HTTP/HTTPS interception
  - AMF traffic decoding
  - Request/response modification
  - Session save/load

#### 5. OllyDbg Integration
- **Executable:** `tools/OllyDbg/OLLYDBG.EXE`
- **Required:** Debug Flash Player process
- **Features Needed:**
  - Attach to process
  - Breakpoint management
  - Memory inspection

---

## 📚 FLASHLIB VERSIONS (COMPLETE ✅)

All PlayerGlobal versions present in `resources/flashlib/`:

| Version | File | Size | Status |
|---------|------|------|--------|
| Flash 11.0 | playerglobal11_0.swc | 337 KB | ✅ |
| Flash 11.1 | playerglobal11_1.swc | 337 KB | ✅ |
| Flash 11.2 | playerglobal11_2.swc | 339 KB | ✅ |
| Flash 12.0 | playerglobal12_0.swc | 380 KB | ✅ |
| Flash 13.0 | playerglobal13_0.swc | 382 KB | ✅ |
| Flash 14.0 | playerglobal14_0.swc | 386 KB | ✅ |
| Flash 15.0 | playerglobal15_0.swc | 388 KB | ✅ |
| Flash 16.0 | playerglobal16_0.swc | 388 KB | ✅ |
| Flash 17.0 | playerglobal17_0.swc | 388 KB | ✅ |
| Flash 18.0 | playerglobal18_0.swc | 389 KB | ✅ |
| Flash 19.0 | playerglobal19_0.swc | 389 KB | ✅ |
| Flash 20.0 | playerglobal20_0.swc | 388 KB | ✅ |
| Flash 21.0 | playerglobal21_0.swc | 467 KB | ✅ |
| Flash 23.0 | playerglobal23_0.swc | 470 KB | ✅ |
| Flash 26.0 | playerglobal26_0.swc | 470 KB | ✅ |
| Flash 27.0 | playerglobal27_0.swc | 472 KB | ✅ |
| Flash 28.0 | playerglobal28_0.swc | 472 KB | ✅ |
| Flash 29.0 | playerglobal29_0.swc | 473 KB | ✅ |
| Flash 30.0 | playerglobal30_0.swc | 472 KB | ✅ |
| Flash 31.0 | playerglobal31_0.swc | 472 KB | ✅ |
| Flash 32.0 | playerglobal32_0.swc | 472 KB | ✅ |
| AIR Global | airglobal.swc | 558 KB | ✅ |

**Needed:** Version selector UI in settings/toolbar

---

## 🖥️ CLI INTEGRATION FOR AI ASSISTANTS

### Current State
- CLI documentation exists at `docs/CLI_REFERENCE.md`
- Implementation is **INCOMPLETE** - commands documented but not fully implemented

### Required: Full CLI for Windsurf/Claude/LM Studio

```
svony-cli [command] [subcommand] [options]

COMMANDS:
  project     Project management
  swf         SWF operations
  sol         SOL file operations
  tools       External tool integration
  ffdec       FFDec CLI wrapper
  analysis    Code analysis
  network     Network capture/analysis
  build       Build operations
```

### CLI Implementation Needs

| Command | Status | Implementation |
|---------|--------|----------------|
| `project new/open/list` | ⚠️ Partial | Needs argparse integration |
| `swf info/decompile/export` | ⚠️ Partial | FFDec wrapper exists |
| `sol read/write/edit` | ❌ Missing | SOLManager exists, needs CLI |
| `tools launch [tool]` | ❌ Missing | Need tool launcher |
| `ffdec [any ffdec command]` | ✅ Working | Via jar wrapper |
| `analysis scan/search` | ❌ Missing | Search engine exists |
| `network capture/decode` | ⚠️ Partial | Wireshark scripts exist |

---

## 📋 UI PANELS COMPLETION STATUS

### Panels That Exist But Are Incomplete

| Panel | File | Completion | Missing Features |
|-------|------|------------|------------------|
| **REToolsPanel** | `re_tools_panel.py` | 40% | ABC browser non-functional, structure viewer placeholder |
| **FlashBrowserPanel** | `flash_browser_panel.py` | 30% | No actual browser, just placeholder |
| **ProtocolPanel** | `protocol_panel.py` | 50% | No live capture, analysis incomplete |
| **DecompilerPanel** | `decompiler_panel.py` | 60% | Editor incomplete, no syntax highlighting |
| **CryptoPanel** | `crypto_panel.py` | 50% | XOR works, other algorithms incomplete |
| **TestingSuitePanel** | `testing_suite_panel.py` | 40% | Test runner placeholder |
| **SwarmPanel** | `swarm_panel.py` | 30% | Bot swarm not implemented |
| **MLPanel** | `ml_panel.py` | 20% | ML features placeholder only |
| **ExploitPanel** | `exploit_panel.py` | 40% | Exploits defined, execution incomplete |

### Panels Needed But Missing

| Panel | Purpose | Priority |
|-------|---------|----------|
| **FiddlerPanel** | Embedded Fiddler/network tab | **P1** |
| **dnSpyPanel** | .NET debugging panel | **P1** |
| **FlashVersionPanel** | Version selector | **P2** |
| **CLIConsolePanel** | Interactive CLI | **P2** |
| **ToolsHubPanel** | Central tool launcher | **P2** |

---

## 🎯 PRIORITIZED ACTION PLAN

### Phase 1: Tool Integration (Week 1) - CRITICAL

#### 1.1 Create Tool Launcher System
```python
# src/core/tool_launcher.py
- Launch external tools with proper paths
- Track running tool processes
- Inter-process communication
- Tool status monitoring
```

#### 1.2 FlashBrowser Tab Integration
- Create embedded browser panel OR external launcher
- SWF loading and control
- Account session management
- Real-time editing sync

#### 1.3 Fiddler Integration
- Launch Fiddler from UI
- Import/export sessions
- AMF traffic decoding integration
- Proxy configuration

#### 1.4 SWFTools Full Integration
- Complete wrapper for all SWFTools binaries
- Expose all features in UI
- CLI access for all functions

### Phase 2: CLI System (Week 1-2) - HIGH

#### 2.1 Implement CLI Entry Point
```python
# cli.py - Main CLI entry point
- argparse-based command parser
- All GUI features available via CLI
- JSON/text output formats
- Scriptable operations
```

#### 2.2 Tool CLI Commands
```bash
svony-cli tools launch flashbrowser
svony-cli tools launch fiddler
svony-cli tools launch dnspy [assembly]
svony-cli tools swftools swfdump <file>
```

#### 2.3 AI Assistant Integration
- Structured JSON responses
- Progress reporting
- Error codes and messages
- Batch operations support

### Phase 3: Panel Completion (Week 2-3) - HIGH

#### 3.1 REToolsPanel Completion
- Functional ABC browser
- Working SWF structure viewer
- Class hierarchy tree
- Constant pool viewer
- Symbol browser
- Binary inspector

#### 3.2 FlashBrowserPanel Completion
- Actual Flash player integration
- Side-by-side editing
- Asset injection
- Live reload

#### 3.3 ProtocolPanel Completion
- Live network capture
- AMF decoding
- Request/response editor
- Session replay

### Phase 4: Flash Version System (Week 2) - MEDIUM

#### 4.1 Version Selector
- Dropdown in toolbar
- Settings persistence
- Automatic detection
- Version comparison

#### 4.2 Compilation Target
- Select target Flash version
- Appropriate playerglobal.swc
- Compatibility warnings

### Phase 5: Polish & Testing (Week 3-4) - MEDIUM

#### 5.1 Event Handling Audit
- All buttons functional
- Menu items working
- Keyboard shortcuts
- Error handling

#### 5.2 Automated Tests
- Unit tests for core modules
- Integration tests for tools
- UI automation tests

---

## 📁 FILES TO CREATE/MODIFY

### New Files Needed

| File | Purpose |
|------|---------|
| `src/core/tool_launcher.py` | External tool management |
| `src/core/cli_handler.py` | CLI command processing |
| `src/ui/panels/fiddler_panel.py` | Fiddler integration |
| `src/ui/panels/dnspy_panel.py` | dnSpy integration |
| `src/ui/panels/tools_hub_panel.py` | Central tool launcher |
| `cli.py` | Main CLI entry point |
| `src/core/flash_version_manager.py` | Flash version handling |

### Files to Modify

| File | Changes |
|------|---------|
| `main.py` | Add tool tabs, version selector |
| `src/core/swf_tools.py` | Complete SWFTools wrapper |
| `src/ui/panels/re_tools_panel.py` | Complete all features |
| `src/ui/panels/flash_browser_panel.py` | Actual implementation |
| `src/core/config.py` | Tool paths, version settings |

---

## 🚀 IMMEDIATE NEXT STEPS

1. **Create `tool_launcher.py`** - Central tool management
2. **Create `cli.py`** - CLI entry point for AI assistants
3. **Complete SWFTools wrapper** - Full integration
4. **Add FlashBrowser tab** - Embedded or external
5. **Add Fiddler tab** - Network analysis
6. **Add version selector** - Flash version switching
7. **Complete REToolsPanel** - Make all features functional

---

## 📊 PROGRESS TRACKING

```
Tool Integration:     [████                                    ] 10%
CLI System:           [██████                                  ] 15%
Panel Completion:     [████████████████████████                ] 60%
Flash Versions:       [████████████████████████████████████████] 100%
Documentation:        [████████████████████████████████████████] 100%
Overall:              [████████████████████████████            ] 72%
```

---

**Last Updated:** January 11, 2026
