"""
Svony Studio - Evony Class Browser
Browse and analyze Evony client ActionScript classes
"""
import re
from pathlib import Path
from typing import Dict, List, Optional, Set
from dataclasses import dataclass, field
from enum import Enum


class ClassType(Enum):
    """Types of ActionScript classes"""
    CLASS = "class"
    INTERFACE = "interface"
    ENUM = "enum"
    FUNCTION = "function"


@dataclass
class ASMethod:
    """ActionScript method definition"""
    name: str
    return_type: str = "void"
    parameters: List[str] = field(default_factory=list)
    access: str = "public"
    is_static: bool = False
    is_override: bool = False
    line_number: int = 0


@dataclass
class ASProperty:
    """ActionScript property definition"""
    name: str
    property_type: str = "Object"
    access: str = "public"
    is_static: bool = False
    is_const: bool = False
    default_value: Optional[str] = None
    line_number: int = 0


@dataclass
class ASClass:
    """ActionScript class definition"""
    name: str
    package: str = ""
    class_type: ClassType = ClassType.CLASS
    extends: Optional[str] = None
    implements: List[str] = field(default_factory=list)
    methods: List[ASMethod] = field(default_factory=list)
    properties: List[ASProperty] = field(default_factory=list)
    imports: List[str] = field(default_factory=list)
    file_path: str = ""
    
    @property
    def full_name(self) -> str:
        if self.package:
            return f"{self.package}.{self.name}"
        return self.name


