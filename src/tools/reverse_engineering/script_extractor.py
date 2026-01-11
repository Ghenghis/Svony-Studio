"""
Svony Studio - Script Extractor
Extract and analyze ActionScript from SWF files
"""
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from pathlib import Path
import re


@dataclass
class ExtractedScript:
    """Extracted script data"""
    name: str
    class_name: str
    package: str
    source: str
    frame: int = 0
    script_type: str = "class"  # class, frame, document
    imports: List[str] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)
    
    @property
    def full_name(self) -> str:
        if self.package:
            return f"{self.package}.{self.class_name}"
        return self.class_name
    
    @property
    def line_count(self) -> int:
        return len(self.source.splitlines())
    
    def to_dict(self) -> Dict:
        return {
            "name": self.name,
            "class": self.class_name,
            "package": self.package,
            "full_name": self.full_name,
            "type": self.script_type,
            "lines": self.line_count,
            "imports": len(self.imports),
            "dependencies": len(self.dependencies)
        }


class ScriptExtractor:
    """
    Extract ActionScript source code from SWF files.
    Works with decompiled output from FFDec/JPEXS.
    """
    
    # Patterns for parsing ActionScript
    PACKAGE_PATTERN = re.compile(r'package\s+([\w.]+)?')
    CLASS_PATTERN = re.compile(r'(?:public\s+)?(?:final\s+)?(?:dynamic\s+)?class\s+(\w+)')
    INTERFACE_PATTERN = re.compile(r'(?:public\s+)?interface\s+(\w+)')
    IMPORT_PATTERN = re.compile(r'import\s+([\w.*]+);')
    EXTENDS_PATTERN = re.compile(r'extends\s+([\w.]+)')
    IMPLEMENTS_PATTERN = re.compile(r'implements\s+([\w.,\s]+)')
    FUNCTION_PATTERN = re.compile(r'(?:public|private|protected|internal)?\s*(?:static\s+)?function\s+(\w+)')
    VAR_PATTERN = re.compile(r'(?:public|private|protected|internal)?\s*(?:static\s+)?var\s+(\w+)')
    
    def __init__(self):
        self.scripts: Dict[str, ExtractedScript] = {}
        self.packages: Dict[str, List[str]] = {}
    
    def extract_from_source(self, source: str, name: str = "Script") -> ExtractedScript:
        """Extract script info from ActionScript source"""
        # Find package
        package = ""
        pkg_match = self.PACKAGE_PATTERN.search(source)
        if pkg_match:
            package = pkg_match.group(1) or ""
        
        # Find class name
        class_name = name
        class_match = self.CLASS_PATTERN.search(source)
        if class_match:
            class_name = class_match.group(1)
            script_type = "class"
        else:
            iface_match = self.INTERFACE_PATTERN.search(source)
            if iface_match:
                class_name = iface_match.group(1)
                script_type = "interface"
            else:
                script_type = "frame"
        
        # Find imports
        imports = self.IMPORT_PATTERN.findall(source)
        
        # Find dependencies (extends/implements)
        dependencies = []
        extends_match = self.EXTENDS_PATTERN.search(source)
        if extends_match:
            dependencies.append(extends_match.group(1))
        
        implements_match = self.IMPLEMENTS_PATTERN.search(source)
        if implements_match:
            interfaces = implements_match.group(1).split(',')
            dependencies.extend(i.strip() for i in interfaces)
        
        script = ExtractedScript(
            name=name,
            class_name=class_name,
            package=package,
            source=source,
            script_type=script_type,
            imports=imports,
            dependencies=dependencies
        )
        
        self.scripts[script.full_name] = script
        
        # Update packages
        if package not in self.packages:
            self.packages[package] = []
        self.packages[package].append(class_name)
        
        return script
    
    def extract_from_file(self, filepath: str) -> Optional[ExtractedScript]:
        """Extract script from .as file"""
        path = Path(filepath)
        if not path.exists():
            return None
        
        source = path.read_text(encoding='utf-8', errors='replace')
        return self.extract_from_source(source, path.stem)
    
    def extract_from_directory(self, dirpath: str) -> List[ExtractedScript]:
        """Extract all scripts from directory"""
        path = Path(dirpath)
        scripts = []
        
        for as_file in path.rglob("*.as"):
            script = self.extract_from_file(str(as_file))
            if script:
                scripts.append(script)
        
        return scripts
    
    def get_script(self, name: str) -> Optional[ExtractedScript]:
        """Get script by full name"""
        return self.scripts.get(name)
    
    def search_scripts(self, pattern: str) -> List[ExtractedScript]:
        """Search scripts by name pattern"""
        pattern_lower = pattern.lower()
        return [
            s for s in self.scripts.values()
            if pattern_lower in s.full_name.lower()
        ]
    
    def search_in_source(self, pattern: str) -> List[Tuple[ExtractedScript, List[int]]]:
        """Search pattern in source code, return scripts and line numbers"""
        results = []
        
        for script in self.scripts.values():
            lines = script.source.splitlines()
            matches = []
            
            for i, line in enumerate(lines, 1):
                if pattern.lower() in line.lower():
                    matches.append(i)
            
            if matches:
                results.append((script, matches))
        
        return results
    
    def get_functions(self, script_name: str) -> List[str]:
        """Get all functions in a script"""
        script = self.get_script(script_name)
        if not script:
            return []
        
        return self.FUNCTION_PATTERN.findall(script.source)
    
    def get_variables(self, script_name: str) -> List[str]:
        """Get all variables in a script"""
        script = self.get_script(script_name)
        if not script:
            return []
        
        return self.VAR_PATTERN.findall(script.source)
    
    def get_dependency_graph(self) -> Dict[str, List[str]]:
        """Get dependency graph for all scripts"""
        graph = {}
        
        for name, script in self.scripts.items():
            deps = []
            
            # Add explicit dependencies
            deps.extend(script.dependencies)
            
            # Add imported classes (not wildcards)
            for imp in script.imports:
                if not imp.endswith('*'):
                    deps.append(imp)
            
            graph[name] = deps
        
        return graph
    
    def find_circular_dependencies(self) -> List[List[str]]:
        """Find circular dependencies"""
        graph = self.get_dependency_graph()
        cycles = []
        visited = set()
        rec_stack = set()
        
        def dfs(node: str, path: List[str]):
            visited.add(node)
            rec_stack.add(node)
            path.append(node)
            
            for neighbor in graph.get(node, []):
                if neighbor in self.scripts:
                    if neighbor not in visited:
                        dfs(neighbor, path.copy())
                    elif neighbor in rec_stack:
                        cycle_start = path.index(neighbor)
                        cycles.append(path[cycle_start:] + [neighbor])
            
            rec_stack.remove(node)
        
        for node in graph:
            if node not in visited:
                dfs(node, [])
        
        return cycles
    
    def export_to_files(self, output_dir: str):
        """Export all scripts to files preserving package structure"""
        base_path = Path(output_dir)
        
        for script in self.scripts.values():
            # Create package directory structure
            if script.package:
                pkg_path = base_path / script.package.replace('.', '/')
            else:
                pkg_path = base_path
            
            pkg_path.mkdir(parents=True, exist_ok=True)
            
            # Write script
            file_path = pkg_path / f"{script.class_name}.as"
            file_path.write_text(script.source, encoding='utf-8')
    
    def get_statistics(self) -> Dict:
        """Get extraction statistics"""
        total_lines = sum(s.line_count for s in self.scripts.values())
        total_imports = sum(len(s.imports) for s in self.scripts.values())
        
        by_type = {}
        for script in self.scripts.values():
            by_type[script.script_type] = by_type.get(script.script_type, 0) + 1
        
        return {
            "total_scripts": len(self.scripts),
            "total_packages": len(self.packages),
            "total_lines": total_lines,
            "total_imports": total_imports,
            "by_type": by_type,
            "avg_lines": total_lines // max(1, len(self.scripts))
        }
