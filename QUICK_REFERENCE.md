# 🚀 SVONY STUDIO - CRASH RECOVERY SYSTEM

## The Problem We Solved
When Claude chat crashes or hits token limits, you lose all context. This system saves your progress to files that survive crashes.

---

## 📁 Your Recovery Files

| File | Purpose |
|------|---------|
| `PROJECT_STATE.json` | **THE MASTER FILE** - All progress data in machine-readable format |
| `PROGRESS_TRACKER.md` | Visual checklist with checkboxes you can see |
| `RESUME_PROMPT.md` | Copy-paste this into a new chat to resume |
| `track.bat` | Easy commands without typing Python stuff |

---

## 🔥 WHEN CHAT CRASHES

### Step 1: Open a new chat

### Step 2: Paste this:
```
Read D:\svony_studio\PROJECT_STATE.json and D:\svony_studio\RESUME_PROMPT.md then continue the Svony Studio project from where we left off.
```

### Step 3: Claude reads the files and knows exactly where you were!

---

## 📋 EVERYDAY COMMANDS

### Double-click `track.bat` to regenerate progress files

### Or use these commands in PowerShell:

```powershell
# See current progress
cd D:\svony_studio
.\track.bat status

# Mark something complete
.\track.bat mark phase_0.stub_functions.protocol_sniffer_wiring

# Generate resume prompt
.\track.bat resume

# Open the progress tracker markdown
.\track.bat open

# Edit the JSON directly
.\track.bat edit
```

---

## 🎯 HOW TO MARK THINGS COMPLETE

### Phase Tasks (path format):
```
phase_X.task_name.item_name
```

Examples:
```powershell
.\track.bat mark phase_0.stub_functions.protocol_sniffer_wiring
.\track.bat mark phase_0.missing_imports.city_panel
.\track.bat mark phase_1.crypto_tab.wire_xor_decrypter
```

### Tools (path format):
```
tools.category.tool_name
```

Examples:
```powershell
.\track.bat mark tools.network.amf_decoder
.\track.bat mark tools.crypto.xor_decrypter
.\track.bat mark tools.automation.npc_farmer
```

---

## 🔄 WORKFLOW

1. **Start working** → Claude reads PROJECT_STATE.json
2. **Complete a task** → Tell Claude or run `track.bat mark X`
3. **JSON gets updated** → Progress saved to disk
4. **Chat crashes** → No problem!
5. **New chat** → Paste resume prompt
6. **Continue exactly where you left off**

---

## 📊 What Gets Tracked

### Phases (6 total)
- Phase 0: Emergency Fixes (stub functions, missing imports)
- Phase 1: Core Tabs (Crypto, Data Browser, RE Tools)
- Phase 2: Reverse Engineering Tools
- Phase 3: Theme System
- Phase 4: Testing Suite
- Phase 5: AI/ML Integration

### Tools (55 total)
- Network (12 tools)
- Automation (15 tools)
- Reverse Engineering (10 tools)
- Crypto (8 tools)
- Data (10 tools)

### Each item tracks:
- `done`: true/false
- `file`: which file to edit
- `priority`: critical/high/medium

---

## 💡 Pro Tips

1. **Always run `track.bat` before closing a chat** - ensures latest state is saved

2. **Keep RESUME_PROMPT.md handy** - it's your lifeline after a crash

3. **The JSON is the source of truth** - Markdown is just for viewing

4. **Tell Claude to update the JSON** after completing tasks:
   > "Mark phase_0.stub_functions.protocol_sniffer_wiring as done in PROJECT_STATE.json"

5. **Claude can read and update the JSON directly** - just ask!

---

## 🛟 Emergency Recovery

If something goes wrong:

1. Check `PROJECT_STATE.json` exists and isn't corrupted
2. Run `track.bat` to regenerate markdown files
3. If JSON is corrupted, there's a backup approach in the docs

---

*This system ensures you never lose progress again!*
