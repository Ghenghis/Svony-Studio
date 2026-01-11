"""
Pattern Recognition Engine for SWF/AS3 Code Analysis

Identifies common patterns in ActionScript code including:
- Protocol handlers and message dispatchers
- Encryption/obfuscation patterns
- Network communication patterns
- Game logic patterns (combat, resources, etc.)
"""

import re
import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Optional, Set, Callable, Any
from pathlib import Path

logger = logging.getLogger(__name__)


class PatternCategory(Enum):
    """Categories of code patterns"""
    PROTOCOL = "protocol"
    ENCRYPTION = "encryption"
    NETWORK = "network"
    GAME_LOGIC = "game_logic"
    UI_HANDLER = "ui_handler"
    DATA_STRUCTURE = "data_structure"
    OBFUSCATION = "obfuscation"
    AUTHENTICATION = "authentication"
    RESOURCE = "resource"
    COMBAT = "combat"


@dataclass
class CodePattern:
    """Defines a recognizable code pattern"""
    name: str
    category: PatternCategory
    description: str
    regex_patterns: List[str] = field(default_factory=list)
    keywords: List[str] = field(default_factory=list)
    structure_hints: List[str] = field(default_factory=list)
    confidence_threshold: float = 0.7
    severity: int = 1  # 1-5, for prioritization
    
    def __post_init__(self):
        self._compiled_patterns = [re.compile(p, re.IGNORECASE | re.MULTILINE) 
                                   for p in self.regex_patterns]


@dataclass
class PatternMatch:
    """Result of a pattern match"""
    pattern: CodePattern
    file_path: str
    line_number: int
    matched_text: str
    context: str  # Surrounding code
    confidence: float
    metadata: Dict[str, Any] = field(default_factory=dict)


