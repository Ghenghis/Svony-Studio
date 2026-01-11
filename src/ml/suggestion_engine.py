"""
Intelligent Suggestion Engine for Code Assistance

Provides context-aware suggestions for:
- Code completion
- Refactoring recommendations
- Best practice hints
- API usage suggestions
"""

import re
import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Optional, Set, Tuple, Any, Callable
from collections import defaultdict

logger = logging.getLogger(__name__)


class SuggestionType(Enum):
    """Types of code suggestions"""
    COMPLETION = "completion"          # Auto-complete suggestions
    REFACTOR = "refactor"              # Refactoring recommendations
    OPTIMIZATION = "optimization"      # Performance improvements
    SECURITY = "security"              # Security best practices
    STYLE = "style"                    # Code style suggestions
    DOCUMENTATION = "documentation"    # Comment/doc suggestions
    API_USAGE = "api_usage"            # Correct API usage hints
    ERROR_FIX = "error_fix"            # Potential error fixes


class SuggestionPriority(Enum):
    """Priority levels for suggestions"""
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4


@dataclass
class Suggestion:
    """A code suggestion"""
    type: SuggestionType
    title: str
    description: str
    priority: SuggestionPriority
    line_number: Optional[int] = None
    original_code: str = ""
    suggested_code: str = ""
    confidence: float = 0.8
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def is_actionable(self) -> bool:
        """Check if suggestion has a concrete fix"""
        return bool(self.suggested_code)


@dataclass
class CompletionItem:
    """Auto-completion item"""
    text: str
    kind: str  # "function", "class", "variable", "keyword", "snippet"
    detail: str = ""
    documentation: str = ""
    insert_text: str = ""
    sort_priority: int = 0


