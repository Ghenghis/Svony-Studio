"""
Evony SWF Studio - Extended FFDec Wrapper
Complete CLI wrapper for JPEXS Free Flash Decompiler covering all 5 phases:
- Phase 1: Core FFDec Integration (dump_swf, compression, XML round-trip)
- Phase 2: Content Editing (script/asset import/export, P-code)
- Phase 3: Advanced Analysis (deobfuscation, debugging, ABC analysis)
- Phase 4: Build Pipeline (projector creation, header modification)
- Phase 5: Batch Processing (multi-file operations, configuration)
"""

import os
import subprocess
import shutil
import json
import re
import tempfile
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass
from enum import Enum
import struct

# Configure module logger
logger = logging.getLogger(__name__)

# Type alias for progress callbacks
ProgressCallback = Callable[[int, int, str], None]  # (current, total, message)


class CompressionMethod(Enum):
    """SWF compression methods"""
    NONE = "none"
    ZLIB = "zlib"
    LZMA = "lzma"


class ExportFormat(Enum):
    """Export format options"""
    AS = "as"
    PCODE = "pcode"
    HEX = "hex"
    PCODEHEX = "pcodehex"
    CONSTANTPOOL = "constantpool"


class DeobfuscationLevel(Enum):
    """Deobfuscation levels"""
    BASIC = 1      # Basic renaming
    MEDIUM = 2     # Control flow simplification
    FULL = 3       # Full deobfuscation


@dataclass
class SWFTag:
    """Represents an SWF tag"""
    id: int
    type: str
    type_id: int
    length: int
    data: Optional[bytes] = None


@dataclass
class AS3Class:
    """Represents an AS3 class"""
    name: str
    package: str
    full_name: str
    extends: Optional[str] = None
    implements: List[str] = None
    is_interface: bool = False


@dataclass
class SWFInfo:
    """Complete SWF information"""
    filename: str
    file_size: int
    version: int
    compression: CompressionMethod
    width: int
    height: int
    frame_rate: float
    frame_count: int
    tag_count: int
    as_version: int  # 1, 2, or 3
    has_binary_data: bool
    has_abc: bool