class PatternEngine:
    """
    Engine for recognizing patterns in ActionScript/SWF code.
    
    Uses a combination of regex matching, keyword analysis,
    and structural pattern recognition.
    """
    
    # Built-in patterns for Evony/Flash game analysis
    BUILTIN_PATTERNS: List[CodePattern] = [
        # Protocol Patterns
        CodePattern(
            name="amf_message_handler",
            category=PatternCategory.PROTOCOL,
            description="AMF message handler for server communication",
            regex_patterns=[
                r"function\s+(\w+)\s*\([^)]*(?:command|cmd|msg|message)[^)]*\)",
                r"(?:process|handle|on)(?:Command|Message|Response)\s*\(",
                r"NetConnection\s*\.\s*call\s*\(",
            ],
            keywords=["NetConnection", "Responder", "AMF", "remoting"],
            confidence_threshold=0.75,
            severity=3,
        ),
        CodePattern(
            name="socket_communication",
            category=PatternCategory.NETWORK,
            description="Socket-based network communication",
            regex_patterns=[
                r"Socket\s*\(\s*\)",
                r"XMLSocket\s*\(",
                r"\.connect\s*\(\s*[\"'][^\"']+[\"']\s*,\s*\d+\s*\)",
                r"(?:send|write)(?:Bytes|UTF|Object)\s*\(",
            ],
            keywords=["Socket", "XMLSocket", "connect", "writeBytes"],
            confidence_threshold=0.8,
            severity=4,
        ),
        CodePattern(
            name="command_dispatcher",
            category=PatternCategory.PROTOCOL,
            description="Command ID dispatcher pattern",
            regex_patterns=[
                r"switch\s*\(\s*(?:cmd|command|cmdId|commandId)\s*\)",
                r"case\s+(\d{4,6})\s*:",
                r"\[\s*(\d{4,6})\s*\]\s*=\s*function",
            ],
            keywords=["cmdId", "commandId", "dispatcher", "handler"],
            confidence_threshold=0.85,
            severity=5,
        ),
        
        # Encryption Patterns
        CodePattern(
            name="xor_encryption",
            category=PatternCategory.ENCRYPTION,
            description="XOR-based encryption/obfuscation",
            regex_patterns=[
                r"\^\s*(?:0x[0-9a-fA-F]+|\d+)",
                r"(?:encrypt|decrypt|xor)\s*\(",
                r"for\s*\([^)]+\)\s*\{[^}]*\^[^}]*\}",
            ],
            keywords=["xor", "encrypt", "decrypt", "cipher"],
            confidence_threshold=0.7,
            severity=4,
        ),
        CodePattern(
            name="base64_encoding",
            category=PatternCategory.ENCRYPTION,
            description="Base64 encoding/decoding",
            regex_patterns=[
                r"Base64\s*\.\s*(?:encode|decode)",
                r"btoa\s*\(|atob\s*\(",
                r"[A-Za-z0-9+/]{20,}={0,2}",
            ],
            keywords=["Base64", "encode", "decode", "btoa", "atob"],
            confidence_threshold=0.75,
            severity=2,
        ),
        CodePattern(
            name="md5_hash",
            category=PatternCategory.ENCRYPTION,
            description="MD5 hashing usage",
            regex_patterns=[
                r"MD5\s*\.\s*hash",
                r"(?:md5|MD5)\s*\(",
                r"[a-f0-9]{32}",
            ],
            keywords=["MD5", "hash", "digest"],
            confidence_threshold=0.8,
            severity=3,
        ),
        
        # Game Logic Patterns
        CodePattern(
            name="combat_handler",
            category=PatternCategory.COMBAT,
            description="Combat/battle handling logic",
            regex_patterns=[
                r"(?:attack|battle|combat|fight)\s*\(",
                r"(?:damage|hp|health|armor)\s*[=\-\+]",
                r"(?:troop|army|unit)(?:s|Count|Num)",
            ],
            keywords=["attack", "defend", "battle", "troop", "army", "damage"],
            confidence_threshold=0.7,
            severity=4,
        ),
        CodePattern(
            name="resource_handler",
            category=PatternCategory.RESOURCE,
            description="Resource management logic",
            regex_patterns=[
                r"(?:gold|food|wood|stone|iron|resource)\s*[=\+\-]",
                r"(?:produce|harvest|collect|gather)\s*\(",
                r"(?:storage|capacity|limit)\s*[<>=]",
            ],
            keywords=["gold", "food", "wood", "stone", "iron", "resource", "storage"],
            confidence_threshold=0.7,
            severity=3,
        ),
        
        # Obfuscation Patterns
        CodePattern(
            name="string_obfuscation",
            category=PatternCategory.OBFUSCATION,
            description="String obfuscation techniques",
            regex_patterns=[
                r"String\.fromCharCode\s*\([^)]+\)",
                r"\[\"\\x[0-9a-fA-F]+\"\]",
                r"(?:split|reverse|join)\s*\(\s*[\"'][\"']\s*\)",
            ],
            keywords=["fromCharCode", "split", "reverse", "join"],
            confidence_threshold=0.75,
            severity=4,
        ),
        CodePattern(
            name="dynamic_code",
            category=PatternCategory.OBFUSCATION,
            description="Dynamic code execution",
            regex_patterns=[
                r"eval\s*\(",
                r"new\s+Function\s*\(",
                r"getDefinitionByName\s*\(",
            ],
            keywords=["eval", "Function", "getDefinitionByName"],
            confidence_threshold=0.9,
            severity=5,
        ),
        
        # Authentication Patterns
        CodePattern(
            name="login_handler",
            category=PatternCategory.AUTHENTICATION,
            description="Login/authentication handling",
            regex_patterns=[
                r"(?:login|authenticate|auth)\s*\(",
                r"(?:username|password|token|session)\s*[=:]",
                r"(?:hash|encrypt)\s*\(\s*password",
            ],
            keywords=["login", "password", "username", "token", "session", "auth"],
            confidence_threshold=0.8,
            severity=5,
        ),
    ]
    
    def __init__(self):
        self.patterns: List[CodePattern] = list(self.BUILTIN_PATTERNS)
        self.custom_patterns: List[CodePattern] = []
        self._pattern_cache: Dict[str, List[PatternMatch]] = {}
        
    def add_pattern(self, pattern: CodePattern) -> None:
        """Add a custom pattern to the engine"""
        self.custom_patterns.append(pattern)
        self.patterns.append(pattern)
        logger.info(f"Added custom pattern: {pattern.name}")
        
    def remove_pattern(self, name: str) -> bool:
        """Remove a pattern by name"""
        for i, p in enumerate(self.custom_patterns):
            if p.name == name:
                self.custom_patterns.pop(i)
                self.patterns = [p for p in self.patterns if p.name != name]
                return True
        return False
    
    def analyze_code(self, code: str, file_path: str = "<unknown>") -> List[PatternMatch]:
        """
        Analyze code and return all pattern matches.
        
        Args:
            code: The source code to analyze
            file_path: Path to the source file
            
        Returns:
            List of PatternMatch objects
        """
        matches: List[PatternMatch] = []
        lines = code.split('\n')
        
        for pattern in self.patterns:
            pattern_matches = self._find_pattern(pattern, code, lines, file_path)
            matches.extend(pattern_matches)
            
        # Sort by confidence (highest first) then severity
        matches.sort(key=lambda m: (-m.confidence, -m.pattern.severity))
        
        return matches
    
    def _find_pattern(self, pattern: CodePattern, code: str, 
                      lines: List[str], file_path: str) -> List[PatternMatch]:
        """Find all occurrences of a pattern in code"""
        matches: List[PatternMatch] = []
        
        # Regex-based matching
        for compiled_re in pattern._compiled_patterns:
            for match in compiled_re.finditer(code):
                line_num = code[:match.start()].count('\n') + 1
                context = self._get_context(lines, line_num - 1, window=3)
                
                confidence = self._calculate_confidence(
                    pattern, match.group(), context
                )
                
                if confidence >= pattern.confidence_threshold:
                    matches.append(PatternMatch(
                        pattern=pattern,
                        file_path=file_path,
                        line_number=line_num,
                        matched_text=match.group(),
                        context=context,
                        confidence=confidence,
                        metadata={"regex": compiled_re.pattern}
                    ))
        
        # Keyword-based boosting
        keyword_lines = self._find_keyword_lines(pattern.keywords, lines)
        for line_num in keyword_lines:
            # Check if we already have a match at this line
            existing = any(m.line_number == line_num + 1 for m in matches)
            if not existing:
                context = self._get_context(lines, line_num, window=3)
                confidence = self._calculate_keyword_confidence(
                    pattern.keywords, context
                )
                
                if confidence >= pattern.confidence_threshold:
                    matches.append(PatternMatch(
                        pattern=pattern,
                        file_path=file_path,
                        line_number=line_num + 1,
                        matched_text=lines[line_num],
                        context=context,
                        confidence=confidence,
                        metadata={"method": "keyword"}
                    ))
        
        return matches
    
    def _get_context(self, lines: List[str], line_idx: int, window: int = 3) -> str:
        """Get surrounding context lines"""
        start = max(0, line_idx - window)
        end = min(len(lines), line_idx + window + 1)
        return '\n'.join(lines[start:end])
    
    def _find_keyword_lines(self, keywords: List[str], lines: List[str]) -> List[int]:
        """Find lines containing any of the keywords"""
        result = []
        for i, line in enumerate(lines):
            line_lower = line.lower()
            if any(kw.lower() in line_lower for kw in keywords):
                result.append(i)
        return result
    
    def _calculate_confidence(self, pattern: CodePattern, 
                              matched_text: str, context: str) -> float:
        """Calculate match confidence based on multiple factors"""
        confidence = 0.6  # Base confidence for regex match
        
        # Boost for keyword presence in context
        keywords_found = sum(1 for kw in pattern.keywords 
                            if kw.lower() in context.lower())
        confidence += min(0.2, keywords_found * 0.05)
        
        # Boost for structure hints
        hints_found = sum(1 for hint in pattern.structure_hints 
                         if hint.lower() in context.lower())
        confidence += min(0.15, hints_found * 0.05)
        
        # Boost for longer matches (more specific)
        if len(matched_text) > 50:
            confidence += 0.05
            
        return min(1.0, confidence)
    
    def _calculate_keyword_confidence(self, keywords: List[str], 
                                      context: str) -> float:
        """Calculate confidence based on keyword density"""
        context_lower = context.lower()
        matches = sum(1 for kw in keywords if kw.lower() in context_lower)
        
        # Need at least 2 keywords for a confident match
        if matches < 2:
            return 0.0
            
        return min(1.0, 0.5 + (matches / len(keywords)) * 0.5)
    
    def get_patterns_by_category(self, category: PatternCategory) -> List[CodePattern]:
        """Get all patterns in a category"""
        return [p for p in self.patterns if p.category == category]
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get engine statistics"""
        return {
            "total_patterns": len(self.patterns),
            "builtin_patterns": len(self.BUILTIN_PATTERNS),
            "custom_patterns": len(self.custom_patterns),
            "categories": {cat.value: len(self.get_patterns_by_category(cat)) 
                          for cat in PatternCategory},
        }


# Singleton
_engine: Optional[PatternEngine] = None

def get_pattern_engine() -> PatternEngine:
    """Get singleton pattern engine instance"""
    global _engine
    if _engine is None:
        _engine = PatternEngine()
    return _engine
