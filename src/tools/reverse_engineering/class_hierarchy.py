"""
Svony Studio - Class Hierarchy Analyzer
Analyze and visualize ActionScript class hierarchies from SWF/ABC
"""
from typing import Dict, List, Optional, Set
from dataclasses import dataclass, field


@dataclass
class ClassNode:
    """Represents a class in the hierarchy"""
    name: str
    package: str = ""
    superclass: str = ""
    interfaces: List[str] = field(default_factory=list)
    methods: List[str] = field(default_factory=list)
    properties: List[str] = field(default_factory=list)
    is_interface: bool = False
    is_final: bool = False
    is_dynamic: bool = False
    children: List[str] = field(default_factory=list)
    
    @property
    def full_name(self) -> str:
        if self.package:
            return f"{self.package}.{self.name}"
        return self.name
    
    def to_dict(self) -> Dict:
        return {
            "name": self.name,
            "package": self.package,
            "full_name": self.full_name,
            "superclass": self.superclass,
            "interfaces": self.interfaces,
            "methods": len(self.methods),
            "properties": len(self.properties),
            "is_interface": self.is_interface,
            "children": self.children
        }


class ClassHierarchyAnalyzer:
    """
    Analyze ActionScript class hierarchies from decompiled SWF data.
    Builds inheritance trees and interface relationships.
    """
    
    # Common Flash/Flex base classes
    BUILTIN_CLASSES = {
        "Object", "Array", "String", "Number", "int", "uint", "Boolean",
        "Function", "Class", "Date", "Error", "RegExp", "XML", "XMLList",
        "MovieClip", "Sprite", "DisplayObject", "DisplayObjectContainer",
        "EventDispatcher", "Event", "MouseEvent", "KeyboardEvent",
        "Loader", "URLLoader", "URLRequest", "Socket", "ByteArray",
        "BitmapData", "Bitmap", "Graphics", "TextField", "TextFormat"
    }
    
    def __init__(self):
        self.classes: Dict[str, ClassNode] = {}
        self.interfaces: Dict[str, ClassNode] = {}
        self._inheritance_cache: Dict[str, List[str]] = {}
    
    def add_class(self, name: str, package: str = "", 
                  superclass: str = "Object",
                  interfaces: List[str] = None,
                  methods: List[str] = None,
                  properties: List[str] = None,
                  is_interface: bool = False,
                  is_final: bool = False,
                  is_dynamic: bool = False) -> ClassNode:
        """Add a class to the hierarchy"""
        node = ClassNode(
            name=name,
            package=package,
            superclass=superclass,
            interfaces=interfaces or [],
            methods=methods or [],
            properties=properties or [],
            is_interface=is_interface,
            is_final=is_final,
            is_dynamic=is_dynamic
        )
        
        full_name = node.full_name
        
        if is_interface:
            self.interfaces[full_name] = node
        else:
            self.classes[full_name] = node
        
        # Update parent's children list
        if superclass and superclass in self.classes:
            self.classes[superclass].children.append(full_name)
        
        # Clear cache
        self._inheritance_cache.clear()
        
        return node
    
    def get_class(self, name: str) -> Optional[ClassNode]:
        """Get class by name"""
        return self.classes.get(name) or self.interfaces.get(name)
    
    def get_inheritance_chain(self, class_name: str) -> List[str]:
        """Get full inheritance chain for a class"""
        if class_name in self._inheritance_cache:
            return self._inheritance_cache[class_name]
        
        chain = []
        current = class_name
        visited = set()
        
        while current and current not in visited:
            visited.add(current)
            chain.append(current)
            
            node = self.get_class(current)
            if node and node.superclass:
                current = node.superclass
            else:
                break
        
        self._inheritance_cache[class_name] = chain
        return chain
    
    def get_subclasses(self, class_name: str, recursive: bool = True) -> List[str]:
        """Get all subclasses of a class"""
        subclasses = []
        
        node = self.get_class(class_name)
        if not node:
            return subclasses
        
        for child in node.children:
            subclasses.append(child)
            if recursive:
                subclasses.extend(self.get_subclasses(child, recursive=True))
        
        return subclasses
    
    def get_implementers(self, interface_name: str) -> List[str]:
        """Get all classes implementing an interface"""
        implementers = []
        
        for class_name, node in self.classes.items():
            if interface_name in node.interfaces:
                implementers.append(class_name)
        
        return implementers
    
    def find_common_ancestor(self, class1: str, class2: str) -> Optional[str]:
        """Find common ancestor of two classes"""
        chain1 = set(self.get_inheritance_chain(class1))
        chain2 = self.get_inheritance_chain(class2)
        
        for cls in chain2:
            if cls in chain1:
                return cls
        
        return None
    
    def get_methods_inherited(self, class_name: str) -> Dict[str, str]:
        """Get all methods with their defining class"""
        methods = {}
        chain = self.get_inheritance_chain(class_name)
        
        # Process from base to derived (reversed)
        for cls in reversed(chain):
            node = self.get_class(cls)
            if node:
                for method in node.methods:
                    methods[method] = cls
        
        return methods
    
    def search_classes(self, pattern: str) -> List[ClassNode]:
        """Search classes by name pattern"""
        pattern_lower = pattern.lower()
        results = []
        
        for name, node in self.classes.items():
            if pattern_lower in name.lower():
                results.append(node)
        
        for name, node in self.interfaces.items():
            if pattern_lower in name.lower():
                results.append(node)
        
        return results
    
    def get_packages(self) -> Dict[str, List[str]]:
        """Get classes organized by package"""
        packages: Dict[str, List[str]] = {}
        
        for name, node in self.classes.items():
            pkg = node.package or "(default)"
            if pkg not in packages:
                packages[pkg] = []
            packages[pkg].append(node.name)
        
        return packages
    
    def build_tree_text(self, root: str = "Object", indent: int = 0) -> str:
        """Build text representation of class tree"""
        lines = []
        prefix = "  " * indent
        
        node = self.get_class(root)
        if node:
            marker = "[I]" if node.is_interface else "[C]"
            lines.append(f"{prefix}{marker} {root}")
            
            for child in sorted(node.children):
                lines.append(self.build_tree_text(child, indent + 1))
        else:
            lines.append(f"{prefix}[?] {root}")
        
        return "\n".join(lines)
    
    def get_statistics(self) -> Dict:
        """Get hierarchy statistics"""
        total_methods = sum(len(n.methods) for n in self.classes.values())
        total_props = sum(len(n.properties) for n in self.classes.values())
        
        max_depth = 0
        for class_name in self.classes:
            depth = len(self.get_inheritance_chain(class_name))
            max_depth = max(max_depth, depth)
        
        return {
            "total_classes": len(self.classes),
            "total_interfaces": len(self.interfaces),
            "total_methods": total_methods,
            "total_properties": total_props,
            "max_inheritance_depth": max_depth,
            "packages": len(self.get_packages())
        }
    
    def export_dot(self) -> str:
        """Export hierarchy as DOT graph format"""
        lines = ["digraph ClassHierarchy {"]
        lines.append("  rankdir=BT;")
        lines.append("  node [shape=box];")
        
        for name, node in self.classes.items():
            safe_name = name.replace(".", "_")
            if node.superclass:
                safe_super = node.superclass.replace(".", "_")
                lines.append(f'  "{safe_name}" -> "{safe_super}";')
            
            for iface in node.interfaces:
                safe_iface = iface.replace(".", "_")
                lines.append(f'  "{safe_name}" -> "{safe_iface}" [style=dashed];')
        
        lines.append("}")
        return "\n".join(lines)
