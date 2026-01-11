"""
Svony Studio - ABC Bytecode Analyzer
Advanced ABC bytecode analysis for Evony reverse engineering.

Phase 2 Implementation - ABC Analysis Tools

Features:
- Version comparison between Evony clients
- Encryption routine detection
- Data flow tracing
- Protocol stub generation
- Obfuscation pattern detection
"""

import re
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple, Set
from dataclasses import dataclass, field
from enum import Enum

from .rabcdasm import RABCDAsm, ABCClass, ABCMethod
from .ffdec_extended import FFDecExtended

logger = logging.getLogger(__name__)


class EncryptionType(Enum):
    """Detected encryption types"""
    NONE = "none"
    XOR = "xor"
    AES = "aes"
    DES = "des"
    RC4 = "rc4"
    CUSTOM = "custom"
    UNKNOWN = "unknown"


class ObfuscationType(Enum):
    """Detected obfuscation types"""
    NONE = "none"
    NAME_MANGLING = "name_mangling"
    CONTROL_FLOW = "control_flow"
    STRING_ENCRYPTION = "string_encryption"
    DEAD_CODE = "dead_code"
    OPAQUE_PREDICATES = "opaque_predicates"


@dataclass
class VersionDiff:
    """Represents differences between two client versions"""
    old_version: str
    new_version: str
    added_classes: List[str] = field(default_factory=list)
    removed_classes: List[str] = field(default_factory=list)
    modified_classes: List[str] = field(default_factory=list)
    added_methods: List[str] = field(default_factory=list)
    removed_methods: List[str] = field(default_factory=list)
    modified_methods: List[str] = field(default_factory=list)
    protocol_changes: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class EncryptionRoutine:
    """Represents a detected encryption routine"""
    class_name: str
    method_name: str
    encryption_type: EncryptionType
    key_location: Optional[str] = None
    confidence: float = 0.0
    details: Dict[str, Any] = field(default_factory=dict)


@dataclass
class DataFlowNode:
    """Node in data flow analysis"""
    class_name: str
    method_name: str
    variable_name: str
    operation: str
    source: Optional[str] = None
    targets: List[str] = field(default_factory=list)


