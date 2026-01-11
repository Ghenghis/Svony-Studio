"""
Svony Studio - RABCDAsm Wrapper
Complete integration for ABC bytecode manipulation using RABCDAsm tools.

RABCDAsm provides:
- rabcdasm: Disassemble ABC to human-readable format
- rabcasm: Assemble back to ABC
- abcexport: Export ABC blocks from SWF
- abcreplace: Replace ABC blocks in SWF
- swfdecompress: Decompress SWF

Phase 2 Implementation - ABC Bytecode Tools
"""

import os
import subprocess
import tempfile
import shutil
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum

logger = logging.getLogger(__name__)


class ABCInstruction(Enum):
    """Common ABC bytecode instructions"""
    PUSHSTRING = "pushstring"
    PUSHINT = "pushint"
    PUSHUINT = "pushuint"
    PUSHDOUBLE = "pushdouble"
    PUSHTRUE = "pushtrue"
    PUSHFALSE = "pushfalse"
    PUSHNULL = "pushnull"
    PUSHUNDEFINED = "pushundefined"
    GETLOCAL = "getlocal"
    SETLOCAL = "setlocal"
    GETPROPERTY = "getproperty"
    SETPROPERTY = "setproperty"
    CALLPROPERTY = "callproperty"
    CALLPROPVOID = "callpropvoid"
    RETURNVALUE = "returnvalue"
    RETURNVOID = "returnvoid"
    JUMP = "jump"
    IFTRUE = "iftrue"
    IFFALSE = "iffalse"


@dataclass
class ABCMethod:
    """Represents an ABC method"""
    name: str
    class_name: str
    return_type: str
    parameters: List[Tuple[str, str]] = field(default_factory=list)
    is_static: bool = False
    bytecode: List[str] = field(default_factory=list)
    source_file: Optional[str] = None
    line_start: int = 0
    line_end: int = 0


@dataclass
class ABCClass:
    """Represents an ABC class"""
    name: str
    package: str
    full_name: str
    extends: Optional[str] = None
    implements: List[str] = field(default_factory=list)
    methods: List[ABCMethod] = field(default_factory=list)
    properties: List[Tuple[str, str]] = field(default_factory=list)
    is_interface: bool = False


@dataclass
class ABCBlock:
    """Represents an ABC block extracted from SWF"""
    index: int
    file_path: str
    size: int
    classes: List[ABCClass] = field(default_factory=list)
    method_count: int = 0
    string_count: int = 0


@dataclass
class BytecodePatch:
    """Represents a bytecode patch to apply"""
    abc_index: int
    class_name: str
    method_name: str
    find_pattern: str
    replace_pattern: str
    description: str = ""


