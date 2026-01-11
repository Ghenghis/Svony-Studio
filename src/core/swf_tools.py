"""
Evony SWF Studio - SWF Tools Wrappers
Provides CLI wrappers for FFDec, SWFTools, RABCDAsm, and Ruffle
"""

import os
import subprocess
import shutil
import json
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import struct


class FFDecWrapper:
    """Wrapper for JPEXS Free Flash Decompiler CLI"""
    
    def __init__(self, ffdec_path: Optional[str] = None):
        self.ffdec_path = ffdec_path or self._find_ffdec()
        self.java_path = shutil.which("java")
    
    @property
    def is_available(self) -> bool:
        """Check if FFDec is available and can be run"""
        if not self.ffdec_path:
            return False
        if self.ffdec_path.endswith(".jar") and not self.java_path:
            return False
        return Path(self.ffdec_path).exists()
        
    def _find_ffdec(self) -> Optional[str]:
        """Auto-discover FFDec installation"""
        # Get the project root directory
        project_root = Path(__file__).parent.parent.parent
        
        search_paths = [
            # Project resources folder (bundled FFDec)
            str(project_root / "resources"),
            # User toolkit paths
            r"D:\EvonyToolKit\tools\ffdec_22.0.2",
            r"D:\EvonyToolKit\tools\ffdec",
            r"D:\EvonyToolKit\flash\tools\ffdec",
            r"D:\EvonyToolKit\flash_toolkit_v2\tools\ffdec",
            r"D:\Evony_from_CentOS\2_Tools\swf_tools",
            r"D:\evony\roboevony_exe\swf_tools",
            # Common installation paths
            r"C:\Program Files\FFDec",
            r"C:\Program Files (x86)\FFDec",
            os.path.expanduser(r"~\AppData\Local\FFDec"),
            # Linux/Mac
            "/opt/ffdec",
            os.path.expanduser("~/ffdec"),
        ]
        
        for path in search_paths:
            # Check for JAR first (preferred for cross-platform)
            jar = Path(path) / "ffdec.jar"
            if jar.exists():
                return str(jar)
            
            # Check for executables and scripts
            for ext in [".exe", ".bat", ".cmd", ".sh", ""]:
                script = Path(path) / f"ffdec{ext}"
                if script.exists():
                    return str(script)
                    
        return None
        
    def _build_cmd(self, args: List[str]) -> List[str]:
        """Build command with proper Java invocation"""
        if not self.ffdec_path:
            raise FileNotFoundError("FFDec not found. Please configure the path.")
            
        if self.ffdec_path.endswith(".jar"):
            if not self.java_path:
                raise FileNotFoundError("Java not found. FFDec requires Java.")
            return [self.java_path, "-Xmx4g", "-jar", self.ffdec_path] + args
        else:
            return [self.ffdec_path] + args
            
    def launch_gui(self, swf_path: Optional[str] = None):
        """Launch FFDec GUI"""
        args = []
        if swf_path:
            args.append(swf_path)
            
        cmd = self._build_cmd(args)
        subprocess.Popen(cmd)
        
    def export_scripts(self, swf_path: str, output_dir: str, 
                       format: str = "as") -> subprocess.CompletedProcess:
        """Export all scripts from SWF
        
        Args:
            swf_path: Path to SWF file
            output_dir: Directory to export scripts to
            format: Export format (as, pcode, hex, pcodehex, constantpool)
        """
        os.makedirs(output_dir, exist_ok=True)
        
        cmd = self._build_cmd([
            "-export", "script",
            "-format", f"script:{format}",
            output_dir,
            swf_path
        ])
        
        return subprocess.run(cmd, capture_output=True, text=True)
        
    def export_images(self, swf_path: str, output_dir: str,
                      format: str = "png") -> subprocess.CompletedProcess:
        """Export all images from SWF"""
        os.makedirs(output_dir, exist_ok=True)
        
        cmd = self._build_cmd([
            "-export", "image",
            "-format", f"image:{format}",
            output_dir,
            swf_path
        ])
        
        return subprocess.run(cmd, capture_output=True, text=True)
        
    def export_sounds(self, swf_path: str, output_dir: str) -> subprocess.CompletedProcess:
        """Export all sounds from SWF"""
        os.makedirs(output_dir, exist_ok=True)
        
        cmd = self._build_cmd([
            "-export", "sound",
            output_dir,
            swf_path
        ])
        
        return subprocess.run(cmd, capture_output=True, text=True)
        
    def export_all(self, swf_path: str, output_dir: str) -> subprocess.CompletedProcess:
        """Export everything from SWF"""
        os.makedirs(output_dir, exist_ok=True)
        
        cmd = self._build_cmd([
            "-export", "all",
            output_dir,
            swf_path
        ])
        
        return subprocess.run(cmd, capture_output=True, text=True)
        
    def search(self, swf_path: str, pattern: str, 
               case_sensitive: bool = False,
               regex: bool = False) -> List[Dict]:
        """Search for text in SWF scripts
        
        Returns list of matches with file, line, and context
        """
        args = ["-cli", "-search", pattern, swf_path]
        
        if not case_sensitive:
            args.insert(2, "-ignorecase")
        if regex:
            args.insert(2, "-regexp")
            
        cmd = self._build_cmd(args)
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        # Parse results
        matches = []
        for line in result.stdout.splitlines():
            # FFDec outputs: "path/script.as:line: matched text"
            match = re.match(r'^(.+?):(\d+):\s*(.*)$', line)
            if match:
                matches.append({
                    "file": match.group(1),
                    "line": int(match.group(2)),
                    "context": match.group(3)
                })
                
        return matches
        
    def deobfuscate(self, swf_path: str, output_path: str) -> subprocess.CompletedProcess:
        """Deobfuscate SWF"""
        cmd = self._build_cmd([
            "-deobfuscate",
            swf_path,
            output_path
        ])
        
        return subprocess.run(cmd, capture_output=True, text=True)
        
    def replace_script(self, swf_path: str, script_path: str, 
                       replacement_path: str, output_path: str) -> subprocess.CompletedProcess:
        """Replace a script in SWF"""
        cmd = self._build_cmd([
            "-replace",
            swf_path,
            output_path,
            script_path,
            replacement_path
        ])
        
        return subprocess.run(cmd, capture_output=True, text=True)
        