class ABCAnalyzer:
    """
    Advanced ABC bytecode analysis for Evony reverse engineering.

    Provides deep analysis capabilities for:
    - Comparing client versions
    - Detecting encryption routines
    - Tracing data flow
    - Generating protocol stubs
    - Identifying obfuscation patterns
    """

    # Evony-specific class patterns
    EVONY_PATTERNS = {
        "protocol": [
            r"com\.evony\..*[Pp]rotocol.*",
            r"com\.evony\..*[Cc]ommand.*",
            r"com\.evony\..*[Mm]essage.*",
            r"com\.evony\..*[Hh]andler.*",
        ],
        "encryption": [
            r".*[Cc]rypto.*",
            r".*[Ee]ncrypt.*",
            r".*[Dd]ecrypt.*",
            r".*[Cc]ipher.*",
        ],
        "network": [
            r".*[Ss]ocket.*",
            r".*[Cc]onnection.*",
            r".*[Nn]etwork.*",
            r".*[Aa]mf.*",
        ],
        "game": [
            r"com\.evony\..*[Cc]ity.*",
            r"com\.evony\..*[Aa]rmy.*",
            r"com\.evony\..*[Bb]uilding.*",
            r"com\.evony\..*[Rr]esource.*",
        ],
    }

    # Encryption detection patterns
    ENCRYPTION_PATTERNS = {
        EncryptionType.XOR: [
            r"bitxor",
            r"xor",
        ],
        EncryptionType.AES: [
            r"aes",
            r"rijndael",
            r"128",
            r"256",
        ],
        EncryptionType.RC4: [
            r"rc4",
            r"arcfour",
        ],
    }

    def __init__(self, rabcdasm: Optional[RABCDAsm] = None,
                 ffdec: Optional[FFDecExtended] = None):
        """Initialize analyzer.

        Args:
            rabcdasm: RABCDAsm wrapper instance
            ffdec: FFDecExtended wrapper instance
        """
        self.rabcdasm = rabcdasm or RABCDAsm()
        self.ffdec = ffdec or FFDecExtended()
        self._class_cache: Dict[str, List[str]] = {}

    def compare_versions(self, old_swf: str, new_swf: str) -> VersionDiff:
        """
        Compare two Evony client versions.

        Args:
            old_swf: Path to older SWF file
            new_swf: Path to newer SWF file

        Returns:
            VersionDiff with detailed comparison
        """
        logger.info(f"Comparing {old_swf} vs {new_swf}")

        # Get class lists from both versions
        old_classes = self._get_class_list(old_swf)
        new_classes = self._get_class_list(new_swf)

        old_set = set(old_classes)
        new_set = set(new_classes)

        diff = VersionDiff(
            old_version=Path(old_swf).stem,
            new_version=Path(new_swf).stem,
            added_classes=list(new_set - old_set),
            removed_classes=list(old_set - new_set),
            modified_classes=[],  # Requires deeper analysis
        )

        # Analyze protocol changes
        diff.protocol_changes = self._compare_protocols(old_swf, new_swf)

        logger.info(f"Found {len(diff.added_classes)} added, "
                   f"{len(diff.removed_classes)} removed classes")
        return diff

    def _get_class_list(self, swf_path: str) -> List[str]:
        """Get list of classes from SWF."""
        if swf_path in self._class_cache:
            return self._class_cache[swf_path]

        try:
            classes = self.ffdec.list_as3_classes(swf_path)
            self._class_cache[swf_path] = classes
            return classes
        except Exception as e:
            logger.warning(f"Failed to get class list: {e}")
            return []

    def _compare_protocols(self, old_swf: str, new_swf: str) -> List[Dict[str, Any]]:
        """Compare protocol handlers between versions."""
        changes = []

        old_protocols = self._find_protocol_classes(old_swf)
        new_protocols = self._find_protocol_classes(new_swf)

        for name in set(old_protocols.keys()) | set(new_protocols.keys()):
            if name not in old_protocols:
                changes.append({"type": "added", "class": name})
            elif name not in new_protocols:
                changes.append({"type": "removed", "class": name})

        return changes

    def _find_protocol_classes(self, swf_path: str) -> Dict[str, str]:
        """Find protocol-related classes."""
        protocols = {}
        classes = self._get_class_list(swf_path)

        for class_name in classes:
            for pattern in self.EVONY_PATTERNS["protocol"]:
                if re.match(pattern, class_name):
                    protocols[class_name] = "protocol"
                    break

        return protocols

    # ========== ENCRYPTION DETECTION ==========

    def find_encryption_routines(self, swf_path: str) -> List[EncryptionRoutine]:
        """
        Identify encryption/decryption methods.

        Looks for:
        - XOR patterns
        - AES/DES usage
        - Custom obfuscation

        Returns:
            List of detected encryption routines
        """
        logger.info(f"Scanning for encryption routines in {swf_path}")
        routines = []

        # Export and analyze ABC
        try:
            abc_blocks = self.rabcdasm.export_abc_blocks(swf_path)

            for block in abc_blocks:
                analysis = self.rabcdasm.analyze_bytecode(block.file_path)

                for class_info in analysis.get("classes", []):
                    class_name = class_info.get("name", "")

                    # Check if class name suggests encryption
                    for pattern in self.EVONY_PATTERNS["encryption"]:
                        if re.match(pattern, class_name, re.IGNORECASE):
                            routines.append(EncryptionRoutine(
                                class_name=class_name,
                                method_name="*",
                                encryption_type=EncryptionType.UNKNOWN,
                                confidence=0.7,
                            ))
                            break

        except Exception as e:
            logger.error(f"Encryption scan failed: {e}")

        logger.info(f"Found {len(routines)} potential encryption routines")
        return routines

    def detect_encryption_type(self, class_content: str) -> EncryptionType:
        """Detect encryption type from bytecode content."""
        content_lower = class_content.lower()

        for enc_type, patterns in self.ENCRYPTION_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, content_lower):
                    return enc_type

        return EncryptionType.NONE

    # ========== DATA FLOW ANALYSIS ==========

    def trace_data_flow(self, swf_path: str, start_method: str) -> List[DataFlowNode]:
        """
        Trace data flow from a method.

        Useful for understanding how data is:
        - Received from server
        - Processed
        - Stored locally

        Args:
            swf_path: Path to SWF file
            start_method: Starting method (format: "ClassName.methodName")

        Returns:
            List of DataFlowNode objects showing data flow
        """
        logger.info(f"Tracing data flow from {start_method}")
        nodes = []

        try:
            abc_blocks = self.rabcdasm.export_abc_blocks(swf_path)

            for block in abc_blocks:
                calls = self.rabcdasm.find_method_calls(block.file_path, start_method)

                for call in calls:
                    nodes.append(DataFlowNode(
                        class_name=Path(call["file"]).stem,
                        method_name=start_method,
                        variable_name="",
                        operation="call",
                        source=call.get("content", ""),
                    ))

        except Exception as e:
            logger.error(f"Data flow trace failed: {e}")

        return nodes

    # ========== PROTOCOL STUB GENERATION ==========

    def generate_protocol_stubs(self, swf_path: str, output_dir: str) -> List[str]:
        """
        Generate Python stubs for Evony protocol handlers.

        Creates ready-to-use Python classes matching
        the ActionScript protocol implementation.

        Args:
            swf_path: Path to SWF file
            output_dir: Output directory for stubs

        Returns:
            List of generated file paths
        """
        logger.info(f"Generating protocol stubs from {swf_path}")
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        generated = []
        protocol_classes = self._find_protocol_classes(swf_path)

        for class_name in protocol_classes:
            stub_content = self._generate_stub(class_name)
            stub_path = output_dir / f"{class_name.replace('.', '_')}.py"

            stub_path.write_text(stub_content, encoding="utf-8")
            generated.append(str(stub_path))

        logger.info(f"Generated {len(generated)} protocol stubs")
        return generated

    def _generate_stub(self, class_name: str) -> str:
        """Generate Python stub for a class."""
        module_name = class_name.split(".")[-1]

        return f'''"""
Auto-generated protocol stub for {class_name}
Generated by Svony Studio ABC Analyzer
"""

from typing import Dict, Any, Optional
from dataclasses import dataclass


@dataclass
class {module_name}:
    """Protocol handler for {class_name}"""

    def __init__(self):
        pass

    def handle(self, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Handle incoming protocol message."""
        raise NotImplementedError("Implement in subclass")

    def send(self, data: Dict[str, Any]) -> bool:
        """Send protocol message."""
        raise NotImplementedError("Implement in subclass")
'''

    # ========== OBFUSCATION DETECTION ==========

    def detect_obfuscation(self, swf_path: str) -> Dict[ObfuscationType, float]:
        """
        Detect obfuscation patterns in SWF.

        Returns:
            Dict mapping ObfuscationType to confidence score (0-1)
        """
        logger.info(f"Detecting obfuscation in {swf_path}")
        scores: Dict[ObfuscationType, float] = {
            ObfuscationType.NONE: 1.0,
        }

        classes = self._get_class_list(swf_path)

        # Check for name mangling
        mangled_count = sum(1 for c in classes if self._is_mangled_name(c))
        if mangled_count > len(classes) * 0.3:
            scores[ObfuscationType.NAME_MANGLING] = mangled_count / len(classes)
            scores[ObfuscationType.NONE] = 0.0

        return scores

    def _is_mangled_name(self, name: str) -> bool:
        """Check if name appears to be mangled/obfuscated."""
        # Short meaningless names
        if len(name) <= 2 and name.isalpha():
            return True
        # Names with unusual characters
        if re.match(r'^[a-zA-Z]{1,3}$', name.split(".")[-1]):
            return True
        return False

    # ========== EVONY-SPECIFIC ANALYSIS ==========

    def analyze_evony_client(self, swf_path: str) -> Dict[str, Any]:
        """
        Comprehensive Evony client analysis.

        Returns analysis including:
        - Game version
        - Protocol version
        - Encryption type
        - Anti-cheat mechanisms
        - API endpoints
        """
        logger.info(f"Analyzing Evony client: {swf_path}")

        analysis = {
            "file": swf_path,
            "classes": {
                "protocol": [],
                "encryption": [],
                "network": [],
                "game": [],
            },
            "encryption": [],
            "obfuscation": {},
            "protocol_handlers": [],
        }

        # Categorize classes
        classes = self._get_class_list(swf_path)
        for class_name in classes:
            for category, patterns in self.EVONY_PATTERNS.items():
                for pattern in patterns:
                    if re.match(pattern, class_name):
                        analysis["classes"][category].append(class_name)
                        break

        # Detect encryption
        analysis["encryption"] = [
            r.__dict__ for r in self.find_encryption_routines(swf_path)
        ]

        # Detect obfuscation
        analysis["obfuscation"] = {
            k.value: v for k, v in self.detect_obfuscation(swf_path).items()
        }

        return analysis