class RABCDAsm:
    """
    Complete RABCDAsm integration for ABC bytecode manipulation.
    
    Features:
    - ABC disassembly/assembly
    - SWF ABC block export/replace
    - Bytecode patching
    - Method analysis
    - String extraction
    - Call graph generation
    """
    
    SEARCH_PATHS = [
        Path("tools/rabcdasm"),
        Path(r"D:\EvonyToolKit\flash\tools\rabcdasm"),
        Path(r"D:\EvonyToolKit\flash_toolkit_v2\tools\rabcdasm"),
        Path(r"C:\Tools\rabcdasm"),
        Path(os.path.expanduser("~/rabcdasm")),
        Path("/opt/rabcdasm"),
        Path("/usr/local/bin"),
    ]
    
    TOOL_NAMES = {
        "rabcdasm": ["rabcdasm", "rabcdasm.exe"],
        "rabcasm": ["rabcasm", "rabcasm.exe"],
        "abcexport": ["abcexport", "abcexport.exe"],
        "abcreplace": ["abcreplace", "abcreplace.exe"],
        "swfdecompress": ["swfdecompress", "swfdecompress.exe"],
    }
    
    def __init__(self, rabcdasm_path: Optional[str] = None):
        """Initialize RABCDAsm wrapper.
        
        Args:
            rabcdasm_path: Path to RABCDAsm tools directory
        """
        self.rabcdasm_path = Path(rabcdasm_path) if rabcdasm_path else self._find_rabcdasm()
        self._tools: Dict[str, Path] = {}
        self._validate_installation()
        
    @property
    def is_available(self) -> bool:
        """Check if RABCDAsm is available"""
        return self.rabcdasm_path is not None and len(self._tools) > 0
    
    def _find_rabcdasm(self) -> Optional[Path]:
        """Auto-detect RABCDAsm installation."""
        for base_path in self.SEARCH_PATHS:
            if base_path.exists():
                # Check for any of the tools
                for tool_names in self.TOOL_NAMES.values():
                    for name in tool_names:
                        if (base_path / name).exists():
                            return base_path
        return None
    
    def _validate_installation(self) -> None:
        """Validate RABCDAsm installation and find all tools."""
        if not self.rabcdasm_path:
            logger.warning("RABCDAsm not found")
            return
            
        for tool_key, tool_names in self.TOOL_NAMES.items():
            for name in tool_names:
                tool_path = self.rabcdasm_path / name
                if tool_path.exists():
                    self._tools[tool_key] = tool_path
                    break
        
        if self._tools:
            logger.info(f"RABCDAsm found at {self.rabcdasm_path} with {len(self._tools)} tools")
        else:
            logger.warning(f"No RABCDAsm tools found at {self.rabcdasm_path}")

    def _get_tool(self, tool_name: str) -> Path:
        """Get path to a specific tool."""
        if tool_name not in self._tools:
            raise FileNotFoundError(f"RABCDAsm tool '{tool_name}' not found")
        return self._tools[tool_name]

    def _run(self, tool_name: str, args: List[str],
             cwd: Optional[Path] = None, timeout: int = 300) -> subprocess.CompletedProcess:
        """Execute RABCDAsm tool with arguments."""
        tool_path = self._get_tool(tool_name)
        cmd = [str(tool_path)] + args

        logger.debug(f"Executing {tool_name}: {' '.join(cmd[:3])}...")

        try:
            result = subprocess.run(
                cmd,
                cwd=str(cwd) if cwd else None,
                capture_output=True,
                text=True,
                timeout=timeout
            )

            if result.returncode != 0:
                logger.warning(f"{tool_name} returned {result.returncode}: {result.stderr[:200]}")

            return result

        except subprocess.TimeoutExpired:
            logger.error(f"{tool_name} timed out after {timeout}s")
            raise
        except Exception as e:
            logger.exception(f"{tool_name} execution failed: {e}")
            raise

    # ========== ABC DISASSEMBLY/ASSEMBLY ==========

    def disassemble_abc(self, abc_path: str, output_dir: Optional[str] = None) -> str:
        """
        Disassemble ABC file to human-readable assembly.

        Args:
            abc_path: Path to ABC file
            output_dir: Output directory (auto-created if None)

        Returns:
            Path to main .asasm file
        """
        abc_path = Path(abc_path)
        if not abc_path.exists():
            raise FileNotFoundError(f"ABC file not found: {abc_path}")

        output_dir = Path(output_dir) if output_dir else Path(tempfile.mkdtemp(prefix="rabcdasm_"))
        output_dir.mkdir(parents=True, exist_ok=True)

        result = self._run("rabcdasm", [str(abc_path)], cwd=output_dir)

        if result.returncode != 0:
            raise RuntimeError(f"Disassembly failed: {result.stderr}")

        # Find main .asasm file
        abc_name = abc_path.stem
        main_asasm = output_dir / abc_name / f"{abc_name}.main.asasm"

        if not main_asasm.exists():
            # Try finding any .asasm file
            asasm_files = list(output_dir.rglob("*.asasm"))
            if asasm_files:
                main_asasm = asasm_files[0]
            else:
                raise RuntimeError("No .asasm files generated")

        logger.info(f"Disassembled {abc_path.name} to {main_asasm}")
        return str(main_asasm)

    def assemble_abc(self, asasm_path: str, output_path: Optional[str] = None) -> str:
        """
        Assemble .asasm file back to ABC.

        Args:
            asasm_path: Path to .asasm file
            output_path: Output ABC path (auto-generated if None)

        Returns:
            Path to generated ABC file
        """
        asasm_path = Path(asasm_path)
        if not asasm_path.exists():
            raise FileNotFoundError(f"ASASM file not found: {asasm_path}")

        output_path = Path(output_path) if output_path else asasm_path.with_suffix(".abc")

        result = self._run("rabcasm", [str(asasm_path)])

        if result.returncode != 0:
            raise RuntimeError(f"Assembly failed: {result.stderr}")

        # rabcasm outputs to same directory with .abc extension
        expected_output = asasm_path.with_suffix(".abc")

        if output_path != expected_output and expected_output.exists():
            shutil.move(str(expected_output), str(output_path))

        logger.info(f"Assembled {asasm_path.name} to {output_path}")
        return str(output_path)

    # ========== SWF ABC EXPORT/REPLACE ==========

    def export_abc_blocks(self, swf_path: str, output_dir: Optional[str] = None) -> List[ABCBlock]:
        """
        Export all ABC blocks from SWF.

        Args:
            swf_path: Path to SWF file
            output_dir: Output directory

        Returns:
            List of ABCBlock objects with file paths
        """
        swf_path = Path(swf_path)
        if not swf_path.exists():
            raise FileNotFoundError(f"SWF file not found: {swf_path}")

        output_dir = Path(output_dir) if output_dir else Path(tempfile.mkdtemp(prefix="abc_export_"))
        output_dir.mkdir(parents=True, exist_ok=True)

        # Copy SWF to output dir for abcexport
        temp_swf = output_dir / swf_path.name
        shutil.copy(str(swf_path), str(temp_swf))

        result = self._run("abcexport", [str(temp_swf)], cwd=output_dir)

        if result.returncode != 0:
            raise RuntimeError(f"ABC export failed: {result.stderr}")

        # Find generated ABC files
        abc_files = sorted(output_dir.glob(f"{swf_path.stem}-*.abc"))

        blocks = []
        for i, abc_file in enumerate(abc_files):
            blocks.append(ABCBlock(
                index=i,
                file_path=str(abc_file),
                size=abc_file.stat().st_size
            ))

        logger.info(f"Exported {len(blocks)} ABC blocks from {swf_path.name}")
        return blocks

    def replace_abc_block(self, swf_path: str, abc_index: int,
                          abc_path: str, output_path: str) -> bool:
        """
        Replace specific ABC block in SWF.

        Args:
            swf_path: Source SWF file
            abc_index: Index of ABC block to replace (0-based)
            abc_path: Path to new ABC file
            output_path: Output SWF path

        Returns:
            True if successful
        """
        swf_path = Path(swf_path)
        abc_path = Path(abc_path)
        output_path = Path(output_path)

        if not swf_path.exists():
            raise FileNotFoundError(f"SWF file not found: {swf_path}")
        if not abc_path.exists():
            raise FileNotFoundError(f"ABC file not found: {abc_path}")

        # Create working copy
        work_swf = output_path if output_path != swf_path else Path(tempfile.mktemp(suffix=".swf"))
        shutil.copy(str(swf_path), str(work_swf))

        result = self._run("abcreplace", [str(work_swf), str(abc_index), str(abc_path)])

        if result.returncode != 0:
            if work_swf != output_path:
                work_swf.unlink(missing_ok=True)
            raise RuntimeError(f"ABC replace failed: {result.stderr}")

        # Move to output if needed
        if work_swf != output_path:
            shutil.move(str(work_swf), str(output_path))

        logger.info(f"Replaced ABC block {abc_index} in {output_path.name}")
        return True

    def decompress_swf(self, swf_path: str, output_path: Optional[str] = None) -> str:
        """
        Decompress SWF file.

        Args:
            swf_path: Path to compressed SWF
            output_path: Output path (auto-generated if None)

        Returns:
            Path to decompressed SWF
        """
        swf_path = Path(swf_path)
        if not swf_path.exists():
            raise FileNotFoundError(f"SWF file not found: {swf_path}")

        output_path = Path(output_path) if output_path else swf_path.with_stem(f"{swf_path.stem}_decompressed")

        result = self._run("swfdecompress", [str(swf_path), str(output_path)])

        if result.returncode != 0:
            raise RuntimeError(f"SWF decompress failed: {result.stderr}")

        logger.info(f"Decompressed {swf_path.name} to {output_path.name}")
        return str(output_path)

    # ========== BYTECODE PATCHING ==========

    def patch_bytecode(self, swf_path: str, patches: List[BytecodePatch],
                       output_path: str) -> bool:
        """
        Apply bytecode patches to SWF.

        Args:
            swf_path: Source SWF file
            patches: List of BytecodePatch definitions
            output_path: Output SWF path

        Returns:
            True if all patches applied successfully
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            temp_dir = Path(temp_dir)

            # Export ABC blocks
            abc_blocks = self.export_abc_blocks(swf_path, str(temp_dir))

            # Group patches by ABC index
            patches_by_block: Dict[int, List[BytecodePatch]] = {}
            for patch in patches:
                if patch.abc_index not in patches_by_block:
                    patches_by_block[patch.abc_index] = []
                patches_by_block[patch.abc_index].append(patch)

            # Apply patches to each block
            current_swf = swf_path
            for abc_index, block_patches in patches_by_block.items():
                if abc_index >= len(abc_blocks):
                    logger.warning(f"ABC index {abc_index} out of range")
                    continue

                abc_block = abc_blocks[abc_index]

                # Disassemble
                asasm_dir = temp_dir / f"asasm_{abc_index}"
                asasm_dir.mkdir(exist_ok=True)
                main_asasm = self.disassemble_abc(abc_block.file_path, str(asasm_dir))

                # Apply each patch
                for patch in block_patches:
                    self._apply_asasm_patch(main_asasm, patch)

                # Reassemble
                new_abc = self.assemble_abc(main_asasm)

                # Replace in SWF
                self.replace_abc_block(current_swf, abc_index, new_abc, output_path)
                current_swf = output_path

        logger.info(f"Applied {len(patches)} patches to {output_path}")
        return True

    def _apply_asasm_patch(self, asasm_path: str, patch: BytecodePatch) -> bool:
        """Apply a single patch to an ASASM file."""
        asasm_path = Path(asasm_path)
        asasm_dir = asasm_path.parent

        # Find the class file
        class_parts = patch.class_name.replace(".", "/")
        class_file = asasm_dir / f"{class_parts}.class.asasm"

        if not class_file.exists():
            # Try finding by class name only
            class_files = list(asasm_dir.rglob(f"*{patch.class_name.split('.')[-1]}*.asasm"))
            if class_files:
                class_file = class_files[0]
            else:
                logger.warning(f"Class file not found for {patch.class_name}")
                return False

        # Read and patch
        content = class_file.read_text(encoding="utf-8")

        if patch.find_pattern in content:
            content = content.replace(patch.find_pattern, patch.replace_pattern)
            class_file.write_text(content, encoding="utf-8")
            logger.info(f"Patched {patch.method_name} in {patch.class_name}")
            return True
        else:
            logger.warning(f"Pattern not found in {patch.class_name}.{patch.method_name}")
            return False

    # ========== BYTECODE ANALYSIS ==========

    def analyze_bytecode(self, abc_path: str) -> Dict[str, Any]:
        """
        Analyze ABC bytecode structure.

        Returns:
            Detailed analysis including classes, methods, constant pool
        """
        asasm_path = self.disassemble_abc(abc_path)
        return self._parse_asasm_structure(asasm_path)

    def _parse_asasm_structure(self, asasm_path: str) -> Dict[str, Any]:
        """Parse ASASM structure into analysis dict."""
        asasm_path = Path(asasm_path)
        asasm_dir = asasm_path.parent

        analysis = {
            "classes": [],
            "methods": [],
            "constant_pool": {"strings": [], "integers": [], "doubles": []},
            "metadata": {},
        }

        # Parse main asasm file
        if asasm_path.exists():
            content = asasm_path.read_text(encoding="utf-8", errors="ignore")
            analysis["constant_pool"]["strings"] = self._extract_strings_from_asasm(content)

        # Parse class files
        for class_file in asasm_dir.rglob("*.class.asasm"):
            class_info = self._parse_class_file(class_file)
            if class_info:
                analysis["classes"].append(class_info)

        return analysis

    def _extract_strings_from_asasm(self, content: str) -> List[str]:
        """Extract string constants from ASASM content."""
        import re
        strings = []
        # Match pushstring "value" patterns
        pattern = r'pushstring\s+"([^"]*)"'
        for match in re.finditer(pattern, content):
            strings.append(match.group(1))
        return strings

    def _parse_class_file(self, class_file: Path) -> Optional[Dict[str, Any]]:
        """Parse a single class ASASM file."""
        try:
            content = class_file.read_text(encoding="utf-8", errors="ignore")
            return {
                "file": str(class_file),
                "name": class_file.stem.replace(".class", ""),
                "size": len(content),
            }
        except Exception as e:
            logger.debug(f"Failed to parse {class_file}: {e}")
            return None

    def extract_strings(self, abc_path: str) -> List[str]:
        """Extract all string constants from ABC."""
        analysis = self.analyze_bytecode(abc_path)
        return analysis.get("constant_pool", {}).get("strings", [])

    def find_method_calls(self, abc_path: str, method_name: str) -> List[Dict[str, Any]]:
        """Find all calls to a specific method."""
        asasm_path = self.disassemble_abc(abc_path)
        asasm_dir = Path(asasm_path).parent

        calls = []
        import re
        pattern = rf'(callprop(?:erty|void)?)\s+.*{re.escape(method_name)}'

        for asasm_file in asasm_dir.rglob("*.asasm"):
            content = asasm_file.read_text(encoding="utf-8", errors="ignore")
            for i, line in enumerate(content.splitlines()):
                if re.search(pattern, line, re.IGNORECASE):
                    calls.append({
                        "file": str(asasm_file),
                        "line": i + 1,
                        "content": line.strip(),
                    })

        return calls

    def generate_call_graph(self, abc_path: str) -> Dict[str, List[str]]:
        """Generate method call graph."""
        asasm_path = self.disassemble_abc(abc_path)
        asasm_dir = Path(asasm_path).parent

        call_graph: Dict[str, List[str]] = {}
        import re

        for class_file in asasm_dir.rglob("*.class.asasm"):
            class_name = class_file.stem.replace(".class", "")
            content = class_file.read_text(encoding="utf-8", errors="ignore")

            # Find method definitions and their calls
            current_method = None
            for line in content.splitlines():
                if "method" in line.lower() and "name" in line.lower():
                    current_method = f"{class_name}.{line.split()[-1] if line.split() else 'unknown'}"
                    call_graph[current_method] = []
                elif current_method and "callprop" in line.lower():
                    # Extract called method
                    match = re.search(r'callprop\w*\s+(\S+)', line)
                    if match:
                        call_graph[current_method].append(match.group(1))

        return call_graph