class SWFToolsWrapper:
    """Wrapper for SWFTools utilities"""
    
    def __init__(self, tools_path: Optional[str] = None):
        self.tools_path = tools_path or self._find_swftools()
        
    def _find_swftools(self) -> Optional[str]:
        """Find SWFTools installation"""
        search_paths = [
            r"D:\EvonyToolKit\flash\tools\swftools",
            r"D:\EvonyToolKit\flash_toolkit_v2\tools\swftools",
            r"C:\Program Files\SWFTools",
            r"C:\SWFTools",
            "/usr/bin",
            "/usr/local/bin",
        ]
        
        for path in search_paths:
            swfdump = Path(path) / "swfdump.exe"
            if not swfdump.exists():
                swfdump = Path(path) / "swfdump"
            if swfdump.exists():
                return str(Path(path))
                
        # Check PATH
        if shutil.which("swfdump"):
            return os.path.dirname(shutil.which("swfdump"))
            
        return None
        
    def _get_tool(self, name: str) -> str:
        """Get full path to a tool"""
        if self.tools_path:
            for ext in [".exe", ""]:
                tool = Path(self.tools_path) / f"{name}{ext}"
                if tool.exists():
                    return str(tool)
                    
        # Try PATH
        tool = shutil.which(name)
        if tool:
            return tool
            
        raise FileNotFoundError(f"{name} not found")
        
    def get_swf_info(self, swf_path: str) -> Dict:
        """Get detailed SWF information"""
        info = {
            "filename": os.path.basename(swf_path),
            "size": self._format_size(os.path.getsize(swf_path)),
        }
        
        # Read header directly
        with open(swf_path, "rb") as f:
            header = f.read(8)
            
        # Parse signature
        sig = header[:3].decode('ascii', errors='ignore')
        if sig == "FWS":
            info["compression"] = "Uncompressed"
        elif sig == "CWS":
            info["compression"] = "ZLIB compressed"
        elif sig == "ZWS":
            info["compression"] = "LZMA compressed"
        else:
            info["compression"] = "Unknown"
            
        # SWF version
        info["version"] = f"Flash {header[3]}"
        
        # File length
        file_length = struct.unpack("<I", header[4:8])[0]
        info["uncompressed_size"] = self._format_size(file_length)
        
        # Try to get more info with swfdump
        try:
            tool = self._get_tool("swfdump")
            result = subprocess.run(
                [tool, "-X", swf_path],
                capture_output=True, text=True, timeout=30
            )
            
            if result.returncode == 0:
                output = result.stdout
                
                # Parse dimensions
                width_match = re.search(r'-X\s+(\d+)', output)
                height_match = re.search(r'-Y\s+(\d+)', output)
                if width_match and height_match:
                    info["dimensions"] = f"{width_match.group(1)}x{height_match.group(1)}"
                    
                # Parse framerate
                rate_match = re.search(r'-r\s+([\d.]+)', output)
                if rate_match:
                    info["framerate"] = f"{rate_match.group(1)} fps"
                    
            # Count objects
            result = subprocess.run(
                [tool, "-t", swf_path],
                capture_output=True, text=True, timeout=60
            )
            
            if result.returncode == 0:
                output = result.stdout
                
                # Count different tag types
                info["script_count"] = str(output.count("DoABC") + output.count("DoAction"))
                info["image_count"] = str(output.count("DefineBits"))
                info["sound_count"] = str(output.count("DefineSound"))
                
        except Exception:
            # Fallback values
            info.setdefault("dimensions", "-")
            info.setdefault("framerate", "-")
            info.setdefault("script_count", "-")
            info.setdefault("image_count", "-")
            info.setdefault("sound_count", "-")
            
        return info
        
    def extract_strings(self, swf_path: str) -> List[str]:
        """Extract all strings from SWF"""
        try:
            tool = self._get_tool("swfstrings")
            result = subprocess.run(
                [tool, swf_path],
                capture_output=True, text=True, timeout=60
            )
            
            if result.returncode == 0:
                return result.stdout.splitlines()
                
        except Exception:
            pass
            
        return []
        
    def dump_structure(self, swf_path: str, output_path: str):
        """Dump SWF structure to file"""
        try:
            tool = self._get_tool("swfdump")
            result = subprocess.run(
                [tool, "-a", swf_path],
                capture_output=True, text=True, timeout=120
            )
            
            with open(output_path, "w") as f:
                f.write(result.stdout)
                
            return True
            
        except Exception:
            return False
            
    def _format_size(self, size: int) -> str:
        """Format size in bytes to human readable"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} TB"


class RABCDAsmWrapper:
    """Wrapper for RABCDAsm bytecode tools"""
    
    def __init__(self, tools_path: Optional[str] = None):
        self.tools_path = tools_path or self._find_rabcdasm()
        
    def _find_rabcdasm(self) -> Optional[str]:
        """Find RABCDAsm installation"""
        search_paths = [
            r"D:\EvonyToolKit\flash\tools\rabcdasm",
            r"D:\EvonyToolKit\flash_toolkit_v2\tools\rabcdasm",
            r"C:\RABCDAsm",
        ]
        
        for path in search_paths:
            if Path(path).exists():
                return path
                
        return None
        
    def _get_tool(self, name: str) -> str:
        """Get full path to a tool"""
        if self.tools_path:
            tool = Path(self.tools_path) / f"{name}.exe"
            if tool.exists():
                return str(tool)
            tool = Path(self.tools_path) / name
            if tool.exists():
                return str(tool)
                
        raise FileNotFoundError(f"{name} not found")
        
    def decompress_swf(self, swf_path: str, output_path: str) -> bool:
        """Decompress SWF to raw format"""
        try:
            tool = self._get_tool("swfdecompress")
            subprocess.run([tool, swf_path, output_path], check=True)
            return True
        except Exception:
            return False
            
    def compress_swf(self, swf_path: str, output_path: str, lzma: bool = True) -> bool:
        """Compress SWF"""
        try:
            tool_name = "swflzmacompress" if lzma else "swfzlibcompress"
            tool = self._get_tool(tool_name)
            subprocess.run([tool, swf_path, output_path], check=True)
            return True
        except Exception:
            return False
            
    def export_abc(self, swf_path: str, output_dir: str) -> bool:
        """Export ABC bytecode from SWF"""
        try:
            tool = self._get_tool("abcexport")
            subprocess.run([tool, swf_path], cwd=output_dir, check=True)
            return True
        except Exception:
            return False
            
    def disassemble_abc(self, abc_path: str) -> bool:
        """Disassemble ABC to text format"""
        try:
            tool = self._get_tool("rabcdasm")
            subprocess.run([tool, abc_path], check=True)
            return True
        except Exception:
            return False
            
    def assemble_abc(self, asm_path: str) -> bool:
        """Assemble text to ABC"""
        try:
            tool = self._get_tool("rabcasm")
            subprocess.run([tool, asm_path], check=True)
            return True
        except Exception:
            return False
            
    def replace_abc(self, swf_path: str, abc_index: int, 
                    abc_path: str, output_path: str) -> bool:
        """Replace ABC in SWF"""
        try:
            tool = self._get_tool("abcreplace")
            subprocess.run([tool, swf_path, str(abc_index), abc_path, output_path], check=True)
            return True
        except Exception:
            return False


class RuffleWrapper:
    """Wrapper for Ruffle Flash emulator"""
    
    def __init__(self, ruffle_path: Optional[str] = None):
        self.ruffle_path = ruffle_path or self._find_ruffle()
        
    def _find_ruffle(self) -> Optional[str]:
        """Find Ruffle installation"""
        search_paths = [
            r"D:\EvonyToolKit\flash\tools\ruffle",
            r"D:\EvonyToolKit\flash_toolkit_v2\tools\ruffle",
            r"C:\Ruffle",
            os.path.expanduser("~\\Ruffle"),
        ]
        
        for path in search_paths:
            for name in ["ruffle.exe", "ruffle_desktop.exe", "ruffle"]:
                exe = Path(path) / name
                if exe.exists():
                    return str(exe)
                    
        return None
        
    def run(self, swf_path: str):
        """Run SWF in Ruffle"""
        if not self.ruffle_path:
            raise FileNotFoundError("Ruffle not found")
            
        subprocess.Popen([self.ruffle_path, swf_path])
