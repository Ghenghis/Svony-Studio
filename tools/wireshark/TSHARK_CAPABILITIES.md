# tshark Integration - What It Does for Svony Studio

## Overview

tshark gives you **complete automation** for reverse engineering Evony protocols. It's the missing piece that connects our codecs to real game traffic.

---

## What tshark Enables

### 1. **Protocol Discovery** (What we need RIGHT NOW)
```
Problem:  Server doesn't respond to our AMF packets
Solution: Capture real client traffic to see exact packet format
```

### 2. **Real-Time Packet Analysis**
- Capture live game traffic
- Decode AMF packets automatically
- Discover new commands
- Log all communication

### 3. **Exploit Testing**
- Capture normal packets
- Modify and replay
- Test overflow values safely
- Validate exploits work

### 4. **Automation Pipeline**
```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│   tshark    │───▶│  AMF Codec  │───▶│  Exploiter  │───▶│   Results   │
│  (capture)  │    │  (decode)   │    │   (test)    │    │   (report)  │
└─────────────┘    └─────────────┘    └─────────────┘    └─────────────┘
```

---

## Integration with Svony Studio Codecs

| Codec | How tshark Helps |
|-------|------------------|
| **SOL Codec** | Extract credentials from captured auth packets |
| **ABC Codec** | Identify bytecode commands in traffic |
| **RTMP Codec** | Decode real-time messaging chunks |
| **SWF Codec** | Match traffic to decompiled client code |
| **Protocol Exploiter** | Feed real packet formats for injection |

---

## Automation Examples

### Capture + Auto-Analyze
```powershell
# One command captures and decodes everything
python tshark_integration.py
```

### Scheduled Protocol Monitoring
```powershell
# Run every hour, detect protocol changes
$task = {
    python tshark_integration.py --duration 300 --export protocol_$(Get-Date -f yyyyMMdd_HHmm).json
}
```

### Exploit Testing Pipeline
```python
from tshark_integration import TSharkIntegration

tshark = TSharkIntegration(interface=7, server='cc2')

# Capture login packet
tshark.start_capture()
# ... user logs in ...
tshark.stop_capture()

# Get the exact login packet format
login_cmd = tshark.discovered_commands.get('login.login')
print(f"Login format: {login_cmd.decoded_params}")

# Now we know the EXACT format the server expects!
```

---

## What We Gain

| Without tshark | With tshark |
|----------------|-------------|
| Guess packet format | See exact format |
| Manual testing | Automated capture |
| One-off analysis | Continuous monitoring |
| Blind exploit attempts | Data-driven exploits |

---

## Current Status

✅ **tshark installed** (Wireshark 4.6.2)  
✅ **Integration scripts created**  
✅ **All codecs ready**  
⏳ **Need to capture real traffic** ← YOU ARE HERE

---

## Next Step

Run this while logging into Evony:
```powershell
cd d:\svony_studio\tools\wireshark
python tshark_integration.py
```

This will:
1. Capture all Evony traffic
2. Decode AMF packets in real-time
3. Show exact command formats
4. Export protocol documentation

Then we fix our connection code to match the real protocol!
