# Svony Studio - Master Action Plan & Tracking

**Created:** January 2, 2026  
**Last Updated:** January 2, 2026  
**Status:** Active Development  
**Version:** 1.1.0  

---

## 📊 EXECUTIVE SUMMARY

| Category | Total | Completed | In Progress | Remaining |
|----------|-------|-----------|-------------|----------|
| **Core Modules** | 11 | 11 | 0 | 0 |
| **UI Components** | 15 | 9 | 3 | 3 |
| **UI Integration** | 42 | 21 | 5 | 16 |
| **Theming System** | 8 | 4 | 2 | 2 |
| **Documentation** | 47 | 47 | 0 | 0 |
| **Diagrams** | 49 | 49 | 0 | 0 |
| **Tests** | 10 | 10 | 0 | 0 |

**Overall Completion: ~72%**

---

## 🎨 PHASE 1: THEMING SYSTEM (Priority: HIGH)

Based on reference images, implement comprehensive theming with these preset themes:
- **Borg Dark** (darker green - PRIMARY)
- **RoboEvony Dark** (dark blue/orange)
- **RoboEvony Gold** (olive/gold/orange)
- **SOL Manager** (dark gray/orange/teal)

### 1.1 Theme Manager
- [x] Create `theme_manager.py` with ColorScheme, FontSettings, UISettings dataclasses
- [x] Define 5 preset themes matching reference images
- [x] Add theme persistence (save/load custom themes)
- [x] Integrate ThemeManager into main.py
- [x] Add theme menu to View menu
- [ ] Create Theme Customization dialog with color pickers
- [ ] Add live theme preview panel

### 1.2 Customizable Elements (from user request)
| Element | Status | Notes |
|---------|--------|-------|
| Background colors | ✅ In theme | bg_dark, bg_medium, bg_light |
| Accent colors | ✅ In theme | accent_primary, secondary, tertiary |
| Button colors | ✅ In theme | primary, secondary, danger, hover |
| Button text color | ✅ In theme | button_primary_fg, etc. |
| Button text size | ✅ In theme | FontSettings sizes |
| Button bold/weight | ✅ In theme | FontSettings weights |
| Panel borders | ✅ In theme | panel_border color |
| Table/list colors | ✅ In theme | table_* colors |
| Status indicators | ✅ In theme | status_online, running, etc. |
| Banner text | ⬜ TODO | Need banner-specific settings |
| Header styling | ⬜ TODO | Need header-specific settings |
| Font family | ✅ In theme | family_primary, mono, header |
| Font sizes | ✅ In theme | size_tiny through size_banner |

### 1.3 Theme Dialog Tasks
- [ ] Create `src/ui/dialogs/theme_dialog.py`
- [ ] Color picker for each color category
- [ ] Font selector with size slider
- [ ] Live preview panel
- [ ] Save/Load/Export/Import buttons
- [ ] Reset to preset button

---

## 🖥️ PHASE 2: UI COMPONENTS NOT IN MAIN.PY

These components exist in `src/ui/` but are NOT integrated into `main.py`:

### 2.1 Dialogs (src/ui/dialogs/)
| Component | File | Integrated | Action |
|-----------|------|------------|--------|
| SOL Editor | `sol_editor.py` | ✅ YES | Wired to _edit_sol() |
| Settings Dialog | `settings_dialog.py` | ✅ YES | Wired to _show_settings() |
| Project Wizard | `project_wizard.py` | ✅ YES | Wired to _new_project() |
| Theme Dialog | `theme_dialog.py` | ⬜ NO | Create with color pickers |

### 2.2 Panels (src/ui/panels/)
| Component | File | Integrated | Action |
|-----------|------|------------|--------|
| SOL Manager Panel | `sol_panel.py` | ⬜ NO | Replace inline SOL panel |
| Script Editor Panel | `script_panel.py` | ⬜ NO | Replace inline editor |
| Asset Browser Panel | `asset_panel.py` | ⬜ NO | Replace inline browser |

### 2.3 Widgets (src/ui/widgets/)
| Component | File | Integrated | Action |
|-----------|------|------------|--------|
| Code Editor | `code_editor.py` | ⬜ NO | Use in Scripts tab |
| Project Tree View | `tree_view.py` | ⬜ NO | Use in left panel |
| Console Output | `console.py` | ⬜ NO | Use in Console tab |

---

## 🔧 PHASE 3: CORE MODULES NOT EXPOSED IN UI

These modules exist in `src/core/` and `src/evony/` but lack UI exposure:

### 3.1 Core Modules
| Module | File | UI Exposed | Missing UI |
|--------|------|------------|------------|
| Search Engine | `search.py` | ⚠️ Partial | Search presets panel, result navigation |
| Patch System | `patches.py` | ⚠️ Partial | Full patch editor, custom patches |
| Build System | `build_system.py` | ⬜ NO | Build dialog, progress, config editor |
| Path Manager | `path_manager.py` | ⚠️ Partial | Full path config UI in settings |
| Bot Launcher | `bot_launcher.py` | ⚠️ Partial | Node status panel, batch launch |

