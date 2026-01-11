# Charles Proxy 5.0.1 Setup for Evony Traffic Capture

## Quick Setup

### 1. SSL Proxying (Required for port 443)

1. **Proxy > SSL Proxying Settings**
2. Click **Add** and enter:
   - Host: `*.evony.com`
   - Port: `443`
3. Add another entry:
   - Host: `216.66.17.*`
   - Port: `443`

### 2. Install Charles Root Certificate

**For Flash/Browser:**
1. **Help > SSL Proxying > Install Charles Root Certificate**
2. Install to Windows Certificate Store
3. Select "Trusted Root Certification Authorities"

**For Flash Player specifically:**
1. Open Flash Player Settings Manager
2. Add Charles proxy certificate to trusted

### 3. Focus Recording on Evony

1. **Proxy > Recording Settings**
2. **Include** tab > Add:
   - Host: `*.evony.com`
   - Port: `*`
3. Add another:
   - Host: `216.66.17.*`
   - Port: `*`

### 4. Configure Flash Player to Use Proxy

**Method A: System Proxy (Automatic)**
- Charles sets system proxy automatically
- Flash should use it

**Method B: Manual Flash Config**
1. Go to Flash Player Settings: `C:\Windows\System32\Macromed\Flash\`
2. Edit `mms.cfg` (create if not exists):
```
ProxyType=4
ProxyHTTP=127.0.0.1:8888
ProxyHTTPS=127.0.0.1:8888
```

---

## Capturing Traffic

### Start Capture
1. Start Charles Proxy
2. **Proxy > Start Recording** (Cmd+R / Ctrl+R)
3. Launch Evony client (Flash or browser)
4. Login with crazykiwi account

### What to Look For

| Traffic Type | Host | Description |
|--------------|------|-------------|
| Config | `cc2.evony.com/config.xml` | Server configuration |
| Game | `216.66.17.168:443` | Main game traffic |
| API | `user.evony.com` | Login/account API |
| CDN | `cdn.evony.com` | Assets |

### AMF Traffic Indicators
- Content-Type: `application/x-amf`
- Binary content starting with `0x00` or `0x0a`
- Requests to port 443 with binary bodies

---

## Exporting Captures

### For Analysis Script

**Option 1: JSON Export (Recommended)**
1. Select Evony traffic in Charles
2. **File > Export Session**
3. Choose **JSON Session File (.json)**
4. Save as `evony_capture.json`

**Option 2: XML Export**
1. **File > Export Session**
2. Choose **XML Session File (.xml)**

**Option 3: Charles Session**
1. **File > Save Session**
2. Saves as `.chls` file

### Run Analysis
```powershell
cd d:\svony_studio\tools\charles
python evony_capture.py evony_capture.json
```

---

## Troubleshooting

### Flash Not Using Proxy
1. Check Charles is set as System Proxy
2. Restart Flash/Browser after starting Charles
3. Try standalone Flash Player Projector

### SSL Errors
1. Ensure Charles root cert is installed
2. Check SSL Proxying is enabled for Evony hosts
3. Try disabling Windows Firewall temporarily

### No Traffic Captured
1. Verify Recording is enabled (red circle in toolbar)
2. Check Focus/Filter settings aren't excluding Evony
3. Try **Proxy > Windows Proxy** to ensure it's enabled

### AMF Not Decoding
- Charles has built-in AMF viewer
- Right-click request > **View as AMF**
- If not available, export and use our script

---

## Key Servers

| Server | IP | Port | Notes |
|--------|-----|------|-------|
| CC2 | 216.66.17.168 | 443 | Parapet server |
| CC1 | 216.66.17.167 | 443 | |
| NA1 | 216.66.17.35 | 443 | |
| User API | user.evony.com | 80/443 | Account services |

---

## After Capture

Once you have captured traffic:

1. Export to JSON
2. Run: `python evony_capture.py your_capture.json`
3. Check output files:
   - `.analyzed.json` - Decoded packets
   - `.full.json` - Complete session data
4. Look for:
   - Login command format
   - Packet structure (length prefix, AMF version)
   - Authentication flow
   - Command/response patterns
