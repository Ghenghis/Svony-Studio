# Evony Traffic Capture Script using tshark
# Fully automated - captures and decodes Evony packets
#
# Requirements: Wireshark installed (includes tshark)
# Run as Administrator for packet capture

param(
    [string]$Interface = "",
    [string]$OutputDir = ".\captures",
    [int]$Duration = 300,
    [string]$Server = "216.66.17.168",
    [switch]$List,
    [switch]$Live
)

$ErrorActionPreference = "Stop"

# Find tshark
$tsharkPaths = @(
    "C:\Program Files\Wireshark\tshark.exe",
    "C:\Program Files (x86)\Wireshark\tshark.exe",
    "$env:ProgramFiles\Wireshark\tshark.exe"
)

$tshark = $null
foreach ($path in $tsharkPaths) {
    if (Test-Path $path) {
        $tshark = $path
        break
    }
}

if (-not $tshark) {
    Write-Host "ERROR: tshark not found. Install Wireshark from https://www.wireshark.org" -ForegroundColor Red
    exit 1
}

Write-Host @"

╔═══════════════════════════════════════════════════════════════╗
║           EVONY TRAFFIC CAPTURE (tshark)                      ║
╠═══════════════════════════════════════════════════════════════╣
║  Server: $Server                                    
║  tshark: Found                                                ║
╚═══════════════════════════════════════════════════════════════╝

"@ -ForegroundColor Cyan

# List interfaces
if ($List) {
    Write-Host "Available Network Interfaces:" -ForegroundColor Yellow
    & $tshark -D
    Write-Host "`nUsage: .\capture_evony.ps1 -Interface <number>" -ForegroundColor Green
    exit 0
}

# Create output directory
if (-not (Test-Path $OutputDir)) {
    New-Item -ItemType Directory -Path $OutputDir | Out-Null
}

$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$pcapFile = Join-Path $OutputDir "evony_$timestamp.pcapng"
$jsonFile = Join-Path $OutputDir "evony_$timestamp.json"
$hexFile = Join-Path $OutputDir "evony_$timestamp.hex"

# Build capture filter for Evony
$captureFilter = "host $Server and port 443"

Write-Host "Capture Filter: $captureFilter" -ForegroundColor Gray
Write-Host "Output: $pcapFile" -ForegroundColor Gray
Write-Host "Duration: $Duration seconds" -ForegroundColor Gray
Write-Host ""

if ($Live) {
    # Live capture with immediate output
    Write-Host "=== LIVE CAPTURE MODE ===" -ForegroundColor Green
    Write-Host "Press Ctrl+C to stop`n"
    
    if ($Interface) {
        & $tshark -i $Interface -f $captureFilter -T fields -e frame.time -e ip.src -e ip.dst -e tcp.srcport -e tcp.dstport -e data.data -E separator="|"
    } else {
        Write-Host "ERROR: Specify interface with -Interface <number>" -ForegroundColor Red
        Write-Host "Run with -List to see available interfaces" -ForegroundColor Yellow
        exit 1
    }
} else {
    # Timed capture to file
    Write-Host "Starting capture for $Duration seconds..." -ForegroundColor Yellow
    Write-Host "Launch Evony client and login now!`n"
    
    if (-not $Interface) {
        Write-Host "No interface specified, capturing on all interfaces" -ForegroundColor Yellow
        $Interface = "any"
    }
    
    # Capture packets
    $captureArgs = @(
        "-i", $Interface,
        "-f", $captureFilter,
        "-a", "duration:$Duration",
        "-w", $pcapFile
    )
    
    Write-Host "Running: tshark $($captureArgs -join ' ')" -ForegroundColor Gray
    & $tshark @captureArgs
    
    if (Test-Path $pcapFile) {
        Write-Host "`n[+] Capture complete: $pcapFile" -ForegroundColor Green
        
        # Export to JSON
        Write-Host "[*] Exporting to JSON..." -ForegroundColor Yellow
        & $tshark -r $pcapFile -T json > $jsonFile
        Write-Host "[+] JSON export: $jsonFile" -ForegroundColor Green
        
        # Export hex payload
        Write-Host "[*] Extracting payload data..." -ForegroundColor Yellow
        & $tshark -r $pcapFile -T fields -e frame.number -e ip.src -e ip.dst -e tcp.srcport -e tcp.dstport -e tcp.payload -E separator="," > $hexFile
        Write-Host "[+] Hex export: $hexFile" -ForegroundColor Green
        
        # Quick stats
        Write-Host "`n=== CAPTURE STATS ===" -ForegroundColor Cyan
        & $tshark -r $pcapFile -q -z conv,tcp
        
        Write-Host "`n[*] Run analyzer:" -ForegroundColor Yellow
        Write-Host "    python analyze_pcap.py $pcapFile" -ForegroundColor White
    } else {
        Write-Host "ERROR: Capture failed" -ForegroundColor Red
    }
}