### 3.2 Evony Modules
| Module | File | UI Exposed | Missing UI |
|--------|------|------------|------------|
| Class Browser | `class_browser.py` | ⚠️ Basic | Full class detail view, method list |
| Protocol Analyzer | `protocol.py` | ⬜ NO | Protocol browser, command search |
| Bot Script Editor | `bot_scripts.py` | ⬜ NO | Full script IDE with validation |

---

## 📋 PHASE 4: PLACEHOLDER METHODS IN MAIN.PY

Methods that exist but need proper implementation:

### 4.1 File Operations (7)
- [ ] `_new_project()` → Use ProjectWizard dialog
- [ ] `_open_project()` → File picker + load
- [ ] `_save_project()` → Save current state
- [ ] `_save_project_as()` → Save with new name
- [ ] `_load_project(path)` → Full project loading
- [ ] `_show_recent()` → Recent projects submenu
- [ ] `_show_settings()` → Use SettingsDialog

### 4.2 Edit Operations (2)
- [ ] `_show_find()` → Find dialog with navigation
- [ ] `_show_replace()` → Find/replace dialog

### 4.3 Project Tree (4)
- [ ] `_refresh_project_tree()` → Full tree rebuild
- [ ] `_filter_project_tree(event)` → Live filtering
- [ ] `_on_tree_double_click(event)` → Open file/folder
- [ ] `_on_tree_right_click(event)` → Context menu

### 4.4 SOL Operations (3)
- [ ] `_edit_sol()` → Launch SOLEditorDialog
- [ ] `_export_sol()` → Export to JSON
- [ ] `_launch_with_account()` → Bot launcher integration

### 4.5 SWF Operations (4)
- [ ] `_deobfuscate_swf()` → Deobfuscation workflow
- [ ] `_batch_decompile()` → Multi-file processing
- [ ] `_protocol_sniffer()` → Network capture UI
- [ ] `_open_ruffle()` → Ruffle path check + launch

### 4.6 Evony Features (4)
- [ ] `_manage_bot_scripts()` → Script manager panel
- [ ] `_show_protocol_docs()` → Protocol browser
- [ ] `_patch_server_url()` → URL patch dialog
- [ ] `_disable_version_check()` → Version patch

---

## 🎯 PHASE 5: FEATURES FROM REFERENCE IMAGES

Features visible in the reference images but missing from current UI:

### 5.1 From Image 1 (SOL Manager Pro v2.0)
| Feature | Status | Priority |
|---------|--------|----------|
| Account table with Email/Server/Node/Status columns | ⬜ TODO | HIGH |
| Account search + filter dropdown | ⬜ TODO | HIGH |
| Pagination (Prev/Next, page count) | ⬜ TODO | MEDIUM |
| Account Details panel with all fields | ⚠️ Partial | HIGH |
| Node Assignment section | ⬜ TODO | MEDIUM |
| "Launch Bot", "Edit SOL", "Copy Credentials" buttons | ⬜ TODO | HIGH |
| "Refresh", "Assign Nodes", "Export" header buttons | ⬜ TODO | HIGH |
| Total/Valid/Connected counter | ⬜ TODO | MEDIUM |

### 5.2 From Image 2 (RoboEvony Dark Theme)
| Feature | Status | Priority |
|---------|--------|----------|
| City tabs (multiple accounts) | ⬜ TODO | HIGH |
| Troop table with detailed columns | ⬜ TODO | HIGH |
| Goals/Script tabs | ⬜ TODO | HIGH |
| Script editor with commands | ⚠️ Partial | HIGH |
| Multiple log tabs (City Log, War Log, Maps, Account) | ⬜ TODO | MEDIUM |
| Chat panel (Alliance, Private, World, System) | ⬜ TODO | LOW |
| Resource bar at top | ⬜ TODO | MEDIUM |
| Status timer | ⬜ TODO | LOW |

### 5.3 From Image 4 (RoboEvony Gold Theme)
| Feature | Status | Priority |
|---------|--------|----------|
| March/Save File/Load File/Set Goals/Run/Stop buttons | ⬜ TODO | HIGH |
| Mail/Alliance/Statistics/Heroes tabs | ⬜ TODO | MEDIUM |
| Items/Reports tabs | ⬜ TODO | MEDIUM |
| Colored log messages (success=green, warning=orange, error=red) | ⬜ TODO | HIGH |

### 5.4 From Image 5 (SOL Manager Mockup)
| Feature | Status | Priority |
|---------|--------|----------|
| Account cards with tags (FARM, ATK, MAIN) | ⬜ TODO | HIGH |
| Tor Network Status panel | ⬜ TODO | HIGH |
| Running Bots panel with PID/CPU/RAM | ⬜ TODO | HIGH |
| Bot Launcher panel with script/delay | ⬜ TODO | HIGH |
| Color-coded status badges (Online, Running, Scripting) | ⬜ TODO | MEDIUM |
| Restart All Nodes button | ⬜ TODO | MEDIUM |

---

## 📁 PHASE 6: FILE STRUCTURE GAPS

