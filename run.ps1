<# Svony Studio - Run Script #>
<# "Resistance is Futile" #>

$ErrorActionPreference = "Stop"
$StudioRoot = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host ""
Write-Host "   ███████╗██╗   ██╗ ██████╗ ███╗   ██╗██╗   ██╗" -ForegroundColor Green
Write-Host "   ██╔════╝██║   ██║██╔═══██╗████╗  ██║╚██╗ ██╔╝" -ForegroundColor Green
Write-Host "   ███████╗██║   ██║██║   ██║██╔██╗ ██║ ╚████╔╝ " -ForegroundColor Green
Write-Host "   ╚════██║╚██╗ ██╔╝██║   ██║██║╚██╗██║  ╚██╔╝  " -ForegroundColor Green
Write-Host "   ███████║ ╚████╔╝ ╚██████╔╝██║ ╚████║   ██║   " -ForegroundColor Green
Write-Host "   ╚══════╝  ╚═══╝   ╚═════╝ ╚═╝  ╚═══╝   ╚═╝   " -ForegroundColor Green
Write-Host "                    STUDIO                       " -ForegroundColor Cyan
Write-Host ""
Write-Host '       "Resistance is Futile" - Borg            ' -ForegroundColor DarkGray
Write-Host ""

# Check for Python
$python = $null
foreach ($cmd in @("python", "python3", "py")) {
    try {
        $ver = & $cmd --version 2>&1
        if ($ver -match "Python 3\.") {
            $python = $cmd
            Write-Host "[ASSIMILATED] $ver" -ForegroundColor Green
            break
        }
    } catch {}
}

if (-not $python) {
    Write-Host "[RESISTANCE DETECTED] Python 3 not found. Install Python 3.10+" -ForegroundColor Red
    Write-Host "Download from: https://python.org" -ForegroundColor Yellow
    exit 1
}

# Check/create virtual environment
$venvPath = Join-Path $StudioRoot ".venv"
$venvPython = Join-Path $venvPath "Scripts\python.exe"

if (-not (Test-Path $venvPython)) {
    Write-Host "[ASSIMILATING] Creating virtual environment..." -ForegroundColor Yellow
    & $python -m venv $venvPath
    
    if (-not $?) {
        Write-Host "[FAILURE] Failed to create virtual environment" -ForegroundColor Red
        exit 1
    }
}

# Activate and check dependencies
Write-Host "[SCANNING] Checking dependencies..." -ForegroundColor Yellow

$requirementsPath = Join-Path $StudioRoot "requirements.txt"
if (Test-Path $requirementsPath) {
    # Check if customtkinter is installed
    $installed = & $venvPython -c "import customtkinter" 2>&1
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[ASSIMILATING] Installing dependencies..." -ForegroundColor Yellow
        & $venvPython -m pip install -r $requirementsPath --quiet
        
        if (-not $?) {
            Write-Host "[WARNING] Some dependencies may have failed. Continuing..." -ForegroundColor Yellow
        }
    }
}

# Check for FFDec
Write-Host "[SCANNING] Checking for FFDec..." -ForegroundColor Yellow
$ffdecPaths = @(
    "D:\EvonyToolKit\flash\tools\ffdec\ffdec.jar",
    "D:\EvonyToolKit\flash_toolkit_v2\tools\ffdec\ffdec.jar",
    "C:\Program Files\FFDec\ffdec.jar"
)
$ffdecFound = $false
foreach ($path in $ffdecPaths) {
    if (Test-Path $path) {
        Write-Host "[ASSIMILATED] FFDec found at $path" -ForegroundColor Green
        $ffdecFound = $true
        break
    }
}
if (-not $ffdecFound) {
    Write-Host "[WARNING] FFDec not found. Some features will be limited." -ForegroundColor Yellow
    Write-Host "Download from: https://github.com/jindrapetrik/jpexs-decompiler" -ForegroundColor DarkGray
}

# Run the application
Write-Host ""
Write-Host "[INITIATING] Starting Svony Studio..." -ForegroundColor Green
Write-Host "We are Svony. Your technological distinctiveness will be added to our own." -ForegroundColor DarkCyan
Write-Host ""

$mainScript = Join-Path $StudioRoot "main.py"
& $venvPython $mainScript

if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "[ERROR] Application exited with error code $LASTEXITCODE" -ForegroundColor Red
    Write-Host "Press any key to exit..."
    $null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
}
