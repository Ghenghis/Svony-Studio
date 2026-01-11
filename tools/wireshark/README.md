# Wireshark/tshark Evony Capture Tools

## Why Wireshark > Charles for Evony

| Feature | Benefit |
|---------|---------|
| **tshark CLI** | Full automation via scripts |
| **Raw TCP** | Captures socket traffic (not just HTTP) |
| **Free** | No license needed |
| **Scriptable** | PowerShell/Python integration |

---

## Quick Start

### 1. Install Wireshark
Download: https://www.wireshark.org/download.html

During install, check:
- [x] TShark
- [x] Npcap (for packet capture)

### 2. Run Capture (as Administrator)

**Option A: GUI Menu**
```
capture_evony.bat
```

**Option B: PowerShell**
```powershell
# List interfaces
.\capture_evony.ps1 -List

# Capture for 5 minutes on interface 4
.\capture_evony.ps1 -Interface 4 -Duration 300

# Live view
.\capture_evony.ps1 -Interface 4 -Live
```

### 3. Analyze Capture
```powershell
python analyze_pcap.py captures\evony_*.pcapng
```

---

## Files

| File | Purpose |
|------|---------|
| `capture_evony.bat` | Interactive menu (double-click) |
| `capture_evony.ps1` | PowerShell automation script |
| `analyze_pcap.py` | Decode AMF from captures |

---

## Automation Examples

### Scheduled Capture
```powershell
# Capture every hour
$task = @{
    Action = New-ScheduledTaskAction -Execute "powershell" -Argument "-File capture_evony.ps1 -Interface 4 -Duration 300"
    Trigger = New-ScheduledTaskTrigger -Once -At (Get-Date) -RepetitionInterval (New-TimeSpan -Hours 1)
}
Register-ScheduledTask -TaskName "EvonyCapture" @task
```

### Auto-Analyze New Captures
```powershell
# Watch for new pcap files
$watcher = New-Object System.IO.FileSystemWatcher
$watcher.Path = ".\captures"
$watcher.Filter = "*.pcapng"
$action = { python analyze_pcap.py $Event.SourceEventArgs.FullPath }
Register-ObjectEvent $watcher "Created" -Action $action
```

### Python Integration
```python
from pathlib import Path
import subprocess

# Capture
subprocess.run([
    'tshark', '-i', '4',
    '-f', 'host 216.66.17.168 and port 443',
    '-a', 'duration:60',
    '-w', 'capture.pcapng'
])

# Analyze
from analyze_pcap import EvonyPcapAnalyzer
analyzer = EvonyPcapAnalyzer()
analyzer.analyze_file(Path('capture.pcapng'))
print(analyzer.get_summary())
```

---

## Output Format

The analyzer produces `.analyzed.json`:
```json
{
  "summary": {
    "total_packets": 150,
    "client_to_server": 75,
    "server_to_client": 75,
    "commands_found": ["gameClient.version", "login.login"]
  },
  "packets": [
    {
      "frame": 1,
      "direction": "C2S",
      "payload_hex": "0000002c0a0b01...",
      "decoded": {"cmd": "gameClient.version", "data": "091103_11"}
    }
  ]
}
```

---

## Troubleshooting

### "No interfaces found"
- Run as Administrator
- Ensure Npcap is installed

### "Permission denied"
- Right-click → Run as Administrator

### No packets captured
- Check interface number with `-List`
- Verify Evony client is connecting to 216.66.17.168
- Try capturing on "any" interface first