class SuggestionEngine:
    """
    Provides intelligent code suggestions based on context analysis.
    """
    
    # ActionScript 3 keywords for completion
    AS3_KEYWORDS = [
        "package", "import", "class", "interface", "extends", "implements",
        "public", "private", "protected", "internal", "static", "final",
        "override", "native", "dynamic", "function", "var", "const",
        "if", "else", "for", "while", "do", "switch", "case", "default",
        "break", "continue", "return", "throw", "try", "catch", "finally",
        "new", "delete", "typeof", "instanceof", "in", "as", "is",
        "null", "undefined", "true", "false", "this", "super",
        "void", "int", "uint", "Number", "String", "Boolean", "Object",
        "Array", "Vector", "Dictionary", "XML", "XMLList", "RegExp",
    ]
    
    # Common Flash/AS3 classes
    AS3_CLASSES = [
        "Sprite", "MovieClip", "DisplayObject", "DisplayObjectContainer",
        "Stage", "Event", "MouseEvent", "KeyboardEvent", "TimerEvent",
        "TextField", "TextFormat", "Graphics", "BitmapData", "Bitmap",
        "Sound", "SoundChannel", "SoundTransform", "NetConnection",
        "URLRequest", "URLLoader", "URLVariables", "SharedObject",
        "ByteArray", "Socket", "XMLSocket", "Timer", "Date",
        "Matrix", "Point", "Rectangle", "ColorTransform",
    ]
    
    # Common Evony-specific patterns
    EVONY_PATTERNS = {
        "sendCommand": "sendCommand(cmdId:int, data:Object):void - Send command to server",
        "processResponse": "processResponse(cmdId:int, data:Object):void - Handle server response",
        "GameClient": "Main game client class",
        "CityManager": "Manages city/town data",
        "ArmyManager": "Manages army/troop data",
        "ResourceManager": "Manages game resources",
        "AllianceManager": "Manages alliance data",
    }
    
    # Refactoring rules
    REFACTORING_RULES = [
        {
            "pattern": re.compile(r'for\s*\(\s*var\s+\w+\s*:\s*int\s*=\s*0\s*;\s*\w+\s*<\s*(\w+)\.length'),
            "type": SuggestionType.OPTIMIZATION,
            "title": "Cache array length",
            "description": "Cache array.length in a variable to avoid repeated property access",
            "template": "var len:int = {0}.length;\nfor (var i:int = 0; i < len; i++)",
        },
        {
            "pattern": re.compile(r'if\s*\(\s*(\w+)\s*!=\s*null\s*\)\s*\{?\s*(\w+)\s*\.'),
            "type": SuggestionType.STYLE,
            "title": "Use null-coalescing pattern",
            "description": "Consider using a more concise null check pattern",
            "template": "if ({0}) {{ {0}.",
        },
        {
            "pattern": re.compile(r'trace\s*\([^)]+\)'),
            "type": SuggestionType.OPTIMIZATION,
            "title": "Remove debug traces",
            "description": "trace() calls should be removed in production code",
            "template": "// trace removed",
        },
        {
            "pattern": re.compile(r'(\w+)\s*=\s*\1\s*\+\s*(\d+|"[^"]*")'),
            "type": SuggestionType.STYLE,
            "title": "Use compound assignment",
            "description": "Use += operator for cleaner code",
            "template": "{0} += {1}",
        },
        {
            "pattern": re.compile(r'new\s+Array\s*\(\s*\)'),
            "type": SuggestionType.STYLE,
            "title": "Use array literal",
            "description": "Array literals [] are more efficient than new Array()",
            "template": "[]",
        },
        {
            "pattern": re.compile(r'new\s+Object\s*\(\s*\)'),
            "type": SuggestionType.STYLE,
            "title": "Use object literal",
            "description": "Object literals {} are more efficient than new Object()",
            "template": "{}",
        },
    ]
    
    # Security suggestions
    SECURITY_SUGGESTIONS = [
        {
            "pattern": re.compile(r'password\s*=\s*"[^"]*"'),
            "type": SuggestionType.SECURITY,
            "priority": SuggestionPriority.CRITICAL,
            "title": "Hardcoded password detected",
            "description": "Never hardcode passwords. Use secure configuration or environment variables.",
        },
        {
            "pattern": re.compile(r'eval\s*\('),
            "type": SuggestionType.SECURITY,
            "priority": SuggestionPriority.CRITICAL,
            "title": "Avoid eval()",
            "description": "eval() is a security risk. Use explicit function calls instead.",
        },
        {
            "pattern": re.compile(r'ExternalInterface\.call\s*\([^,]+,\s*\w+\s*\)'),
            "type": SuggestionType.SECURITY,
            "priority": SuggestionPriority.HIGH,
            "title": "Validate ExternalInterface data",
            "description": "Always sanitize data passed to JavaScript via ExternalInterface.",
        },
    ]
    
    def __init__(self):
        self._completion_cache: Dict[str, List[CompletionItem]] = {}
        self._custom_completions: List[CompletionItem] = []
        self._learned_patterns: Dict[str, int] = defaultdict(int)
        
    def get_completions(self, code: str, cursor_pos: int, 
                        context: Optional[str] = None) -> List[CompletionItem]:
        """
        Get completion suggestions at cursor position.
        
        Args:
            code: Current code content
            cursor_pos: Cursor position in code
            context: Optional file/class context
            
        Returns:
            List of completion items
        """
        # Get the word being typed
        prefix = self._get_word_prefix(code, cursor_pos)
        
        if not prefix:
            return []
        
        completions = []
        prefix_lower = prefix.lower()
        
        # Keyword completions
        for kw in self.AS3_KEYWORDS:
            if kw.lower().startswith(prefix_lower):
                completions.append(CompletionItem(
                    text=kw,
                    kind="keyword",
                    detail="Keyword",
                    sort_priority=100,
                ))
        
        # Class completions
        for cls in self.AS3_CLASSES:
            if cls.lower().startswith(prefix_lower):
                completions.append(CompletionItem(
                    text=cls,
                    kind="class",
                    detail="Class",
                    documentation=f"Flash {cls} class",
                    sort_priority=90,
                ))
        
        # Evony-specific completions
        for name, doc in self.EVONY_PATTERNS.items():
            if name.lower().startswith(prefix_lower):
                completions.append(CompletionItem(
                    text=name,
                    kind="function" if "(" in doc else "class",
                    detail="Evony",
                    documentation=doc,
                    sort_priority=80,
                ))
        
        # Custom completions
        for item in self._custom_completions:
            if item.text.lower().startswith(prefix_lower):
                completions.append(item)
        
        # Context-aware completions
        context_items = self._get_context_completions(code, cursor_pos, prefix)
        completions.extend(context_items)
        
        # Sort by priority and learned patterns
        completions.sort(key=lambda x: (
            -self._learned_patterns.get(x.text, 0),
            -x.sort_priority,
            x.text.lower()
        ))
        
        return completions[:50]  # Limit results
    
    def _get_word_prefix(self, code: str, pos: int) -> str:
        """Extract the word prefix at cursor position"""
        if pos <= 0 or pos > len(code):
            return ""
        
        start = pos - 1
        while start >= 0 and (code[start].isalnum() or code[start] == '_'):
            start -= 1
        
        return code[start + 1:pos]
    
    def _get_context_completions(self, code: str, pos: int, 
                                  prefix: str) -> List[CompletionItem]:
        """Get completions based on surrounding context"""
        items = []
        
        # Find recent variable declarations
        var_pattern = re.compile(r'var\s+(\w+)\s*:\s*(\w+)')
        for match in var_pattern.finditer(code[:pos]):
            name = match.group(1)
            type_name = match.group(2)
            if name.lower().startswith(prefix.lower()):
                items.append(CompletionItem(
                    text=name,
                    kind="variable",
                    detail=f"var {name}:{type_name}",
                    sort_priority=110,
                ))
        
        # Find function names in scope
        func_pattern = re.compile(r'function\s+(\w+)\s*\(')
        for match in func_pattern.finditer(code[:pos]):
            name = match.group(1)
            if name.lower().startswith(prefix.lower()):
                items.append(CompletionItem(
                    text=name,
                    kind="function",
                    detail="function",
                    insert_text=f"{name}()",
                    sort_priority=105,
                ))
        
        return items
    
    def get_suggestions(self, code: str, file_path: str = "") -> List[Suggestion]:
        """
        Get all suggestions for the given code.
        
        Args:
            code: Source code to analyze
            file_path: Optional file path for context
            
        Returns:
            List of suggestions
        """
        suggestions = []
        
        # Apply refactoring rules
        for rule in self.REFACTORING_RULES:
            for match in rule["pattern"].finditer(code):
                line_num = code[:match.start()].count('\n') + 1
                suggestions.append(Suggestion(
                    type=rule["type"],
                    title=rule["title"],
                    description=rule["description"],
                    priority=SuggestionPriority.MEDIUM,
                    line_number=line_num,
                    original_code=match.group(0),
                    suggested_code=rule.get("template", ""),
                    confidence=0.85,
                ))
        
        # Apply security suggestions
        for rule in self.SECURITY_SUGGESTIONS:
            for match in rule["pattern"].finditer(code):
                line_num = code[:match.start()].count('\n') + 1
                suggestions.append(Suggestion(
                    type=rule["type"],
                    title=rule["title"],
                    description=rule["description"],
                    priority=rule["priority"],
                    line_number=line_num,
                    original_code=match.group(0),
                    confidence=0.95,
                ))
        
        # Check for missing documentation
        suggestions.extend(self._check_documentation(code))
        
        # Sort by priority
        suggestions.sort(key=lambda s: (-s.priority.value, s.line_number or 0))
        
        return suggestions
    
    def _check_documentation(self, code: str) -> List[Suggestion]:
        """Check for missing documentation"""
        suggestions = []
        
        # Find public functions without comments
        func_pattern = re.compile(
            r'(?<!/\*\*[^*]*\*/\s*)public\s+function\s+(\w+)',
            re.MULTILINE
        )
        
        for match in func_pattern.finditer(code):
            # Check if there's a doc comment before
            before = code[:match.start()]
            last_comment = before.rfind('*/')
            last_code = max(before.rfind(';'), before.rfind('}'), before.rfind('{'))
            
            if last_code > last_comment:  # No recent doc comment
                line_num = code[:match.start()].count('\n') + 1
                func_name = match.group(1)
                
                suggestions.append(Suggestion(
                    type=SuggestionType.DOCUMENTATION,
                    title=f"Add documentation for {func_name}",
                    description="Public functions should have documentation comments",
                    priority=SuggestionPriority.LOW,
                    line_number=line_num,
                    suggested_code=f"/**\n * Description of {func_name}\n */",
                    confidence=0.7,
                ))
        
        return suggestions
    
    def learn_completion(self, text: str) -> None:
        """Learn from user completion selections"""
        self._learned_patterns[text] += 1
        
    def add_custom_completion(self, item: CompletionItem) -> None:
        """Add a custom completion item"""
        self._custom_completions.append(item)
        
    def clear_learned(self) -> None:
        """Clear learned patterns"""
        self._learned_patterns.clear()
        
    def get_statistics(self) -> Dict[str, Any]:
        """Get engine statistics"""
        return {
            "keywords": len(self.AS3_KEYWORDS),
            "classes": len(self.AS3_CLASSES),
            "evony_patterns": len(self.EVONY_PATTERNS),
            "refactoring_rules": len(self.REFACTORING_RULES),
            "security_rules": len(self.SECURITY_SUGGESTIONS),
            "custom_completions": len(self._custom_completions),
            "learned_patterns": len(self._learned_patterns),
        }


# Singleton
_engine: Optional[SuggestionEngine] = None

def get_suggestion_engine() -> SuggestionEngine:
    """Get singleton suggestion engine instance"""
    global _engine
    if _engine is None:
        _engine = SuggestionEngine()
    return _engine
