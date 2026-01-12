"""
Svony Studio - Tool Launcher
Central management system for external tools integration.

Manages: FlashBrowser, dnSpy, Fiddler, OllyDbg, SWFTools, Wireshark, Charles
"""

import os
import subprocess
import shutil
import json
import threading
import time
from pathlib import Path
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass, field
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class ToolStatus(Enum):
    """Tool running status"""
    NOT_FOUND = "not_found"
    AVAILABLE = "available"
    RUNNING = "running"
    ERROR = "error"
    STOPPED = "stopped"


@dataclass
class ToolConfig:
    """Configuration for an external tool"""
    name: str
    executable: str
    description: str
    category: str
    args_template: List[str] = field(default_factory=list)
    working_dir: Optional[str] = None
    environment: Dict[str, str] = field(default_factory=dict)
    supports_cli: bool = True
    icon: str = "🔧"


@dataclass
class ToolProcess:
    """Tracks a running tool process"""
    tool_name: str
    process: subprocess.Popen
    started_at: float
    pid: int
    args: List[str]


class ToolLauncher:
    """
    Central tool launcher and manager.
    
    Provides unified access to all external tools:
    - FlashBrowser (CefFlashBrowser)
    - dnSpy (.NET decompiler/debugger)
    - Fiddler (HTTP debugger)
    - OllyDbg (x86 debugger)
    - SWFTools (SWF utilities)
    - Wireshark/tshark (network analysis)
    - Charles (HTTP proxy)
    """
    
    def __init__(self, project_root: Optional[str] = None):
        self.project_root = Path(project_root) if project_root else Path(__file__).parent.parent.parent
        self.tools_dir = self.project_root / "tools"
        self.resources_dir = self.project_root / "resources"
        
        # Running processes
        self._processes: Dict[str, ToolProcess] = {}
        self._lock = threading.Lock()
        
        # Event callbacks
        self._on_tool_start: List[Callable] = []
        self._on_tool_stop: List[Callable] = []
        self._on_tool_error: List[Callable] = []
        
        # Initialize tool configurations
        self._tools = self._init_tool_configs()
        
        # Scan for available tools
        self._scan_tools()
        
    def _init_tool_configs(self) -> Dict[str, ToolConfig]:
        """Initialize tool configurations"""
        return {
            "flashbrowser": ToolConfig(
                name="FlashBrowser",
                executable="CefFlashBrowser.exe",
                description="CEF-based Flash Player browser for running SWF files",
                category="flash",
                icon="🌐",
                supports_cli=True
            ),
            "dnspy": ToolConfig(
                name="dnSpy",
                executable="dnSpy.exe",
                description=".NET assembly debugger and decompiler",
                category="debugging",
                icon="🔬",
                supports_cli=True
            ),
            "dnspy_console": ToolConfig(
                name="dnSpy Console",
                executable="dnSpy.Console.exe",
                description="dnSpy command-line interface",
                category="debugging",
                icon="💻",
                supports_cli=True
            ),
            "fiddler": ToolConfig(
                name="Fiddler",
                executable="Fiddler.exe",
                description="HTTP/HTTPS debugging proxy",
                category="network",
                icon="🔍",
                supports_cli=False
            ),
            "ollydbg": ToolConfig(
                name="OllyDbg",
                executable="OLLYDBG.EXE",
                description="x86 debugger for Windows executables",
                category="debugging",
                icon="🐛",
                supports_cli=False
            ),
            "swfdump": ToolConfig(
                name="swfdump",
                executable="swfdump.exe",
                description="SWF file analysis and tag dumping",
                category="swftools",
                icon="📊",
                supports_cli=True
            ),
            "swfextract": ToolConfig(
                name="swfextract",
                executable="swfextract.exe",
                description="Extract resources from SWF files",
                category="swftools",
                icon="📦",
                supports_cli=True
            ),
            "swfcombine": ToolConfig(
                name="swfcombine",
                executable="swfcombine.exe",
                description="Combine multiple SWF files",
                category="swftools",
                icon="🔗",
                supports_cli=True
            ),
            "swfrender": ToolConfig(
                name="swfrender",
                executable="swfrender.exe",
                description="Render SWF to images",
                category="swftools",
                icon="🖼️",
                supports_cli=True
            ),
            "swfstrings": ToolConfig(
                name="swfstrings",
                executable="swfstrings.exe",
                description="Extract strings from SWF files",
                category="swftools",
                icon="📝",
                supports_cli=True
            ),
            "as3compile": ToolConfig(
                name="as3compile",
                executable="as3compile.exe",
                description="Compile ActionScript 3 to SWF",
                category="swftools",
                icon="⚙️",
                supports_cli=True
            ),
            "swfc": ToolConfig(
                name="swfc",
                executable="swfc.exe",
                description="SWF compiler from script",
                category="swftools",
                icon="🔨",
                supports_cli=True
            ),
            "wireshark": ToolConfig(
                name="Wireshark",
                executable="Wireshark.exe",
                description="Network protocol analyzer",
                category="network",
                icon="🦈",
                supports_cli=False
            ),
            "tshark": ToolConfig(
                name="tshark",
                executable="tshark.exe",
                description="Wireshark command-line interface",
                category="network",
                icon="💻",
                supports_cli=True
            ),
            "charles": ToolConfig(
                name="Charles",
                executable="Charles.exe",
                description="HTTP proxy and monitor",
                category="network",
                icon="🔌",
                supports_cli=False
            ),
            "ffdec": ToolConfig(
                name="FFDec",
                executable="ffdec.jar",
                description="JPEXS Free Flash Decompiler",
                category="flash",
                icon="⚡",
                supports_cli=True
            ),
            "ffdec_cli": ToolConfig(
                name="FFDec CLI",
                executable="ffdec-cli.jar",
                description="FFDec command-line interface",
                category="flash",
                icon="💻",
                supports_cli=True
            ),
        }
    
    def _scan_tools(self):
        """Scan for available tools and update paths"""
        self._tool_paths: Dict[str, Optional[Path]] = {}
        
        # Search locations for each tool
        search_paths = {
            "flashbrowser": [self.tools_dir / "FlashBrowser"],
            "dnspy": [self.tools_dir / "dnSpy"],
            "dnspy_console": [self.tools_dir / "dnSpy"],
            "fiddler": [self.tools_dir / "Fiddler"],
            "ollydbg": [self.tools_dir / "OllyDbg"],
            "swfdump": [self.tools_dir / "SWFTools"],
            "swfextract": [self.tools_dir / "SWFTools"],
            "swfcombine": [self.tools_dir / "SWFTools"],
            "swfrender": [self.tools_dir / "SWFTools"],
            "swfstrings": [self.tools_dir / "SWFTools"],
            "as3compile": [self.tools_dir / "SWFTools"],
            "swfc": [self.tools_dir / "SWFTools"],
            "wireshark": [
                self.tools_dir / "wireshark",
                Path(r"C:\Program Files\Wireshark"),
            ],
            "tshark": [
                self.tools_dir / "wireshark",
                Path(r"C:\Program Files\Wireshark"),
            ],
            "charles": [
                self.tools_dir / "charles",
                Path(r"C:\Program Files\Charles"),
            ],
            "ffdec": [self.resources_dir],
            "ffdec_cli": [self.resources_dir],
        }
        
        for tool_id, config in self._tools.items():
            self._tool_paths[tool_id] = None
            
            for search_dir in search_paths.get(tool_id, []):
                if not search_dir.exists():
                    continue
                    
                exe_path = search_dir / config.executable
                if exe_path.exists():
                    self._tool_paths[tool_id] = exe_path
                    logger.info(f"Found {config.name} at {exe_path}")
                    break
            
            if not self._tool_paths[tool_id]:
                # Try PATH
                which_result = shutil.which(config.executable)
                if which_result:
                    self._tool_paths[tool_id] = Path(which_result)
    
    def get_tool_status(self, tool_id: str) -> ToolStatus:
        """Get status of a tool"""
        if tool_id not in self._tools:
            return ToolStatus.NOT_FOUND
            
        if tool_id in self._processes:
            proc = self._processes[tool_id]
            if proc.process.poll() is None:
                return ToolStatus.RUNNING
            else:
                return ToolStatus.STOPPED
                
        if self._tool_paths.get(tool_id):
            return ToolStatus.AVAILABLE
            
        return ToolStatus.NOT_FOUND
    
    def get_tool_path(self, tool_id: str) -> Optional[Path]:
        """Get path to tool executable"""
        return self._tool_paths.get(tool_id)
    
    def get_available_tools(self) -> Dict[str, ToolConfig]:
        """Get all available (found) tools"""
        return {
            tid: config 
            for tid, config in self._tools.items() 
            if self._tool_paths.get(tid)
        }
    
    def get_tools_by_category(self, category: str) -> Dict[str, ToolConfig]:
        """Get tools filtered by category"""
        return {
            tid: config
            for tid, config in self._tools.items()
            if config.category == category and self._tool_paths.get(tid)
        }
    
    def launch(self, tool_id: str, args: Optional[List[str]] = None, 
               wait: bool = False, capture_output: bool = False) -> Optional[subprocess.CompletedProcess]:
        """
        Launch a tool.
        
        Args:
            tool_id: Tool identifier
            args: Command line arguments
            wait: Wait for process to complete
            capture_output: Capture stdout/stderr (only with wait=True)
            
        Returns:
            CompletedProcess if wait=True, None otherwise
        """
        if tool_id not in self._tools:
            raise ValueError(f"Unknown tool: {tool_id}")
            
        tool_path = self._tool_paths.get(tool_id)
        if not tool_path:
            raise FileNotFoundError(f"Tool not found: {tool_id}")
            
        config = self._tools[tool_id]
        cmd = self._build_command(tool_id, tool_path, args or [])
        
        working_dir = config.working_dir or str(tool_path.parent)
        
        logger.info(f"Launching {config.name}: {' '.join(cmd)}")
        
        try:
            if wait:
                result = subprocess.run(
                    cmd,
                    cwd=working_dir,
                    capture_output=capture_output,
                    text=True,
                    env={**os.environ, **config.environment}
                )
                return result
            else:
                process = subprocess.Popen(
                    cmd,
                    cwd=working_dir,
                    env={**os.environ, **config.environment},
                    stdout=subprocess.PIPE if capture_output else None,
                    stderr=subprocess.PIPE if capture_output else None,
                )
                
                with self._lock:
                    self._processes[tool_id] = ToolProcess(
                        tool_name=config.name,
                        process=process,
                        started_at=time.time(),
                        pid=process.pid,
                        args=args or []
                    )
                
                # Notify listeners
                for callback in self._on_tool_start:
                    try:
                        callback(tool_id, process.pid)
                    except Exception as e:
                        logger.error(f"Callback error: {e}")
                
                return None
                
        except Exception as e:
            logger.error(f"Failed to launch {config.name}: {e}")
            for callback in self._on_tool_error:
                try:
                    callback(tool_id, str(e))
                except Exception:
                    pass
            raise
    
    def _build_command(self, tool_id: str, tool_path: Path, args: List[str]) -> List[str]:
        """Build command line for tool"""
        if tool_path.suffix == ".jar":
            java = shutil.which("java")
            if not java:
                raise FileNotFoundError("Java not found. Required for JAR tools.")
            return [java, "-Xmx4g", "-jar", str(tool_path)] + args
        else:
            return [str(tool_path)] + args
    
    def stop(self, tool_id: str, force: bool = False) -> bool:
        """Stop a running tool"""
        with self._lock:
            if tool_id not in self._processes:
                return False
                
            proc = self._processes[tool_id]
            
            try:
                if force:
                    proc.process.kill()
                else:
                    proc.process.terminate()
                    
                proc.process.wait(timeout=5)
                
            except subprocess.TimeoutExpired:
                proc.process.kill()
                
            del self._processes[tool_id]
            
            for callback in self._on_tool_stop:
                try:
                    callback(tool_id)
                except Exception:
                    pass
                    
            return True
    
    def stop_all(self, force: bool = False):
        """Stop all running tools"""
        tool_ids = list(self._processes.keys())
        for tool_id in tool_ids:
            self.stop(tool_id, force)
    
    def is_running(self, tool_id: str) -> bool:
        """Check if tool is running"""
        return self.get_tool_status(tool_id) == ToolStatus.RUNNING
    
    def get_running_tools(self) -> Dict[str, ToolProcess]:
        """Get all running tools"""
        with self._lock:
            return {
                tid: proc 
                for tid, proc in self._processes.items()
                if proc.process.poll() is None
            }
    
    # Convenience methods for specific tools
    
    def launch_flashbrowser(self, swf_path: Optional[str] = None) -> None:
        """Launch FlashBrowser with optional SWF file"""
        args = [swf_path] if swf_path else []
        self.launch("flashbrowser", args)
    
    def launch_dnspy(self, assembly_path: Optional[str] = None) -> None:
        """Launch dnSpy with optional assembly"""
        args = [assembly_path] if assembly_path else []
        self.launch("dnspy", args)
    
    def launch_fiddler(self) -> None:
        """Launch Fiddler"""
        self.launch("fiddler")
    
    def launch_ollydbg(self, exe_path: Optional[str] = None) -> None:
        """Launch OllyDbg with optional executable"""
        args = [exe_path] if exe_path else []
        self.launch("ollydbg", args)
    
    def run_swfdump(self, swf_path: str, options: Optional[List[str]] = None) -> subprocess.CompletedProcess:
        """Run swfdump and return output"""
        args = (options or []) + [swf_path]
        return self.launch("swfdump", args, wait=True, capture_output=True)
    
    def run_swfextract(self, swf_path: str, output_dir: str, 
                       extract_type: str = "all") -> subprocess.CompletedProcess:
        """Extract resources from SWF"""
        args = ["-o", output_dir]
        if extract_type == "images":
            args.extend(["-P", swf_path])
        elif extract_type == "sounds":
            args.extend(["-m", swf_path])
        elif extract_type == "fonts":
            args.extend(["-F", swf_path])
        else:
            args.append(swf_path)
        return self.launch("swfextract", args, wait=True, capture_output=True)
    
    def run_swfstrings(self, swf_path: str) -> List[str]:
        """Extract strings from SWF"""
        result = self.launch("swfstrings", [swf_path], wait=True, capture_output=True)
        if result and result.returncode == 0:
            return result.stdout.splitlines()
        return []
    
    def run_ffdec_cli(self, args: List[str]) -> subprocess.CompletedProcess:
        """Run FFDec CLI command"""
        return self.launch("ffdec_cli", args, wait=True, capture_output=True)
    
    # Event registration
    
    def on_tool_start(self, callback: Callable[[str, int], None]):
        """Register callback for tool start events"""
        self._on_tool_start.append(callback)
    
    def on_tool_stop(self, callback: Callable[[str], None]):
        """Register callback for tool stop events"""
        self._on_tool_stop.append(callback)
    
    def on_tool_error(self, callback: Callable[[str, str], None]):
        """Register callback for tool error events"""
        self._on_tool_error.append(callback)
    
    def get_tool_info(self) -> Dict[str, Dict[str, Any]]:
        """Get comprehensive info about all tools"""
        info = {}
        for tool_id, config in self._tools.items():
            info[tool_id] = {
                "name": config.name,
                "description": config.description,
                "category": config.category,
                "icon": config.icon,
                "supports_cli": config.supports_cli,
                "path": str(self._tool_paths.get(tool_id)) if self._tool_paths.get(tool_id) else None,
                "status": self.get_tool_status(tool_id).value,
                "available": self._tool_paths.get(tool_id) is not None
            }
        return info
    
    def to_json(self) -> str:
        """Export tool info as JSON (for CLI/API)"""
        return json.dumps(self.get_tool_info(), indent=2)


# Singleton instance
_launcher: Optional[ToolLauncher] = None


def get_tool_launcher(project_root: Optional[str] = None) -> ToolLauncher:
    """Get or create the tool launcher singleton"""
    global _launcher
    if _launcher is None:
        _launcher = ToolLauncher(project_root)
    return _launcher
