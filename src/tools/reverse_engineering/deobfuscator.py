"""
Svony Studio - Deobfuscator
Deobfuscate ActionScript code with pattern recognition
"""
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import re
import string


@dataclass
class DeobfuscationResult:
    """Result of deobfuscation"""
    original: str
    deobfuscated: str
    renames: Dict[str, str]
    patterns_found: List[str]
    confidence: float
    
    def to_dict(self) -> Dict:
        return {
            "renames": len(self.renames),
            "patterns": self.patterns_found,
            "confidence": f"{self.confidence:.1%}",
            "size_change": len(self.deobfuscated) - len(self.original)
        }


class Deobfuscator:
    """
    Deobfuscate ActionScript code using pattern recognition.
    Identifies obfuscated names and suggests meaningful replacements.
    """
    
    # Patterns for obfuscated code
    OBFUSCATED_NAME = re.compile(r'\b([_$][a-zA-Z0-9_$]{1,3}|[a-z]{1,2}[0-9]+)\b')
    HEX_STRING = re.compile(r'\\x([0-9a-fA-F]{2})')
    UNICODE_ESCAPE = re.compile(r'\\u([0-9a-fA-F]{4})')
    EVAL_PATTERN = re.compile(r'eval\s*\([^)]+\)')
    STRING_CONCAT = re.compile(r'"[^"]{1,3}"\s*\+\s*"[^"]{1,3}"')
    
    # Known Evony patterns
    EVONY_PATTERNS = {
        r'cityId': 'cityId',
        r'playerId': 'playerId',
        r'troopId': 'troopId',
        r'heroId': 'heroId',
        r'allianceId': 'allianceId',
        r'fieldId': 'fieldId',
        r'castleId': 'castleId',
        r'msg\.send': 'sendMessage',
        r'amf\.call': 'amfCall',
        r'socket\.send': 'socketSend',
    }
    
    # Common naming patterns for replacement
    NAME_SUGGESTIONS = {
        'button': ['btn', 'button', 'click'],
        'handler': ['handler', 'callback', 'listener', 'on'],
        'data': ['data', 'info', 'result', 'response'],
        'loader': ['loader', 'load', 'fetch'],
        'manager': ['manager', 'ctrl', 'controller'],
        'view': ['view', 'panel', 'window', 'dialog'],
        'model': ['model', 'vo', 'dto'],
        'service': ['service', 'api', 'remote'],
        'util': ['util', 'helper', 'tool'],
        'config': ['config', 'settings', 'options'],
    }
    
    def __init__(self):
        self.renames: Dict[str, str] = {}
        self.counter = 0
    
    def deobfuscate(self, source: str) -> DeobfuscationResult:
        """
        Deobfuscate ActionScript source code.
        
        Args:
            source: Obfuscated source code
        
        Returns:
            DeobfuscationResult with cleaned code
        """
        patterns_found = []
        self.renames.clear()
        self.counter = 0
        
        result = source
        
        # Decode hex strings
        hex_count = len(self.HEX_STRING.findall(result))
        if hex_count > 0:
            result = self._decode_hex_strings(result)
            patterns_found.append(f"hex_strings:{hex_count}")
        
        # Decode unicode escapes
        unicode_count = len(self.UNICODE_ESCAPE.findall(result))
        if unicode_count > 0:
            result = self._decode_unicode(result)
            patterns_found.append(f"unicode_escapes:{unicode_count}")
        
        # Simplify string concatenation
        concat_count = len(self.STRING_CONCAT.findall(result))
        if concat_count > 0:
            result = self._simplify_concat(result)
            patterns_found.append(f"string_concat:{concat_count}")
        
        # Apply known patterns
        for pattern, replacement in self.EVONY_PATTERNS.items():
            if re.search(pattern, result, re.IGNORECASE):
                patterns_found.append(f"evony:{pattern}")
        
        # Rename obfuscated identifiers
        obfuscated = self._find_obfuscated_names(result)
        if obfuscated:
            result = self._rename_identifiers(result, obfuscated)
            patterns_found.append(f"renamed:{len(obfuscated)}")
        
        # Calculate confidence
        confidence = self._calculate_confidence(source, result)
        
        return DeobfuscationResult(
            original=source,
            deobfuscated=result,
            renames=self.renames.copy(),
            patterns_found=patterns_found,
            confidence=confidence
        )
    
    def _decode_hex_strings(self, source: str) -> str:
        """Decode hex escape sequences"""
        def replace_hex(match):
            return chr(int(match.group(1), 16))
        return self.HEX_STRING.sub(replace_hex, source)
    
    def _decode_unicode(self, source: str) -> str:
        """Decode unicode escape sequences"""
        def replace_unicode(match):
            return chr(int(match.group(1), 16))
        return self.UNICODE_ESCAPE.sub(replace_unicode, source)
    
    def _simplify_concat(self, source: str) -> str:
        """Simplify string concatenation"""
        def simplify(match):
            # Join the string parts
            parts = re.findall(r'"([^"]*)"', match.group(0))
            return '"' + ''.join(parts) + '"'
        
        result = source
        # Iterate until no more simplifications
        for _ in range(10):
            new_result = self.STRING_CONCAT.sub(simplify, result)
            if new_result == result:
                break
            result = new_result
        
        return result
    
    def _find_obfuscated_names(self, source: str) -> List[str]:
        """Find likely obfuscated identifier names"""
        matches = self.OBFUSCATED_NAME.findall(source)
        
        # Filter to unique names that appear multiple times
        counts = {}
        for name in matches:
            counts[name] = counts.get(name, 0) + 1
        
        # Only consider names used more than once
        obfuscated = [
            name for name, count in counts.items()
            if count > 1 and self._is_obfuscated(name)
        ]
        
        return sorted(set(obfuscated))
    
    def _is_obfuscated(self, name: str) -> bool:
        """Check if a name looks obfuscated"""
        # Skip known keywords and common names
        keywords = {'if', 'in', 'is', 'as', 'do', 'on', 'to', 'no', 'ok'}
        if name.lower() in keywords:
            return False
        
        # Names like _a, $b, a1, b2 are likely obfuscated
        if len(name) <= 2:
            return True
        
        # Names with mostly numbers
        digits = sum(1 for c in name if c.isdigit())
        if digits > len(name) // 2:
            return True
        
        # Names starting with _ or $ followed by short chars
        if name[0] in '_$' and len(name) <= 4:
            return True
        
        return False
    
    def _rename_identifiers(self, source: str, obfuscated: List[str]) -> str:
        """Rename obfuscated identifiers to meaningful names"""
        result = source
        
        for name in obfuscated:
            new_name = self._suggest_name(name, source)
            self.renames[name] = new_name
            
            # Replace whole word only
            pattern = r'\b' + re.escape(name) + r'\b'
            result = re.sub(pattern, new_name, result)
        
        return result
    
    def _suggest_name(self, obfuscated: str, context: str) -> str:
        """Suggest a meaningful name based on context"""
        self.counter += 1
        
        # Try to infer from context
        context_lower = context.lower()
        
        # Check for patterns
        for category, keywords in self.NAME_SUGGESTIONS.items():
            for keyword in keywords:
                # Look for the obfuscated name near relevant keywords
                pattern = rf'{re.escape(obfuscated)}\s*[=:]\s*.*{keyword}'
                if re.search(pattern, context_lower):
                    return f"{category}_{self.counter}"
        
        # Check for function vs variable
        if re.search(rf'function\s+{re.escape(obfuscated)}', context):
            return f"func_{self.counter}"
        elif re.search(rf'var\s+{re.escape(obfuscated)}', context):
            return f"var_{self.counter}"
        elif re.search(rf'class\s+{re.escape(obfuscated)}', context):
            return f"Class_{self.counter}"
        
        # Default naming
        return f"renamed_{self.counter}"
    
    def _calculate_confidence(self, original: str, result: str) -> float:
        """Calculate confidence in deobfuscation"""
        if original == result:
            return 0.0
        
        # Count improvements
        improvements = 0
        
        # Readable names increased
        readable_orig = sum(1 for c in original if c in string.ascii_letters)
        readable_new = sum(1 for c in result if c in string.ascii_letters)
        if readable_new > readable_orig:
            improvements += 0.2
        
        # Hex/unicode decoded
        if len(self.HEX_STRING.findall(result)) < len(self.HEX_STRING.findall(original)):
            improvements += 0.2
        
        # Names renamed
        if self.renames:
            improvements += min(0.4, len(self.renames) * 0.05)
        
        # String concat simplified
        if len(self.STRING_CONCAT.findall(result)) < len(self.STRING_CONCAT.findall(original)):
            improvements += 0.2
        
        return min(1.0, improvements)
    
    def add_rename(self, old_name: str, new_name: str):
        """Manually add a rename rule"""
        self.renames[old_name] = new_name
    
    def apply_renames(self, source: str) -> str:
        """Apply stored renames to source"""
        result = source
        for old, new in self.renames.items():
            pattern = r'\b' + re.escape(old) + r'\b'
            result = re.sub(pattern, new, result)
        return result
    
    def get_statistics(self) -> Dict:
        """Get deobfuscation statistics"""
        return {
            "total_renames": len(self.renames),
            "counter": self.counter
        }