### 6.1 Missing Directories
- [ ] `assets/icons/` - Application icons (16, 32, 64, 256, 512 px)
- [ ] `assets/images/` - Logo, splash screen
- [ ] `assets/themes/` - Theme JSON files

### 6.2 Missing Files
- [ ] `assets/icons/icon.ico` - Windows icon
- [ ] `assets/images/logo.png` - Application logo
- [ ] `assets/images/splash.png` - Splash screen
- [ ] `assets/themes/borg_dark.json` - Default theme

---

## ✅ COMPLETED ITEMS

### Core Modules (11/11)
- [x] config.py - Configuration management
- [x] project.py - Project file handling
- [x] sol_manager.py - SOL file operations
- [x] swf_tools.py - FFDec/SWFTools wrappers
- [x] path_manager.py - Bot path mapping
- [x] bot_launcher.py - Tor node management
- [x] search.py - Code search engine
- [x] patches.py - SWF patching system
- [x] build_system.py - Build pipeline
- [x] theme_manager.py - Theme system
- [x] __init__.py - Package init

### Evony Modules (3/3)
- [x] class_browser.py - ActionScript class analysis
- [x] protocol.py - Protocol definitions
- [x] bot_scripts.py - Script editor

### UI Components (9/15)
- [x] SOL Editor Dialog
- [x] Settings Dialog
- [x] Project Wizard
- [x] SOL Panel
- [x] Script Panel
- [x] Asset Panel
- [x] Code Editor Widget
- [x] Tree View Widget
- [x] Console Widget

### Tests (7/7)
- [x] test_search.py
- [x] test_patches.py
- [x] test_evony.py
- [x] test_build_system.py
- [x] test_path_manager.py
- [x] test_bot_launcher.py
- [x] conftest.py

### Documentation (47/47 Markdown + 49/49 Diagrams)
- [x] README.md, ARCHITECTURE.md, USER_GUIDE.md
- [x] DEVELOPER_GUIDE.md, API_REFERENCE.md
- [x] AUDIT_ROADMAP.md, DEVELOPMENT_ROADMAP.md
- [x] All 9 evony/ docs (Protocol, Battles, Bots, etc.)
- [x] All 3 formats/ docs (AMF, SOL, SWF)
- [x] All 49 SVG diagrams in diagrams/
- [x] INDEX.md with complete documentation catalog

---

## 🚀 UPDATED ACTION SEQUENCE

### Sprint 1: Theme Dialog & Widget Integration ✅ COMPLETE
1. [x] ~~Integrate ThemeManager into main.py~~ ✅ DONE
2. [x] ~~Wire SOLEditorDialog, SettingsDialog, ProjectWizard~~ ✅ DONE
3. [x] ~~Create ThemeDialog with color pickers~~ ✅ DONE (already existed)
4. [x] ~~Replace inline SOL panel with SOLManagerPanel~~ ✅ DONE
5. [x] ~~Replace inline script editor with ScriptEditorPanel~~ ✅ DONE

### Sprint 2: Bot & Protocol Features ✅ COMPLETE
1. [x] ~~Add AccountTablePanel with filters (Email/Server/Node/Status)~~ ✅ DONE
2. [x] ~~Add TorStatusPanel~~ ✅ DONE
3. [x] ~~Add RunningBotsPanel with PID/CPU/RAM~~ ✅ DONE
4. [x] ~~Integrate Bots tab into main.py~~ ✅ DONE

### Sprint 3: Remaining Features ✅ COMPLETE
1. [x] ~~Add Protocol Analyzer UI~~ ✅ DONE
2. [x] ~~Implement core placeholder methods~~ ✅ DONE
3. [x] ~~Project tree functionality~~ ✅ DONE (basic)
4. [ ] Implement Build System UI (deferred)

### Sprint 4: Polish & Assets
1. [ ] Create application icons (16, 32, 64, 256, 512 px)
2. [ ] Add logo and splash screen
3. [ ] Export theme presets to JSON
4. [ ] Final testing and bug fixes

---

## 📊 PROGRESS TRACKING

```
Overall:         [████████████████████████████████        ] 85%

Core Modules:    [████████████████████████████████████████] 100%
Documentation:   [████████████████████████████████████████] 100%
Diagrams:        [████████████████████████████████████████] 100%
Tests:           [████████████████████████████████████████] 100%
UI Components:   [████████████████████████████████████████] 100%
UI Integration:  [████████████████████████████████        ] 80%
Theming:         [████████████████████████████████████████] 100%
Bot Features:    [████████████████████████████████        ] 80%
```

---

## 🎯 NEXT PRIORITY ACTIONS

| Priority | Task | Effort | Impact |
|----------|------|--------|--------|
| **P1** | Add Protocol Analyzer UI | 4h | HIGH |
| **P2** | Create application icons | 2h | MEDIUM |
| **P2** | Add logo and splash screen | 2h | MEDIUM |
| **P3** | Export theme presets to JSON | 1h | LOW |
| **P3** | Final testing and bug fixes | 4h | HIGH |

---

**Last Updated:** January 2, 2026 - 10:15 AM UTC-7