class EvonyClassBrowser:
    """
    Browser for Evony ActionScript classes
    """
    
    # Known Evony packages
    EVONY_PACKAGES = {
        "com.evony.client": "Client UI and game logic",
        "com.evony.client.view": "UI views and components",
        "com.evony.client.model": "Data models",
        "com.evony.client.controller": "Game controllers",
        "com.evony.client.net": "Network communication",
        "com.evony.common": "Shared utilities",
        "com.evony.common.vo": "Value objects",
        "com.evony.common.constants": "Game constants",
        "com.evony.protocol": "Server protocol",
    }
    
    # Known important classes
    IMPORTANT_CLASSES = [
        "GameClient",
        "LoginManager",
        "ServerConnection",
        "CommandSender",
        "CityManager",
        "ArmyManager",
        "AllianceManager",
        "MapView",
        "ChatManager",
        "ResourceManager",
    ]
    
    def __init__(self):
        self.classes: Dict[str, ASClass] = {}
        self.packages: Dict[str, List[str]] = {}
        self._script_dir: Optional[Path] = None
    
    def load_scripts(self, scripts_dir: str):
        """Load all scripts from directory"""
        self._script_dir = Path(scripts_dir)
        self.classes.clear()
        self.packages.clear()
        
        if not self._script_dir.exists():
            return
        
        for as_file in self._script_dir.rglob("*.as"):
            self._parse_file(as_file)
        
        # Build package index
        for class_name, cls in self.classes.items():
            pkg = cls.package or "(default)"
            if pkg not in self.packages:
                self.packages[pkg] = []
            self.packages[pkg].append(class_name)
    
    def _parse_file(self, file_path: Path):
        """Parse a single ActionScript file"""
        try:
            content = file_path.read_text(encoding='utf-8', errors='ignore')
        except Exception:
            return
        
        # Extract package
        pkg_match = re.search(r'package\s+([\w.]+)', content)
        package = pkg_match.group(1) if pkg_match else ""
        
        # Extract class/interface
        class_match = re.search(
            r'(public\s+)?(class|interface)\s+(\w+)'
            r'(?:\s+extends\s+(\w+))?'
            r'(?:\s+implements\s+([\w,\s]+))?',
            content
        )
        
        if not class_match:
            return
        
        class_type = ClassType.INTERFACE if class_match.group(2) == "interface" else ClassType.CLASS
        class_name = class_match.group(3)
        extends = class_match.group(4)
        implements = []
        if class_match.group(5):
            implements = [i.strip() for i in class_match.group(5).split(',')]
        
        # Create class object
        cls = ASClass(
            name=class_name,
            package=package,
            class_type=class_type,
            extends=extends,
            implements=implements,
            file_path=str(file_path)
        )
        
        # Extract imports
        cls.imports = re.findall(r'import\s+([\w.]+);', content)
        
        # Extract methods
        cls.methods = self._extract_methods(content)
        
        # Extract properties
        cls.properties = self._extract_properties(content)
        
        self.classes[cls.full_name] = cls
    
    def _extract_methods(self, content: str) -> List[ASMethod]:
        """Extract method definitions"""
        methods = []
        
        # Pattern for method definitions
        method_pattern = re.compile(
            r'(public|private|protected|internal)?\s*'
            r'(static\s+)?'
            r'(override\s+)?'
            r'function\s+(\w+)\s*\(([^)]*)\)\s*'
            r'(?::\s*(\w+))?',
            re.MULTILINE
        )
        
        for i, match in enumerate(method_pattern.finditer(content)):
            method = ASMethod(
                name=match.group(4),
                access=match.group(1) or "internal",
                is_static=bool(match.group(2)),
                is_override=bool(match.group(3)),
                return_type=match.group(6) or "void",
                line_number=content[:match.start()].count('\n') + 1
            )
            
            # Parse parameters
            params = match.group(5).strip()
            if params:
                method.parameters = [p.strip() for p in params.split(',')]
            
            methods.append(method)
        
        return methods
    
    def _extract_properties(self, content: str) -> List[ASProperty]:
        """Extract property definitions"""
        properties = []
        
        # Pattern for var/const definitions
        prop_pattern = re.compile(
            r'(public|private|protected|internal)?\s*'
            r'(static\s+)?'
            r'(var|const)\s+(\w+)\s*'
            r'(?::\s*(\w+))?'
            r'(?:\s*=\s*([^;]+))?',
            re.MULTILINE
        )
        
        for match in prop_pattern.finditer(content):
            prop = ASProperty(
                name=match.group(4),
                access=match.group(1) or "internal",
                is_static=bool(match.group(2)),
                is_const=match.group(3) == "const",
                property_type=match.group(5) or "Object",
                default_value=match.group(6).strip() if match.group(6) else None,
                line_number=content[:match.start()].count('\n') + 1
            )
            properties.append(prop)
        
        return properties
    
    def get_class(self, full_name: str) -> Optional[ASClass]:
        """Get class by full name"""
        return self.classes.get(full_name)
    
    def get_classes_in_package(self, package: str) -> List[ASClass]:
        """Get all classes in a package"""
        return [
            self.classes[name] 
            for name in self.packages.get(package, [])
        ]
    
    def search_classes(self, query: str) -> List[ASClass]:
        """Search classes by name"""
        query_lower = query.lower()
        return [
            cls for cls in self.classes.values()
            if query_lower in cls.name.lower() or query_lower in cls.full_name.lower()
        ]
    
    def search_methods(self, query: str) -> List[tuple]:
        """Search methods across all classes"""
        query_lower = query.lower()
        results = []
        
        for cls in self.classes.values():
            for method in cls.methods:
                if query_lower in method.name.lower():
                    results.append((cls, method))
        
        return results
    
    def get_evony_classes(self) -> List[ASClass]:
        """Get all Evony-specific classes"""
        evony_classes = []
        
        for cls in self.classes.values():
            if any(cls.package.startswith(pkg) for pkg in self.EVONY_PACKAGES):
                evony_classes.append(cls)
        
        return evony_classes
    
    def get_class_hierarchy(self, class_name: str) -> List[str]:
        """Get inheritance hierarchy for a class"""
        hierarchy = []
        current = self.get_class(class_name)
        
        while current:
            hierarchy.append(current.full_name)
            if current.extends:
                # Try to find parent class
                current = self.get_class(current.extends)
                if not current:
                    # Try with common packages
                    for pkg in self.EVONY_PACKAGES:
                        current = self.get_class(f"{pkg}.{current.extends}" if current else "")
                        if current:
                            break
            else:
                current = None
        
        return hierarchy
    
    def get_statistics(self) -> Dict:
        """Get statistics about loaded classes"""
        total_methods = sum(len(c.methods) for c in self.classes.values())
        total_properties = sum(len(c.properties) for c in self.classes.values())
        
        return {
            "total_classes": len(self.classes),
            "total_packages": len(self.packages),
            "total_methods": total_methods,
            "total_properties": total_properties,
            "evony_classes": len(self.get_evony_classes()),
        }


# Singleton
_browser: Optional[EvonyClassBrowser] = None

def get_class_browser() -> EvonyClassBrowser:
    """Get singleton class browser"""
    global _browser
    if _browser is None:
        _browser = EvonyClassBrowser()
    return _browser
