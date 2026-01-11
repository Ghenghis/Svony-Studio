# ⬢ Svony Studio

<div align="center">

```
   ███████╗██╗   ██╗ ██████╗ ███╗   ██╗██╗   ██╗
   ██╔════╝██║   ██║██╔═══██╗████╗  ██║╚██╗ ██╔╝
   ███████╗██║   ██║██║   ██║██╔██╗ ██║ ╚████╔╝ 
   ╚════██║╚██╗ ██╔╝██║   ██║██║╚██╗██║  ╚██╔╝  
   ███████║ ╚████╔╝ ╚██████╔╝██║ ╚████║   ██║   
   ╚══════╝  ╚═══╝   ╚═════╝ ╚═╝  ╚═══╝   ╚═╝   
                    STUDIO
```

**"Resistance is Futile"**

*Evony Age II - Client & Bot Development Environment*

[![GitHub](https://img.shields.io/badge/GitHub-Ghenghis%2FSvony--Studio-green?style=for-the-badge&logo=github)](https://github.com/Ghenghis/Svony-Studio)
[![Version](https://img.shields.io/badge/Version-1.0.0-00ff00?style=for-the-badge)](https://github.com/Ghenghis/Svony-Studio/releases)
[![Python](https://img.shields.io/badge/Python-3.10+-00ff00?style=for-the-badge&logo=python)](https://python.org)

</div>

---

## ⬢ Overview

**Svony Studio** is a comprehensive development environment for Evony Age II client and bot modification. Named after the Borg collective, it assimilates all the tools you need into one unified workspace.

### Features

| Feature | Description |
|---------|-------------|
| **⬢ Collective (Project Explorer)** | Organize SWF files, patches, scripts, and accounts |
| **🔧 FFDec Integration** | Launch FFDec directly for advanced SWF editing |
| **🔑 Assimilated Drones (SOL Manager)** | Scan, edit, and manage Flash cookies (account data) |
| **📜 Directives (Bot Scripts)** | Syntax highlighting for bot scripting language |
| **🎨 Asset Browser** | View and export images, sounds, and fonts |
| **🔍 Pattern Scanner** | Find SharedObjects, network calls, and patterns |
| **⚡ Quick Patches** | One-click common modifications |
| **▶️ Integrated Runner** | Test SWFs with Flash Player or Ruffle |
| **⬢ Borg Mode** | Full automated analysis workflow |

---

## ⬢ Screenshots

*Coming soon - Screenshots of the Borg-themed interface*

---

## ⬢ Installation

### Requirements

- **Python 3.10+**
- **Java 8+** (for FFDec)
- **Windows 10/11** (primary), Linux/macOS (experimental)

### Quick Start

```powershell
# Clone the repository
git clone https://github.com/Ghenghis/Svony-Studio.git
cd Svony-Studio

# Create virtual environment
python -m venv .venv
.\.venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Launch Svony Studio
python main.py
```

Or use the launcher:

```powershell
.\run.ps1
```

### External Tools

Svony Studio integrates with these tools (auto-detected or manually configured):

| Tool | Purpose | Link |
|------|---------|------|
| **FFDec** | SWF decompilation & editing | [GitHub](https://github.com/jindrapetrik/jpexs-decompiler) |
| **SWFTools** | SWF analysis utilities | [swftools.org](https://www.swftools.org/) |
| **Ruffle** | Flash emulator | [ruffle.rs](https://ruffle.rs/) |
| **Flash Player 11** | Native SWF testing | Adobe Archive |

---

## ⬢ Usage

### Opening a Target (SWF)

1. Click **File > Open SWF** or press `Ctrl+O`
2. Select your SWF file (e.g., `EvonyClient.swf`, `AutoEvony2_NEW.swf`)
3. View analysis in the Overview tab
4. Click **🔧 Open in FFDec** for advanced editing

### Assimilating Accounts (SOL Files)

1. View the **🔑 Assimilated Drones** panel on the right
2. Click **Scan** to find all Evony accounts
3. Select an account to view details
4. Use **Edit** to modify, **Export** to save as JSON
5. Click **⬢ Assimilate** to launch bot with selected account

### Borg Mode

Borg Mode runs a complete analysis workflow automatically:

1. Load a target SWF
2. Click the **⬢** (Borg) button in the toolbar
3. Watch as the system:
   - Scans SharedObjects
   - Extracts network endpoints
   - Locates authentication code
   - Reports all findings

### Search Patterns

Use the **🔍 Search** tab with these presets:

| Preset | Pattern | Finds |
|--------|---------|-------|
| SharedObject | `SharedObject\|getLocal` | Saved data locations |
| Network | `URLLoader\|URLRequest\|send` | API calls |
| Crypto | `MD5\|SHA\|encrypt\|decrypt` | Encryption code |
| Login | `login\|password\|username` | Authentication |
| Server | `server\|serverIp\|\.php` | Server URLs |

---

## ⬢ Project Structure

```
Svony-Studio/
├── main.py                      # Application entry point
├── run.ps1                      # Windows launcher
├── requirements.txt             # Python dependencies
├── README.md                    # This file
├── LICENSE                      # MIT License
├── assets/
│   ├── icon.ico                 # Application icon
│   ├── logo.png                 # Logo artwork
│   └── splash.png               # Splash screen
├── src/
│   ├── __init__.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── project.py           # Project management
│   │   ├── swf_tools.py         # FFDec/SWFTools wrappers
│   │   ├── sol_manager.py       # SOL file handling
│   │   └── config.py            # Configuration
│   └── ui/
│       ├── __init__.py
│       └── (UI components)
├── projects/                    # User projects
└── docs/
    ├── ARCHITECTURE.md
    └── API.md
```

---

## ⬢ Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `Ctrl+O` | Open SWF |
| `Ctrl+S` | Save Project |
| `Ctrl+Shift+O` | Open Project |
| `F2` | Open FFDec |
| `F5` | Run SWF |
| `Ctrl+F` | Find |
| `Ctrl+H` | Replace |

---

## ⬢ Color Scheme

Svony Studio uses a Borg-inspired dark theme:

| Element | Color | Hex |
|---------|-------|-----|
| Background (Dark) | Black | `#0a0a0a` |
| Background (Medium) | Dark Gray | `#1a1a1a` |
| Accent (Primary) | Borg Green | `#00ff00` |
| Accent (Secondary) | Cyan | `#00ffff` |
| Text (Primary) | Light Gray | `#e0e0e0` |
| Text (Secondary) | Medium Gray | `#808080` |

---

## ⬢ Roadmap

### v1.0 (Current)
- [x] Borg-themed UI
- [x] FFDec integration
- [x] SOL file scanning
- [x] Project management
- [x] Search functionality
- [x] Borg Mode

### v1.1 (Planned)
- [ ] Full SOL editing
- [ ] Asset browser with thumbnails
- [ ] Bot script syntax highlighting
- [ ] Custom artwork/icons

### v2.0 (Future)
- [ ] Protocol analyzer
- [ ] Build system
- [ ] Plugin architecture
- [ ] FFDec fork integration

---

## ⬢ Contributing

Contributions to the Collective are welcome:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/assimilate-feature`)
3. Commit changes (`git commit -m 'Add new assimilation protocol'`)
4. Push to branch (`git push origin feature/assimilate-feature`)
5. Open a Pull Request

---

## ⬢ Credits

**Created by:** Borg (Ghenghis)

**Built with:**
- [FFDec](https://github.com/jindrapetrik/jpexs-decompiler) - SWF decompilation
- [Py3AMF](https://pypi.org/project/Py3AMF/) - SOL file parsing
- [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) - Modern UI
- [Ruffle](https://ruffle.rs/) - Flash emulation

---

## ⬢ License

MIT License - See [LICENSE](LICENSE) file.

---

<div align="center">

**⬢ "We are Svony. Your technological distinctiveness will be added to our own." ⬢**

*Resistance is futile.*

</div>
