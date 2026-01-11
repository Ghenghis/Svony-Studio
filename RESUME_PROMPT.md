# 🔄 RESUME PROMPT - Svony Studio v2.2

## 🎯 COMPLETE RE AUTOMATION FRAMEWORK

**Svony Studio** is a **Borg Swarm Agent-driven** reverse engineering platform with:
- **Authentication System**: Token validation, session management, multi-account
- **Anti-Cheat Evasion**: Rate limiting, behavior simulation, fingerprint rotation
- **Game Logic Engine**: Combat formulas, resource mechanics, edge cases, glitches
- **Full Protocol Extraction**: PacketTypeDetector, MITM Proxy, Protocol Analyzer
- **Complete Data Extraction**: Game State, Player Info, Map Data, Security Params
- **Real-time Crypto**: Bidirectional encrypt/decrypt with key rotation detection
- **Automated Injection**: Command crafting, validation, and injection
- **Borg Swarm RE Agents**: Capture, Decrypt, Analysis, Extract, Inject agents

---

## PROJECT CONTEXT

**Project**: Svony Studio v2.2  
**Location**: D:\svony_studio  
**Tests Passing**: 350+  
**Progress**: Phases 0-7 Complete, Phase 8 Advanced RE Framework 95%

---

## CURRENT STATE

**Active Phase**: 8 - Complete RE Automation Framework with Borg Swarm Agents

### ✅ Completed Core Modules

#### Real-Time Module (`src/realtime/`)
- **KeyVault** - Secure key storage from client/bot (XOR, AES, Blowfish, RSA, tokens)
- **CryptoEngine** - Bidirectional encrypt/decrypt with auto-cipher detection
- **ActionRecorder** - Record all UI interactions, export to bot scripts
- **PacketTypeDetector** - Classify packets, map command IDs, discover protocols
- **PacketInterceptor** - MITM proxy with SSL termination, packet logging
- **AuthManager** - Token validation, session management, multi-account login
- **AntiCheatManager** - Rate limiting, behavior profiles, fingerprint rotation

#### Extraction Module (`src/extraction/`)
- **GameStateExtractor** - Resources, troops, buildings, heroes, items
- **ProtocolAnalyzer** - Command structures, validation rules, error codes
- **SecurityExtractor** - Keys, salts, tokens, key rotation detection
- **GameLogicEngine** - Combat formulas, resource mechanics, edge cases, glitches

#### Borg RE Agents (`src/borg/re_agents/`)
- **CaptureAgent** - Per-account MITM proxy and packet logging
- **DecryptAgent** - Real-time decryption with KeyVault integration
- **AnalysisAgent** - Protocol analysis with PacketTypeDetector
- **ExtractAgent** - Data extraction to collective memory
- **InjectAgent** - Command building, encryption, and injection

### 🔄 Remaining
- AMF/JSON/XML Codec system (binary AMF parsing)
- Live RE Dashboard UI

---

## 📊 EXTRACTION CAPABILITIES

| Category | Data Extracted | Module |
|----------|----------------|--------|
| **Game State** | Resources, troops, buildings, tech | GameStateExtractor |
| **Player Info** | Profile, alliance, heroes, items | GameStateExtractor |
| **Map Data** | Coordinates, NPCs, valleys | GameStateExtractor |
| **Protocols** | Commands, parameters, validation | ProtocolAnalyzer |
| **Security** | Keys, salts, tokens, rotation | SecurityExtractor |
| **Packets** | Raw/decoded, direction, timing | PacketTypeDetector |

---

## 🤖 BORG SWARM RE PIPELINE

```
Account Login → CaptureAgent → DecryptAgent → AnalysisAgent → ExtractAgent
                    │                               │               │
                    ▼                               ▼               ▼
              Packet Logger                  PacketTypeDetector  Collective DB
                    │                               │               │
                    └───────────────────────────────┴───────────────┘
                                        │
                                        ▼
                                  InjectAgent → Crafted Commands → Server
```

---

## RESUME INSTRUCTIONS

Read these files in order:

1. `D:\svony_studio\PROJECT_STATE_UPDATED.json` - Current progress
2. `D:\svony_studio\docs\ADVANCED_RE_FRAMEWORK.md` - Full framework docs
3. `D:\svony_studio\docs\diagrams\RE_SWARM_ARCHITECTURE.svg` - Architecture diagram

Continue with remaining Phase 8 tasks.

---

## QUICK START

```
Read D:\svony_studio\docs\ADVANCED_RE_FRAMEWORK.md
Continue Phase 8: Build AMF Codec and Live RE Dashboard UI
Test all extraction modules with: pytest tests/test_realtime_module.py tests/test_extraction_module.py -v
```

---

## FILE STRUCTURE

```
src/
├── realtime/                    # Real-Time RE Core
│   ├── key_vault.py             ✅ Key management
│   ├── crypto_engine.py         ✅ Encrypt/decrypt
│   ├── action_recorder.py       ✅ UI recording
│   ├── packet_type_detector.py  ✅ Protocol classification
│   ├── packet_interceptor.py    ✅ MITM proxy
│   ├── auth_manager.py          ✅ Authentication/tokens
│   ├── anti_cheat.py            ✅ Anti-cheat evasion
│   └── amf_codec.py             ⏳ AMF encoding
│
├── extraction/                  # Data Extraction
│   ├── game_state_extractor.py  ✅ Game state
│   ├── protocol_analyzer.py     ✅ Command mapping
│   ├── security_extractor.py    ✅ Security params
│   └── game_logic.py            ✅ Game mechanics/edge cases
│
├── borg/re_agents/              # Borg RE Agents
│   ├── capture_agent.py         ✅ Traffic capture
│   ├── decrypt_agent.py         ✅ Decryption
│   ├── analysis_agent.py        ✅ Protocol analysis
│   ├── extract_agent.py         ✅ Data extraction
│   └── inject_agent.py          ✅ Command injection
│
├── flash/                       # Flash Asset Studio
│   ├── asset_library.py         ✅
│   ├── template_system.py       ✅
│   └── swf_patcher.py           ✅
│
└── docs/
    ├── ADVANCED_RE_FRAMEWORK.md ✅ Full documentation
    └── diagrams/
        └── RE_SWARM_ARCHITECTURE.svg ✅ Architecture diagram
```

---

## KEY COMMANDS

```python
# Start Borg RE Pipeline
from src.borg.re_agents import get_capture_agent, get_decrypt_agent, get_analysis_agent

capture = get_capture_agent("account_1")
decrypt = get_decrypt_agent()
analysis = get_analysis_agent()

capture.add_forward_callback(decrypt.submit_packet)
decrypt.add_output_callback(analysis.submit_packet)

capture.start()
decrypt.start()
analysis.start()

# Inject Command
from src.borg.re_agents import get_inject_agent
inject = get_inject_agent()
inject.start()
inject.inject_attack(city_id=123, target_x=100, target_y=200, troops={"archer": 10000})
```

---

*Generated: 2026-01-03T18:30:00Z*