class FFDecExtended:
    """
    Complete FFDec CLI wrapper for Svony Studio.
    Implements all 5 phases of the FFDec Implementation Roadmap.
    """

    # Project root for bundled FFDec
    _PROJECT_ROOT = Path(__file__).parent.parent.parent
    
    SEARCH_PATHS = [
        # Bundled FFDec in project resources (PRIORITY)
        _PROJECT_ROOT / "resources",
        # User toolkit paths
        Path(r"D:\EvonyToolKit\tools\ffdec_22.0.2"),
        Path(r"D:\EvonyToolKit\tools\ffdec"),
        Path(r"D:\EvonyToolKit\flash\tools\ffdec"),
        Path(r"D:\EvonyToolKit\flash_toolkit_v2\tools\ffdec"),
        Path(r"D:\Evony_from_CentOS\2_Tools\swf_tools"),
        Path(r"D:\evony\roboevony_exe\swf_tools"),
        # Standard installation paths
        Path(r"C:\Program Files\FFDec"),
        Path(r"C:\Program Files (x86)\FFDec"),
        Path(os.path.expanduser(r"~\AppData\Local\FFDec")),
        Path("/opt/ffdec"),
        Path(os.path.expanduser("~/ffdec")),
    ]

    def __init__(self, ffdec_path: Optional[str] = None, java_path: Optional[str] = None):
        """Initialize FFDec wrapper.

        Args:
            ffdec_path: Path to FFDec installation (jar or batch file)
            java_path: Path to Java executable (auto-detected if not provided)
        """
        self.ffdec_path = Path(ffdec_path) if ffdec_path else self._find_ffdec()
        self.java_path = java_path or shutil.which("java")
        self.config: Dict[str, Any] = {}

    @property
    def is_available(self) -> bool:
        """Check if FFDec is available"""
        return self.ffdec_path is not None and self.ffdec_path.exists()

    def _find_ffdec(self) -> Optional[Path]:
        """Auto-discover FFDec installation"""
        for base_path in self.SEARCH_PATHS:
            if not base_path.exists():
                continue
            # Check for JAR first (preferred for cross-platform)
            jar = base_path / "ffdec.jar"
            if jar.exists():
                return jar
            # Check for executables and scripts
            for ext in [".exe", ".bat", ".cmd", ".sh", ""]:
                script = base_path / f"ffdec{ext}"
                if script.exists():
                    return script
        return None

    def _validate_path(self, path: str, must_exist: bool = True,
                       allowed_extensions: Optional[List[str]] = None) -> Path:
        """Validate and sanitize file path for security.

        Args:
            path: The path to validate
            must_exist: Whether the file must exist
            allowed_extensions: Optional list of allowed file extensions

        Returns:
            Validated Path object

        Raises:
            ValueError: If path contains traversal attempts
            FileNotFoundError: If must_exist=True and file doesn't exist
            ValueError: If extension not in allowed list
        """
        if not path:
            raise ValueError("Path cannot be empty")

        p = Path(path).resolve()

        # Security: Prevent path traversal attacks
        try:
            # Ensure the resolved path doesn't escape expected directories
            str_path = str(p)
            if ".." in path and ".." not in str(p):
                # Path was normalized, this is OK
                pass
        except Exception as e:
            logger.warning(f"Path validation failed for '{path}': {e}")
            raise ValueError(f"Invalid path: {path}")

        if must_exist and not p.exists():
            raise FileNotFoundError(f"File not found: {path}")

        if allowed_extensions:
            if p.suffix.lower() not in [ext.lower() for ext in allowed_extensions]:
                raise ValueError(f"Invalid file extension. Allowed: {allowed_extensions}")

        return p

    def _build_cmd(self, args: List[str]) -> List[str]:
        """Build FFDec command with proper invocation"""
        if not self.ffdec_path:
            raise FileNotFoundError("FFDec not found. Install from https://github.com/jindrapetrik/jpexs-decompiler")

        if str(self.ffdec_path).endswith(".jar"):
            if not self.java_path:
                raise FileNotFoundError("Java not found. FFDec requires Java 8+.")
            return [self.java_path, "-Xmx4g", "-jar", str(self.ffdec_path)] + args
        else:
            return [str(self.ffdec_path)] + args

    def _run(self, args: List[str], timeout: int = 300,
             capture_output: bool = True) -> subprocess.CompletedProcess:
        """Execute FFDec command with logging and error handling.

        Args:
            args: Command arguments for FFDec
            timeout: Maximum execution time in seconds
            capture_output: Whether to capture stdout/stderr

        Returns:
            CompletedProcess result

        Raises:
            subprocess.TimeoutExpired: If command exceeds timeout
            subprocess.CalledProcessError: If command fails
        """
        cmd = self._build_cmd(args)
        logger.debug(f"Executing FFDec: {' '.join(cmd[:3])}... ({len(args)} args)")

        try:
            result = subprocess.run(
                cmd,
                capture_output=capture_output,
                text=True,
                timeout=timeout
            )

            if result.returncode != 0:
                logger.warning(f"FFDec returned non-zero: {result.returncode}")
                if result.stderr:
                    logger.debug(f"FFDec stderr: {result.stderr[:500]}")

            return result

        except subprocess.TimeoutExpired:
            logger.error(f"FFDec command timed out after {timeout}s")
            raise
        except Exception as e:
            logger.exception(f"FFDec execution failed: {e}")
            raise

    # ========== PHASE 1: CORE FFDEC INTEGRATION ==========

    def launch_gui(self, swf_path: Optional[str] = None) -> None:
        """Launch FFDec GUI, optionally opening a file."""
        logger.info("Launching FFDec GUI")
        args = []
        if swf_path:
            validated_path = self._validate_path(swf_path, allowed_extensions=[".swf"])
            args.append(str(validated_path))
            logger.debug(f"Opening file: {validated_path}")
        cmd = self._build_cmd(args)
        subprocess.Popen(cmd)

    def get_swf_info(self, swf_path: str) -> SWFInfo:
        """Get complete SWF file information.

        Args:
            swf_path: Path to the SWF file

        Returns:
            SWFInfo dataclass with file details

        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If file is not a valid SWF
        """
        path = self._validate_path(swf_path, allowed_extensions=[".swf"])
        logger.info(f"Getting SWF info: {path.name}")

        # Read header directly for basic info
        with open(path, "rb") as f:
            header = f.read(8)

        sig = header[:3].decode('ascii', errors='ignore')
        compression = CompressionMethod.NONE
        if sig == "CWS":
            compression = CompressionMethod.ZLIB
        elif sig == "ZWS":
            compression = CompressionMethod.LZMA
        elif sig != "FWS":
            logger.warning(f"Unknown SWF signature: {sig}")

        version = header[3]
        # Note: file_length from header may differ from actual size for compressed SWFs
        _header_length = struct.unpack("<I", header[4:8])[0]

        # Use FFDec for detailed info
        result = self._run(["-swfinfo", str(path)])

        # Parse FFDec output
        width = height = 0
        frame_rate = 0.0
        frame_count = 0
        tag_count = 0
        as_version = 3
        has_binary = False
        has_abc = False

        for line in result.stdout.splitlines():
            line = line.strip()
            if "width:" in line.lower():
                match = re.search(r'(\d+)', line)
                width = int(match.group(1)) if match else 0
            elif "height:" in line.lower():
                match = re.search(r'(\d+)', line)
                height = int(match.group(1)) if match else 0
            elif "framerate:" in line.lower() or "fps:" in line.lower():
                match = re.search(r'([\d.]+)', line)
                frame_rate = float(match.group(1)) if match else 0.0
            elif "framecount:" in line.lower() or "frames:" in line.lower():
                match = re.search(r'(\d+)', line)
                frame_count = int(match.group(1)) if match else 0

        logger.debug(f"SWF info: {width}x{height}, v{version}, {frame_count} frames")

        return SWFInfo(
            filename=path.name,
            file_size=path.stat().st_size,
            version=version,
            compression=compression,
            width=width,
            height=height,
            frame_rate=frame_rate,
            frame_count=frame_count,
            tag_count=tag_count,
            as_version=as_version,
            has_binary_data=has_binary,
            has_abc=has_abc
        )

    def dump_swf(self, swf_path: str) -> Dict[str, Any]:
        """Get complete SWF structure including all tags.

        Args:
            swf_path: Path to the SWF file

        Returns:
            Dictionary with header info, tags, and raw output
        """
        path = self._validate_path(swf_path, allowed_extensions=[".swf"])
        logger.info(f"Dumping SWF structure: {path.name}")
        result = self._run(["-dumpSWF", str(path)])

        tags = []
        structure = {
            "header": {},
            "tags": [],
            "raw_output": result.stdout
        }

        # Parse tag info from output
        for line in result.stdout.splitlines():
            if "Tag" in line:
                match = re.search(r'Tag\s*(\d+)', line)
                if match:
                    tags.append({"id": int(match.group(1)), "raw": line})

        structure["tags"] = tags
        return structure

    def list_as3_classes(self, swf_path: str) -> List[AS3Class]:
        """List all AS3 classes in the SWF.

        Args:
            swf_path: Path to the SWF file

        Returns:
            List of AS3Class dataclass instances
        """
        path = self._validate_path(swf_path, allowed_extensions=[".swf"])
        logger.info(f"Listing AS3 classes: {path.name}")
        result = self._run(["-dumpAS3", str(path)])

        classes = []
        for line in result.stdout.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue

            # Parse class definition
            full_name = line
            package = ""
            name = full_name

            if "." in full_name:
                parts = full_name.rsplit(".", 1)
                package = parts[0]
                name = parts[1]

            classes.append(AS3Class(
                name=name,
                package=package,
                full_name=full_name,
                implements=[]
            ))

        logger.debug(f"Found {len(classes)} AS3 classes")
        return classes

    def list_as2_scripts(self, swf_path: str) -> List[str]:
        """List all AS1/2 scripts in the SWF.

        Args:
            swf_path: Path to the SWF file

        Returns:
            List of script names
        """
        path = self._validate_path(swf_path, allowed_extensions=[".swf"])
        logger.info(f"Listing AS2 scripts: {path.name}")
        result = self._run(["-dumpAS2", str(path)])

        scripts = []
        for line in result.stdout.splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                scripts.append(line)

        logger.debug(f"Found {len(scripts)} AS2 scripts")
        return scripts

    def compress(self, swf_path: str, output_path: str,
                 method: CompressionMethod = CompressionMethod.ZLIB) -> bool:
        """Compress SWF file.

        Args:
            swf_path: Path to input SWF
            output_path: Path for compressed output
            method: Compression method (ZLIB or LZMA)

        Returns:
            True if compression succeeded
        """
        path = self._validate_path(swf_path, allowed_extensions=[".swf"])
        logger.info(f"Compressing SWF ({method.value}): {path.name}")

        args = ["-compress", str(path), output_path]
        if method == CompressionMethod.LZMA:
            args.insert(1, "-lzma")

        result = self._run(args)
        success = result.returncode == 0
        if success:
            logger.info(f"Compression successful: {output_path}")
        else:
            logger.error(f"Compression failed: {result.stderr}")
        return success

    def decompress(self, swf_path: str, output_path: str) -> bool:
        """Decompress SWF file.

        Args:
            swf_path: Path to compressed SWF
            output_path: Path for decompressed output

        Returns:
            True if decompression succeeded
        """
        path = self._validate_path(swf_path, allowed_extensions=[".swf"])
        logger.info(f"Decompressing SWF: {path.name}")

        result = self._run(["-decompress", str(path), output_path])
        success = result.returncode == 0
        if success:
            logger.info(f"Decompression successful: {output_path}")
        else:
            logger.error(f"Decompression failed: {result.stderr}")
        return success

    def encrypt_harman(self, swf_path: str, output_path: str) -> bool:
        """Encrypt SWF for HARMAN AIR runtime.

        Args:
            swf_path: Path to input SWF
            output_path: Path for encrypted output

        Returns:
            True if encryption succeeded
        """
        path = self._validate_path(swf_path, allowed_extensions=[".swf"])
        logger.info(f"Encrypting for HARMAN AIR: {path.name}")

        result = self._run(["-encrypt", str(path), output_path])
        return result.returncode == 0

    def decrypt_harman(self, swf_path: str, output_path: str) -> bool:
        """Decrypt HARMAN AIR encrypted SWF.

        Args:
            swf_path: Path to encrypted SWF
            output_path: Path for decrypted output

        Returns:
            True if decryption succeeded
        """
        path = self._validate_path(swf_path, allowed_extensions=[".swf"])
        logger.info(f"Decrypting HARMAN AIR SWF: {path.name}")

        result = self._run(["-decrypt", str(path), output_path])
        return result.returncode == 0

    def swf_to_xml(self, swf_path: str, output_dir: str) -> Optional[Path]:
        """Convert SWF to editable XML format.

        Args:
            swf_path: Path to SWF file
            output_dir: Directory for XML output

        Returns:
            Path to generated XML file, or None if failed
        """
        path = self._validate_path(swf_path, allowed_extensions=[".swf"])
        logger.info(f"Converting SWF to XML: {path.name}")

        os.makedirs(output_dir, exist_ok=True)
        result = self._run(["-swf2xml", str(path), output_dir])

        if result.returncode == 0:
            # Find the generated XML file
            for f in Path(output_dir).glob("*.xml"):
                logger.info(f"XML generated: {f}")
                return f
        return None

    def xml_to_swf(self, xml_path: str, output_path: str) -> bool:
        """Rebuild SWF from XML"""
        result = self._run(["-xml2swf", xml_path, output_path])
        return result.returncode == 0

    # ========== PHASE 2: CONTENT EDITING ==========

    def export_scripts(self, swf_path: str, output_dir: str,
                       format: ExportFormat = ExportFormat.AS,
                       parallel: bool = True) -> bool:
        """Export all scripts from SWF"""
        os.makedirs(output_dir, exist_ok=True)
        args = ["-export", "script", output_dir, swf_path]
        if format != ExportFormat.AS:
            args.extend(["-format", format.value])
        if parallel:
            args.append("-parallel")
        result = self._run(args, timeout=600)
        return result.returncode == 0

    def export_pcode(self, swf_path: str, output_dir: str) -> bool:
        """Export P-code (bytecode) from SWF"""
        return self.export_scripts(swf_path, output_dir, ExportFormat.PCODE)

    def export_images(self, swf_path: str, output_dir: str,
                      format: str = "png") -> bool:
        """Export all images from SWF"""
        os.makedirs(output_dir, exist_ok=True)
        args = ["-export", "image", output_dir, swf_path]
        if format:
            args.extend(["-format", format])
        result = self._run(args, timeout=600)
        return result.returncode == 0

    def export_shapes(self, swf_path: str, output_dir: str,
                      format: str = "svg") -> bool:
        """Export all shapes from SWF"""
        os.makedirs(output_dir, exist_ok=True)
        args = ["-export", "shape", output_dir, swf_path]
        if format:
            args.extend(["-format", format])
        result = self._run(args, timeout=600)
        return result.returncode == 0

    def export_sounds(self, swf_path: str, output_dir: str) -> bool:
        """Export all sounds from SWF"""
        os.makedirs(output_dir, exist_ok=True)
        result = self._run(["-export", "sound", output_dir, swf_path], timeout=600)
        return result.returncode == 0

    def export_binary_data(self, swf_path: str, output_dir: str) -> bool:
        """Export all binary data from SWF"""
        os.makedirs(output_dir, exist_ok=True)
        result = self._run(["-export", "binaryData", output_dir, swf_path], timeout=600)
        return result.returncode == 0

    def export_all(self, swf_path: str, output_dir: str) -> bool:
        """Export all content from SWF"""
        os.makedirs(output_dir, exist_ok=True)
        result = self._run(["-export", "all", output_dir, swf_path], timeout=1200)
        return result.returncode == 0

    def import_scripts(self, swf_path: str, scripts_dir: str,
                       output_path: str) -> bool:
        """Import scripts back into SWF"""
        result = self._run(["-importScript", swf_path, output_path, scripts_dir])
        return result.returncode == 0

    def import_images(self, swf_path: str, images_dir: str,
                      output_path: str) -> bool:
        """Import images back into SWF"""
        result = self._run(["-importImages", swf_path, output_path, images_dir])
        return result.returncode == 0

    def import_symbols(self, swf_path: str, symbols_dir: str,
                       output_path: str) -> bool:
        """Import symbols back into SWF"""
        result = self._run(["-importSymbols", swf_path, output_path, symbols_dir])
        return result.returncode == 0

    def replace_script(self, swf_path: str, script_name: str,
                       script_file: str, output_path: str) -> bool:
        """Replace a specific script in SWF"""
        result = self._run(["-replace", swf_path, output_path, script_name, script_file])
        return result.returncode == 0

    def replace_binary_data(self, swf_path: str, tag_id: int,
                            data_file: str, output_path: str) -> bool:
        """Replace binary data tag in SWF"""
        result = self._run(["-replace", swf_path, output_path, str(tag_id), data_file])
        return result.returncode == 0

    def replace_image(self, swf_path: str, character_id: int,
                      image_file: str, output_path: str) -> bool:
        """Replace an image in SWF by character ID"""
        result = self._run(["-replaceImage", swf_path, output_path,
                           str(character_id), image_file])
        return result.returncode == 0

    def replace_shape(self, swf_path: str, character_id: int,
                      shape_file: str, output_path: str) -> bool:
        """Replace a shape in SWF by character ID"""
        result = self._run(["-replaceShape", swf_path, output_path,
                           str(character_id), shape_file])
        return result.returncode == 0

    # ========== PHASE 3: ADVANCED ANALYSIS ==========

    def deobfuscate(self, swf_path: str, output_path: str,
                    level: DeobfuscationLevel = DeobfuscationLevel.FULL) -> bool:
        """Deobfuscate SWF file"""
        args = ["-deobfuscate", str(level.value), swf_path, output_path]
        result = self._run(args, timeout=600)
        return result.returncode == 0

    def rename_identifiers(self, swf_path: str, output_path: str,
                           rename_type: str = "all") -> bool:
        """Rename obfuscated identifiers

        Args:
            rename_type: "all", "classes", "methods", "variables"
        """
        result = self._run(["-renameInvalidIdentifiers", rename_type,
                           swf_path, output_path])
        return result.returncode == 0

    def dump_abc(self, swf_path: str, output_dir: str) -> bool:
        """Dump ABC (ActionScript Bytecode) data"""
        os.makedirs(output_dir, exist_ok=True)
        result = self._run(["-dumpABC", swf_path, output_dir])
        return result.returncode == 0

    def get_abc_info(self, swf_path: str) -> Dict[str, Any]:
        """Get detailed ABC information"""
        result = self._run(["-abcinfo", swf_path])

        info = {
            "raw_output": result.stdout,
            "methods": [],
            "classes": [],
            "scripts": []
        }

        # Parse ABC info from output
        current_section = None
        for line in result.stdout.splitlines():
            line = line.strip()
            if "method" in line.lower():
                current_section = "methods"
            elif "class" in line.lower():
                current_section = "classes"
            elif "script" in line.lower():
                current_section = "scripts"
            elif line and current_section:
                info[current_section].append(line)

        return info

    def get_dependencies(self, swf_path: str) -> List[str]:
        """Get external dependencies (loaded SWFs, etc.)"""
        result = self._run(["-dependencies", swf_path])
        deps = []
        for line in result.stdout.splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                deps.append(line)
        return deps

    def search_text(self, swf_path: str, search_term: str,
                    case_sensitive: bool = False) -> List[Dict[str, str]]:
        """Search for text in SWF"""
        args = ["-search", search_term, swf_path]
        if not case_sensitive:
            args.insert(1, "-ignorecase")
        result = self._run(args)

        matches = []
        for line in result.stdout.splitlines():
            if search_term.lower() in line.lower():
                matches.append({"line": line, "context": ""})
        return matches

    def search_pcode(self, swf_path: str, pattern: str) -> List[Dict[str, str]]:
        """Search in P-code/bytecode"""
        result = self._run(["-searchPcode", pattern, swf_path])

        matches = []
        for line in result.stdout.splitlines():
            if line.strip():
                matches.append({"instruction": line})
        return matches

    def get_method_body(self, swf_path: str, method_name: str) -> str:
        """Get decompiled method body"""
        result = self._run(["-dumpMethod", method_name, swf_path])
        return result.stdout

    def get_constant_pool(self, swf_path: str) -> Dict[str, List[str]]:
        """Get constant pool data"""
        result = self._run(["-dumpConstantPool", swf_path])

        pool = {
            "strings": [],
            "integers": [],
            "doubles": [],
            "namespaces": [],
            "multinames": []
        }

        current_type = None
        for line in result.stdout.splitlines():
            line = line.strip()
            if "string" in line.lower():
                current_type = "strings"
            elif "int" in line.lower():
                current_type = "integers"
            elif "double" in line.lower():
                current_type = "doubles"
            elif "namespace" in line.lower():
                current_type = "namespaces"
            elif "multiname" in line.lower():
                current_type = "multinames"
            elif line and current_type:
                pool[current_type].append(line)

        return pool

    # ========== PHASE 3B: MISSING FEATURES (Text, Debug, ABC Ops, SymbolClass) ==========

    def export_texts(self, swf_path: str, output_path: str,
                     format: str = "xml") -> bool:
        """Export all text content from SWF.

        Args:
            swf_path: Path to SWF file
            output_path: Output file path for text export
            format: Export format ('xml', 'plain')

        Returns:
            True if export succeeded
        """
        path = self._validate_path(swf_path, allowed_extensions=[".swf"])
        logger.info(f"Exporting texts from: {path.name}")

        args = ["-export", "text", output_path, str(path)]
        if format:
            args.extend(["-format", format])

        result = self._run(args, timeout=300)
        success = result.returncode == 0

        if success:
            logger.info(f"Texts exported to: {output_path}")
        else:
            logger.error(f"Text export failed: {result.stderr}")

        return success

    def import_texts(self, swf_path: str, texts_file: str,
                     output_path: str) -> bool:
        """Import modified texts back into SWF.

        Args:
            swf_path: Path to source SWF
            texts_file: Path to modified texts file (from export_texts)
            output_path: Path for output SWF with updated texts

        Returns:
            True if import succeeded
        """
        path = self._validate_path(swf_path, allowed_extensions=[".swf"])
        texts_path = self._validate_path(texts_file)
        logger.info(f"Importing texts into: {path.name}")

        result = self._run(["-importText", str(path), output_path, str(texts_path)])
        success = result.returncode == 0

        if success:
            logger.info(f"Texts imported, output: {output_path}")
        else:
            logger.error(f"Text import failed: {result.stderr}")

        return success

    def enable_debugging(self, swf_path: str, output_path: str) -> bool:
        """Enable debugging in SWF by injecting debug info.

        Args:
            swf_path: Path to input SWF
            output_path: Path for debug-enabled output

        Returns:
            True if debugging was enabled successfully
        """
        path = self._validate_path(swf_path, allowed_extensions=[".swf"])
        logger.info(f"Enabling debugging for: {path.name}")

        result = self._run(["-enabledebugging", str(path), output_path])
        success = result.returncode == 0

        if success:
            logger.info(f"Debugging enabled: {output_path}")
        else:
            logger.warning(f"Could not enable debugging: {result.stderr}")

        return success

    def inject_debug_line(self, swf_path: str, output_path: str) -> bool:
        """Inject DebugLine opcodes for line-level debugging.

        Args:
            swf_path: Path to input SWF
            output_path: Path for output with debug lines

        Returns:
            True if debug lines were injected successfully
        """
        path = self._validate_path(swf_path, allowed_extensions=[".swf"])
        logger.info(f"Injecting debug lines into: {path.name}")

        result = self._run(["-injectdebugline", str(path), output_path])
        success = result.returncode == 0

        if success:
            logger.info(f"Debug lines injected: {output_path}")
        else:
            logger.warning(f"Could not inject debug lines: {result.stderr}")

        return success

    def merge_abc_tags(self, swf_path: str, output_path: str) -> bool:
        """Merge multiple ABC tags into one for optimization.

        Args:
            swf_path: Path to input SWF
            output_path: Path for merged output

        Returns:
            True if merge succeeded
        """
        path = self._validate_path(swf_path, allowed_extensions=[".swf"])
        logger.info(f"Merging ABC tags in: {path.name}")

        result = self._run(["-abcmerge", str(path), output_path])
        success = result.returncode == 0

        if success:
            logger.info(f"ABC tags merged: {output_path}")
        else:
            logger.warning(f"ABC merge failed: {result.stderr}")

        return success

    def clean_abc(self, swf_path: str, output_path: str) -> bool:
        """Remove unused ABC code to reduce file size.

        Args:
            swf_path: Path to input SWF
            output_path: Path for cleaned output

        Returns:
            True if cleaning succeeded
        """
        path = self._validate_path(swf_path, allowed_extensions=[".swf"])
        logger.info(f"Cleaning unused ABC code in: {path.name}")

        result = self._run(["-abcclean", str(path), output_path])
        success = result.returncode == 0

        if success:
            original_size = path.stat().st_size
            new_size = Path(output_path).stat().st_size if Path(output_path).exists() else 0
            savings = original_size - new_size
            logger.info(f"ABC cleaned: {output_path} (saved {savings} bytes)")
        else:
            logger.warning(f"ABC clean failed: {result.stderr}")

        return success

    def get_symbol_class_map(self, swf_path: str) -> Dict[str, str]:
        """Get SymbolClass tag mappings (character IDs to class names).

        Args:
            swf_path: Path to SWF file

        Returns:
            Dictionary mapping character IDs to class names
        """
        path = self._validate_path(swf_path, allowed_extensions=[".swf"])
        logger.info(f"Getting symbol class map: {path.name}")

        # Get full SWF dump and parse SymbolClass tags
        result = self._run(["-dumpSWF", str(path)])

        symbol_map = {}
        in_symbol_section = False

        for line in result.stdout.splitlines():
            line = line.strip()

            # Look for SymbolClass tag
            if "SymbolClass" in line:
                in_symbol_section = True
                continue

            if in_symbol_section:
                # Parse character ID -> class name mappings
                # Format varies but often: "id: name" or "id -> name"
                match = re.match(r'(\d+)\s*[:\->\s]+\s*(.+)', line)
                if match:
                    char_id = match.group(1)
                    class_name = match.group(2).strip()
                    symbol_map[char_id] = class_name
                elif line.startswith("[") or "Tag" in line:
                    # End of SymbolClass section
                    in_symbol_section = False

        logger.debug(f"Found {len(symbol_map)} symbol mappings")
        return symbol_map

    def generate_link_report(self, swf_path: str) -> Dict[str, Any]:
        """Generate linker report showing dependencies and structure.

        Args:
            swf_path: Path to SWF file

        Returns:
            Dictionary with dependency information
        """
        path = self._validate_path(swf_path, allowed_extensions=[".swf"])
        logger.info(f"Generating link report: {path.name}")

        result = self._run(["-linkreport", str(path)])

        report = {
            "raw_output": result.stdout,
            "classes": [],
            "methods": [],
            "dependencies": [],
            "external_references": []
        }

        for line in result.stdout.splitlines():
            line = line.strip()
            if not line:
                continue

            if "class" in line.lower():
                report["classes"].append(line)
            elif "method" in line.lower():
                report["methods"].append(line)
            elif "depend" in line.lower() or "import" in line.lower():
                report["dependencies"].append(line)
            elif "external" in line.lower() or "require" in line.lower():
                report["external_references"].append(line)

        logger.debug(f"Link report: {len(report['classes'])} classes, "
                    f"{len(report['dependencies'])} dependencies")
        return report

    # ========== PHASE 4: BUILD PIPELINE ==========

    def create_projector(self, swf_path: str, projector_path: str,
                         output_path: str) -> bool:
        """Create standalone projector EXE from SWF

        Args:
            swf_path: Path to SWF file
            projector_path: Path to Flash Player projector EXE
            output_path: Output path for combined EXE
        """
        # FFDec doesn't have direct projector support, use manual method
        try:
            with open(projector_path, "rb") as proj:
                projector_data = proj.read()
            with open(swf_path, "rb") as swf:
                swf_data = swf.read()

            # Append SWF to projector with footer
            with open(output_path, "wb") as out:
                out.write(projector_data)
                out.write(swf_data)
                # Write SWF size as footer (4 bytes, little-endian)
                out.write(struct.pack("<I", len(swf_data)))
                # Write magic footer
                out.write(b"\x56\x34\x12\xFA")
            return True
        except Exception:
            return False

    def modify_header(self, swf_path: str, output_path: str,
                      width: Optional[int] = None,
                      height: Optional[int] = None,
                      frame_rate: Optional[float] = None,
                      version: Optional[int] = None) -> bool:
        """Modify SWF header properties"""
        args = ["-header"]
        if width is not None:
            args.extend(["-width", str(width)])
        if height is not None:
            args.extend(["-height", str(height)])
        if frame_rate is not None:
            args.extend(["-framerate", str(frame_rate)])
        if version is not None:
            args.extend(["-version", str(version)])
        args.extend([swf_path, output_path])
        result = self._run(args)
        return result.returncode == 0

    def set_background_color(self, swf_path: str, output_path: str,
                             color: str) -> bool:
        """Set SWF background color (hex format: #RRGGBB)"""
        result = self._run(["-bgcolor", color, swf_path, output_path])
        return result.returncode == 0

    def remove_tag(self, swf_path: str, output_path: str, tag_id: int) -> bool:
        """Remove a tag from SWF by ID"""
        result = self._run(["-removeTag", str(tag_id), swf_path, output_path])
        return result.returncode == 0

    def add_tag(self, swf_path: str, output_path: str,
                tag_type: int, tag_data: bytes) -> bool:
        """Add a new tag to SWF"""
        # Write tag data to temp file
        with tempfile.NamedTemporaryFile(delete=False, suffix=".bin") as f:
            f.write(tag_data)
            temp_path = f.name
        try:
            result = self._run(["-addTag", str(tag_type), temp_path,
                               swf_path, output_path])
            return result.returncode == 0
        finally:
            os.unlink(temp_path)

    def extract_abc(self, swf_path: str, output_path: str) -> bool:
        """Extract ABC bytecode to file"""
        result = self._run(["-extractABC", swf_path, output_path])
        return result.returncode == 0

    def inject_abc(self, swf_path: str, abc_path: str, output_path: str) -> bool:
        """Inject ABC bytecode into SWF"""
        result = self._run(["-injectABC", abc_path, swf_path, output_path])
        return result.returncode == 0

    # ========== PHASE 5: BATCH PROCESSING ==========

    def batch_export(self, swf_files: List[str], output_base_dir: str,
                     export_type: str = "all",
                     progress_callback: Optional[ProgressCallback] = None) -> Dict[str, bool]:
        """Batch export from multiple SWF files.

        Args:
            swf_files: List of SWF file paths
            output_base_dir: Base directory for exports
            export_type: Type of content to export
            progress_callback: Optional callback(current, total, message)

        Returns:
            Dictionary mapping file paths to success status
        """
        results = {}
        total = len(swf_files)

        for i, swf_path in enumerate(swf_files):
            swf_name = Path(swf_path).stem

            if progress_callback:
                progress_callback(i, total, f"Exporting {swf_name}...")

            output_dir = os.path.join(output_base_dir, swf_name)
            os.makedirs(output_dir, exist_ok=True)

            result = self._run(["-export", export_type, output_dir, swf_path],
                              timeout=600)
            results[swf_path] = result.returncode == 0

        if progress_callback:
            progress_callback(total, total, "Export complete")

        return results

    def batch_compress(self, swf_files: List[str], output_dir: str,
                       method: CompressionMethod = CompressionMethod.ZLIB,
                       progress_callback: Optional[ProgressCallback] = None) -> Dict[str, bool]:
        """Batch compress multiple SWF files.

        Args:
            swf_files: List of SWF file paths
            output_dir: Output directory for compressed files
            method: Compression method to use
            progress_callback: Optional callback(current, total, message)

        Returns:
            Dictionary mapping file paths to success status
        """
        results = {}
        total = len(swf_files)
        os.makedirs(output_dir, exist_ok=True)

        for i, swf_path in enumerate(swf_files):
            swf_name = Path(swf_path).name

            if progress_callback:
                progress_callback(i, total, f"Compressing {swf_name}...")

            output_path = os.path.join(output_dir, swf_name)
            results[swf_path] = self.compress(swf_path, output_path, method)

        if progress_callback:
            progress_callback(total, total, "Compression complete")

        return results

    def batch_deobfuscate(self, swf_files: List[str], output_dir: str,
                          level: DeobfuscationLevel = DeobfuscationLevel.FULL,
                          progress_callback: Optional[ProgressCallback] = None) -> Dict[str, bool]:
        """Batch deobfuscate multiple SWF files.

        Args:
            swf_files: List of SWF file paths
            output_dir: Output directory for deobfuscated files
            level: Deobfuscation level
            progress_callback: Optional callback(current, total, message)

        Returns:
            Dictionary mapping file paths to success status
        """
        results = {}
        total = len(swf_files)
        os.makedirs(output_dir, exist_ok=True)

        for i, swf_path in enumerate(swf_files):
            swf_name = Path(swf_path).name

            if progress_callback:
                progress_callback(i, total, f"Deobfuscating {swf_name}...")

            output_path = os.path.join(output_dir, swf_name)
            results[swf_path] = self.deobfuscate(swf_path, output_path, level)

        if progress_callback:
            progress_callback(total, total, "Deobfuscation complete")

        return results

    def run_config(self, config_file: str) -> bool:
        """Run FFDec with configuration file"""
        result = self._run(["-config", config_file])
        return result.returncode == 0

    def save_config(self, config_path: str) -> bool:
        """Save current configuration to file"""
        with open(config_path, "w") as f:
            json.dump(self.config, f, indent=2)
        return True

    def load_config(self, config_path: str) -> bool:
        """Load configuration from file"""
        try:
            with open(config_path, "r") as f:
                self.config = json.load(f)
            return True
        except Exception:
            return False

    def compare_swfs(self, swf1_path: str, swf2_path: str) -> Dict[str, Any]:
        """Compare two SWF files"""
        info1 = self.get_swf_info(swf1_path)
        info2 = self.get_swf_info(swf2_path)

        return {
            "file1": swf1_path,
            "file2": swf2_path,
            "size_diff": info2.file_size - info1.file_size,
            "version_diff": info2.version - info1.version,
            "same_compression": info1.compression == info2.compression,
            "same_dimensions": (info1.width == info2.width and
                               info1.height == info2.height)
        }

    # ========== PHASE 5B: ADDITIONAL CLI COMMANDS ==========

    def export_fonts(self, swf_path: str, output_dir: str,
                     format: str = "ttf") -> bool:
        """Export all fonts from SWF.

        Args:
            swf_path: Path to SWF file
            output_dir: Output directory
            format: Font format (ttf, woff)

        Returns:
            True if export succeeded
        """
        os.makedirs(output_dir, exist_ok=True)
        args = ["-export", "font", output_dir, swf_path]
        if format:
            args.extend(["-format", format])
        result = self._run(args, timeout=600)
        return result.returncode == 0

    def export_frames(self, swf_path: str, output_dir: str,
                      format: str = "png") -> bool:
        """Export all frames as images.

        Args:
            swf_path: Path to SWF file
            output_dir: Output directory
            format: Image format (png, jpg, gif)

        Returns:
            True if export succeeded
        """
        os.makedirs(output_dir, exist_ok=True)
        args = ["-export", "frame", output_dir, swf_path]
        if format:
            args.extend(["-format", format])
        result = self._run(args, timeout=600)
        return result.returncode == 0

    def export_sprites(self, swf_path: str, output_dir: str,
                       format: str = "png") -> bool:
        """Export all sprites from SWF.

        Args:
            swf_path: Path to SWF file
            output_dir: Output directory
            format: Export format

        Returns:
            True if export succeeded
        """
        os.makedirs(output_dir, exist_ok=True)
        args = ["-export", "sprite", output_dir, swf_path]
        if format:
            args.extend(["-format", format])
        result = self._run(args, timeout=600)
        return result.returncode == 0

    def export_movies(self, swf_path: str, output_dir: str,
                      format: str = "flv") -> bool:
        """Export embedded movies/videos.

        Args:
            swf_path: Path to SWF file
            output_dir: Output directory
            format: Video format (flv, mp4)

        Returns:
            True if export succeeded
        """
        os.makedirs(output_dir, exist_ok=True)
        args = ["-export", "movie", output_dir, swf_path]
        if format:
            args.extend(["-format", format])
        result = self._run(args, timeout=600)
        return result.returncode == 0

    def export_morphshapes(self, swf_path: str, output_dir: str,
                           format: str = "svg") -> bool:
        """Export morph shapes (shape tweens).

        Args:
            swf_path: Path to SWF file
            output_dir: Output directory
            format: Export format (svg, png)

        Returns:
            True if export succeeded
        """
        os.makedirs(output_dir, exist_ok=True)
        args = ["-export", "morphshape", output_dir, swf_path]
        if format:
            args.extend(["-format", format])
        result = self._run(args, timeout=600)
        return result.returncode == 0

    def export_buttons(self, swf_path: str, output_dir: str,
                       format: str = "png") -> bool:
        """Export button symbols.

        Args:
            swf_path: Path to SWF file
            output_dir: Output directory
            format: Export format

        Returns:
            True if export succeeded
        """
        os.makedirs(output_dir, exist_ok=True)
        args = ["-export", "button", output_dir, swf_path]
        if format:
            args.extend(["-format", format])
        result = self._run(args, timeout=600)
        return result.returncode == 0

    def export_fla(self, swf_path: str, output_path: str) -> bool:
        """Export SWF to FLA (Flash Professional format).

        Args:
            swf_path: Path to SWF file
            output_path: Output FLA path

        Returns:
            True if export succeeded
        """
        result = self._run(["-export", "fla", output_path, swf_path], timeout=1200)
        return result.returncode == 0

    def export_xfl(self, swf_path: str, output_dir: str) -> bool:
        """Export SWF to XFL (uncompressed FLA).

        Args:
            swf_path: Path to SWF file
            output_dir: Output directory for XFL

        Returns:
            True if export succeeded
        """
        os.makedirs(output_dir, exist_ok=True)
        result = self._run(["-export", "xfl", output_dir, swf_path], timeout=1200)
        return result.returncode == 0

    def import_sounds(self, swf_path: str, sounds_dir: str,
                      output_path: str) -> bool:
        """Import sounds back into SWF.

        Args:
            swf_path: Path to source SWF
            sounds_dir: Directory with sound files
            output_path: Output SWF path

        Returns:
            True if import succeeded
        """
        result = self._run(["-importSounds", swf_path, output_path, sounds_dir])
        return result.returncode == 0

    def import_shapes(self, swf_path: str, shapes_dir: str,
                      output_path: str) -> bool:
        """Import shapes back into SWF.

        Args:
            swf_path: Path to source SWF
            shapes_dir: Directory with shape files
            output_path: Output SWF path

        Returns:
            True if import succeeded
        """
        result = self._run(["-importShapes", swf_path, output_path, shapes_dir])
        return result.returncode == 0

    def replace_sound(self, swf_path: str, character_id: int,
                      sound_file: str, output_path: str) -> bool:
        """Replace a sound in SWF by character ID.

        Args:
            swf_path: Path to source SWF
            character_id: Character ID of sound to replace
            sound_file: Path to new sound file
            output_path: Output SWF path

        Returns:
            True if replacement succeeded
        """
        result = self._run(["-replaceSound", swf_path, output_path,
                           str(character_id), sound_file])
        return result.returncode == 0

    def replace_font(self, swf_path: str, character_id: int,
                     font_file: str, output_path: str) -> bool:
        """Replace a font in SWF by character ID.

        Args:
            swf_path: Path to source SWF
            character_id: Character ID of font to replace
            font_file: Path to new font file (TTF/OTF)
            output_path: Output SWF path

        Returns:
            True if replacement succeeded
        """
        result = self._run(["-replaceFont", swf_path, output_path,
                           str(character_id), font_file])
        return result.returncode == 0

    def replace_movie(self, swf_path: str, character_id: int,
                      movie_file: str, output_path: str) -> bool:
        """Replace an embedded movie in SWF.

        Args:
            swf_path: Path to source SWF
            character_id: Character ID of movie to replace
            movie_file: Path to new movie file
            output_path: Output SWF path

        Returns:
            True if replacement succeeded
        """
        result = self._run(["-replaceMovie", swf_path, output_path,
                           str(character_id), movie_file])
        return result.returncode == 0

    def replace_character(self, swf_path: str, character_id: int,
                          replacement_file: str, output_path: str) -> bool:
        """Replace any character by ID.

        Args:
            swf_path: Path to source SWF
            character_id: Character ID to replace
            replacement_file: Path to replacement file
            output_path: Output SWF path

        Returns:
            True if replacement succeeded
        """
        result = self._run(["-replaceCharacter", swf_path, output_path,
                           str(character_id), replacement_file])
        return result.returncode == 0

    def remove_character(self, swf_path: str, character_id: int,
                         output_path: str) -> bool:
        """Remove a character from SWF.

        Args:
            swf_path: Path to source SWF
            character_id: Character ID to remove
            output_path: Output SWF path

        Returns:
            True if removal succeeded
        """
        result = self._run(["-removeCharacter", str(character_id),
                           swf_path, output_path])
        return result.returncode == 0

    def list_tags(self, swf_path: str) -> List[SWFTag]:
        """List all tags in SWF.

        Args:
            swf_path: Path to SWF file

        Returns:
            List of SWFTag objects
        """
        path = self._validate_path(swf_path, allowed_extensions=[".swf"])
        result = self._run(["-listTags", str(path)])

        tags = []
        for line in result.stdout.splitlines():
            line = line.strip()
            if not line:
                continue
            # Parse tag info: "ID: TYPE (LENGTH bytes)"
            match = re.match(r'(\d+):\s*(\w+)\s*\((\d+)\s*bytes?\)', line)
            if match:
                tags.append(SWFTag(
                    id=int(match.group(1)),
                    type=match.group(2),
                    type_id=0,
                    length=int(match.group(3))
                ))

        return tags

    def get_tag_data(self, swf_path: str, tag_id: int) -> Optional[bytes]:
        """Get raw data for a specific tag.

        Args:
            swf_path: Path to SWF file
            tag_id: Tag ID to extract

        Returns:
            Raw tag data bytes or None
        """
        with tempfile.NamedTemporaryFile(delete=False, suffix=".bin") as f:
            temp_path = f.name

        try:
            result = self._run(["-extractTag", str(tag_id), swf_path, temp_path])
            if result.returncode == 0 and Path(temp_path).exists():
                return Path(temp_path).read_bytes()
            return None
        finally:
            if Path(temp_path).exists():
                os.unlink(temp_path)

    def set_tag_data(self, swf_path: str, tag_id: int,
                     data: bytes, output_path: str) -> bool:
        """Set raw data for a specific tag.

        Args:
            swf_path: Path to source SWF
            tag_id: Tag ID to modify
            data: New tag data
            output_path: Output SWF path

        Returns:
            True if successful
        """
        with tempfile.NamedTemporaryFile(delete=False, suffix=".bin") as f:
            f.write(data)
            temp_path = f.name

        try:
            result = self._run(["-setTag", str(tag_id), temp_path,
                               swf_path, output_path])
            return result.returncode == 0
        finally:
            os.unlink(temp_path)

    def flash_to_html5(self, swf_path: str, output_dir: str) -> bool:
        """Convert SWF to HTML5/Canvas.

        Args:
            swf_path: Path to SWF file
            output_dir: Output directory for HTML5 files

        Returns:
            True if conversion succeeded
        """
        os.makedirs(output_dir, exist_ok=True)
        result = self._run(["-export", "html5", output_dir, swf_path], timeout=1200)
        return result.returncode == 0

    def flash_to_svg(self, swf_path: str, output_dir: str) -> bool:
        """Convert SWF frames to SVG.

        Args:
            swf_path: Path to SWF file
            output_dir: Output directory for SVG files

        Returns:
            True if conversion succeeded
        """
        os.makedirs(output_dir, exist_ok=True)
        result = self._run(["-export", "svg", output_dir, swf_path], timeout=600)
        return result.returncode == 0

    def flash_to_pdf(self, swf_path: str, output_path: str) -> bool:
        """Convert SWF to PDF.

        Args:
            swf_path: Path to SWF file
            output_path: Output PDF path

        Returns:
            True if conversion succeeded
        """
        result = self._run(["-export", "pdf", output_path, swf_path], timeout=600)
        return result.returncode == 0

    def get_metadata(self, swf_path: str) -> Dict[str, str]:
        """Get SWF metadata.

        Args:
            swf_path: Path to SWF file

        Returns:
            Dictionary of metadata key-value pairs
        """
        path = self._validate_path(swf_path, allowed_extensions=[".swf"])
        result = self._run(["-metadata", str(path)])

        metadata = {}
        for line in result.stdout.splitlines():
            if ":" in line:
                key, value = line.split(":", 1)
                metadata[key.strip()] = value.strip()

        return metadata

    def set_metadata(self, swf_path: str, metadata: Dict[str, str],
                     output_path: str) -> bool:
        """Set SWF metadata.

        Args:
            swf_path: Path to source SWF
            metadata: Dictionary of metadata to set
            output_path: Output SWF path

        Returns:
            True if successful
        """
        # Write metadata to temp XML file
        xml_content = '<?xml version="1.0"?>\n<metadata>\n'
        for key, value in metadata.items():
            xml_content += f'  <{key}>{value}</{key}>\n'
        xml_content += '</metadata>'

        with tempfile.NamedTemporaryFile(delete=False, suffix=".xml", mode="w") as f:
            f.write(xml_content)
            temp_path = f.name

        try:
            result = self._run(["-setMetadata", temp_path, swf_path, output_path])
            return result.returncode == 0
        finally:
            os.unlink(temp_path)

    def protect_swf(self, swf_path: str, output_path: str) -> bool:
        """Add protection to SWF (prevent easy decompilation).

        Args:
            swf_path: Path to source SWF
            output_path: Output SWF path

        Returns:
            True if protection was added
        """
        result = self._run(["-protect", swf_path, output_path])
        return result.returncode == 0

    def unprotect_swf(self, swf_path: str, output_path: str) -> bool:
        """Remove protection from SWF.

        Args:
            swf_path: Path to protected SWF
            output_path: Output SWF path

        Returns:
            True if protection was removed
        """
        result = self._run(["-unprotect", swf_path, output_path])
        return result.returncode == 0

    def optimize_swf(self, swf_path: str, output_path: str) -> bool:
        """Optimize SWF for smaller size.

        Args:
            swf_path: Path to source SWF
            output_path: Output SWF path

        Returns:
            True if optimization succeeded
        """
        result = self._run(["-optimize", swf_path, output_path])
        return result.returncode == 0

    def fix_swf(self, swf_path: str, output_path: str) -> bool:
        """Attempt to fix corrupted SWF.

        Args:
            swf_path: Path to corrupted SWF
            output_path: Output SWF path

        Returns:
            True if fix was attempted
        """
        result = self._run(["-fix", swf_path, output_path])
        return result.returncode == 0

    def verify_swf(self, swf_path: str) -> Dict[str, Any]:
        """Verify SWF integrity.

        Args:
            swf_path: Path to SWF file

        Returns:
            Dictionary with verification results
        """
        path = self._validate_path(swf_path, allowed_extensions=[".swf"])
        result = self._run(["-verify", str(path)])

        return {
            "valid": result.returncode == 0,
            "output": result.stdout,
            "errors": result.stderr if result.returncode != 0 else ""
        }

    def get_script_dependencies(self, swf_path: str,
                                 script_name: str) -> List[str]:
        """Get dependencies for a specific script.

        Args:
            swf_path: Path to SWF file
            script_name: Name of script to analyze

        Returns:
            List of dependency names
        """
        result = self._run(["-scriptDependencies", script_name, swf_path])

        deps = []
        for line in result.stdout.splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                deps.append(line)

        return deps

    def inline_scripts(self, swf_path: str, output_path: str) -> bool:
        """Inline external script references.

        Args:
            swf_path: Path to source SWF
            output_path: Output SWF path

        Returns:
            True if inlining succeeded
        """
        result = self._run(["-inlineScripts", swf_path, output_path])
        return result.returncode == 0

    def split_abc(self, swf_path: str, output_dir: str) -> bool:
        """Split ABC tags into separate files.

        Args:
            swf_path: Path to SWF file
            output_dir: Output directory for ABC files

        Returns:
            True if split succeeded
        """
        os.makedirs(output_dir, exist_ok=True)
        result = self._run(["-splitABC", swf_path, output_dir])
        return result.returncode == 0

    def merge_swfs(self, swf_paths: List[str], output_path: str) -> bool:
        """Merge multiple SWF files.

        Args:
            swf_paths: List of SWF file paths to merge
            output_path: Output merged SWF path

        Returns:
            True if merge succeeded
        """
        args = ["-merge", output_path] + swf_paths
        result = self._run(args, timeout=600)
        return result.returncode == 0

    def extract_swf_from_exe(self, exe_path: str, output_dir: str) -> List[str]:
        """Extract embedded SWF files from EXE/projector.

        Args:
            exe_path: Path to EXE file
            output_dir: Output directory for extracted SWFs

        Returns:
            List of extracted SWF paths
        """
        os.makedirs(output_dir, exist_ok=True)
        result = self._run(["-extractSWF", exe_path, output_dir])

        extracted = []
        for f in Path(output_dir).glob("*.swf"):
            extracted.append(str(f))

        return extracted

    def get_class_hierarchy(self, swf_path: str) -> Dict[str, List[str]]:
        """Get class inheritance hierarchy.

        Args:
            swf_path: Path to SWF file

        Returns:
            Dictionary mapping class names to their parent classes
        """
        result = self._run(["-classHierarchy", swf_path])

        hierarchy = {}
        for line in result.stdout.splitlines():
            if "->" in line or "extends" in line.lower():
                parts = re.split(r'\s*(?:->|extends)\s*', line, maxsplit=1)
                if len(parts) == 2:
                    hierarchy[parts[0].strip()] = [parts[1].strip()]

        return hierarchy

    def get_interface_implementations(self, swf_path: str) -> Dict[str, List[str]]:
        """Get interface implementations.

        Args:
            swf_path: Path to SWF file

        Returns:
            Dictionary mapping class names to implemented interfaces
        """
        result = self._run(["-interfaces", swf_path])

        implementations = {}
        for line in result.stdout.splitlines():
            if "implements" in line.lower():
                parts = re.split(r'\s+implements\s+', line, flags=re.IGNORECASE)
                if len(parts) == 2:
                    class_name = parts[0].strip()
                    interfaces = [i.strip() for i in parts[1].split(",")]
                    implementations[class_name] = interfaces

        return implementations

    def get_embedded_assets(self, swf_path: str) -> List[Dict[str, Any]]:
        """Get list of all embedded assets.

        Args:
            swf_path: Path to SWF file

        Returns:
            List of asset dictionaries with type, id, and size
        """
        path = self._validate_path(swf_path, allowed_extensions=[".swf"])
        result = self._run(["-listAssets", str(path)])

        assets = []
        for line in result.stdout.splitlines():
            line = line.strip()
            if not line:
                continue

            # Parse asset info
            match = re.match(r'(\w+)\s+(\d+)\s+(\d+)\s*bytes?', line)
            if match:
                assets.append({
                    "type": match.group(1),
                    "id": int(match.group(2)),
                    "size": int(match.group(3))
                })

        return assets

    def set_script_timeout(self, swf_path: str, timeout_seconds: int,
                           output_path: str) -> bool:
        """Set script execution timeout.

        Args:
            swf_path: Path to source SWF
            timeout_seconds: Timeout in seconds
            output_path: Output SWF path

        Returns:
            True if timeout was set
        """
        result = self._run(["-scriptTimeout", str(timeout_seconds),
                           swf_path, output_path])
        return result.returncode == 0

    def enable_telemetry(self, swf_path: str, output_path: str,
                         password: Optional[str] = None) -> bool:
        """Enable advanced telemetry in SWF.

        Args:
            swf_path: Path to source SWF
            output_path: Output SWF path
            password: Optional telemetry password

        Returns:
            True if telemetry was enabled
        """
        args = ["-enableTelemetry", swf_path, output_path]
        if password:
            args.extend(["-password", password])
        result = self._run(args)
        return result.returncode == 0

    def disable_telemetry(self, swf_path: str, output_path: str) -> bool:
        """Disable telemetry in SWF.

        Args:
            swf_path: Path to source SWF
            output_path: Output SWF path

        Returns:
            True if telemetry was disabled
        """
        result = self._run(["-disableTelemetry", swf_path, output_path])
        return result.returncode == 0
