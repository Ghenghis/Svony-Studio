"""
Svony Studio - Reverse Engineering Tools
SWF analysis, ABC bytecode, deobfuscation

Lazy imports to prevent startup delays.
"""

__all__ = [
    'ABCBrowser', 'SWFStructureAnalyzer', 'ClassHierarchyAnalyzer',
    'ScriptExtractor', 'Deobfuscator'
]

def __getattr__(name):
    """Lazy import classes"""
    if name == 'ABCBrowser':
        from .abc_browser import ABCBrowser
        return ABCBrowser
    elif name == 'SWFStructureAnalyzer':
        from .swf_structure import SWFStructureAnalyzer
        return SWFStructureAnalyzer
    elif name == 'ClassHierarchyAnalyzer':
        from .class_hierarchy import ClassHierarchyAnalyzer
        return ClassHierarchyAnalyzer
    elif name == 'ScriptExtractor':
        from .script_extractor import ScriptExtractor
        return ScriptExtractor
    elif name == 'Deobfuscator':
        from .deobfuscator import Deobfuscator
        return Deobfuscator
    raise AttributeError(f"module 'reverse_engineering' has no attribute '{name}'")
