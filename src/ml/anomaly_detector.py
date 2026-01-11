"""
Anomaly Detection for SWF/AS3 Code

Identifies suspicious patterns that may indicate:
- Malicious code injection
- Obfuscated payloads
- Unauthorized modifications
- Bot detection mechanisms
- Anti-debugging code
"""

import re
import math
import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Optional, Set, Tuple, Any
from collections import Counter

logger = logging.getLogger(__name__)


class AnomalyLevel(Enum):
    """Severity levels for anomalies"""
    INFO = "info"
    WARNING = "warning"
    SUSPICIOUS = "suspicious"
    CRITICAL = "critical"


class AnomalyType(Enum):
    """Types of code anomalies"""
    OBFUSCATION = "obfuscation"
    INJECTION = "injection"
    ANTI_DEBUG = "anti_debug"
    BOT_DETECTION = "bot_detection"
    HIDDEN_CODE = "hidden_code"
    UNUSUAL_PATTERN = "unusual_pattern"
    ENTROPY_SPIKE = "entropy_spike"
    TIMING_ATTACK = "timing_attack"
    FINGERPRINTING = "fingerprinting"


@dataclass
class Anomaly:
    """Represents a detected anomaly"""
    type: AnomalyType
    level: AnomalyLevel
    title: str
    description: str
    line_number: int
    code_snippet: str
    confidence: float
    indicators: List[str] = field(default_factory=list)
    recommendation: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AnomalyReport:
    """Complete anomaly detection report"""
    file_path: str
    total_anomalies: int
    anomalies: List[Anomaly]
    risk_score: float  # 0-100
    entropy_analysis: Dict[str, float]
    summary: str
    
    @property
    def has_critical(self) -> bool:
        return any(a.level == AnomalyLevel.CRITICAL for a in self.anomalies)
    
    @property
    def by_type(self) -> Dict[AnomalyType, List[Anomaly]]:
        result = {}
        for a in self.anomalies:
            if a.type not in result:
                result[a.type] = []
            result[a.type].append(a)
        return result


class AnomalyDetector:
    """
    Detects anomalous patterns in ActionScript code that may indicate
    malicious intent, obfuscation, or anti-analysis techniques.
    """
    
    # Obfuscation detection patterns
    OBFUSCATION_PATTERNS = [
        {
            "pattern": re.compile(r'String\.fromCharCode\s*\(\s*(?:\d+\s*,\s*){5,}'),
            "name": "fromCharCode_chain",
            "level": AnomalyLevel.SUSPICIOUS,
            "description": "Long fromCharCode chain - possible string obfuscation",
        },
        {
            "pattern": re.compile(r'\\x[0-9a-fA-F]{2}(?:\\x[0-9a-fA-F]{2}){10,}'),
            "name": "hex_escape_chain",
            "level": AnomalyLevel.SUSPICIOUS,
            "description": "Long hex escape sequence - possible hidden payload",
        },
        {
            "pattern": re.compile(r'\\u[0-9a-fA-F]{4}(?:\\u[0-9a-fA-F]{4}){10,}'),
            "name": "unicode_escape_chain",
            "level": AnomalyLevel.SUSPICIOUS,
            "description": "Long unicode escape sequence - possible obfuscation",
        },
        {
            "pattern": re.compile(r'[a-zA-Z_]\w{30,}'),
            "name": "very_long_identifier",
            "level": AnomalyLevel.WARNING,
            "description": "Unusually long identifier - possible obfuscation",
        },
        {
            "pattern": re.compile(r'(?:_+[0-9]+_+|\$+[0-9]+\$+){3,}'),
            "name": "obfuscated_naming",
            "level": AnomalyLevel.SUSPICIOUS,
            "description": "Obfuscator-style variable naming pattern",
        },
    ]
    
    # Anti-debugging patterns
    ANTI_DEBUG_PATTERNS = [
        {
            "pattern": re.compile(r'fscommand\s*\(\s*["\']trapallkeys["\']'),
            "name": "trap_keys",
            "level": AnomalyLevel.WARNING,
            "description": "Key trapping - may prevent debugging",
        },
        {
            "pattern": re.compile(r'(?:getTimer|Date\.now)\s*\(\s*\).*(?:getTimer|Date\.now)\s*\(\s*\)', re.DOTALL),
            "name": "timing_check",
            "level": AnomalyLevel.WARNING,
            "description": "Timing checks - possible debug detection",
        },
        {
            "pattern": re.compile(r'Capabilities\.isDebugger'),
            "name": "debugger_check",
            "level": AnomalyLevel.SUSPICIOUS,
            "description": "Explicit debugger detection",
        },
        {
            "pattern": re.compile(r'Error\s*\(\s*\)\.getStackTrace'),
            "name": "stack_inspection",
            "level": AnomalyLevel.WARNING,
            "description": "Stack trace inspection - may be anti-analysis",
        },
    ]
    
    # Bot detection patterns
    BOT_DETECTION_PATTERNS = [
        {
            "pattern": re.compile(r'(?:Mouse(?:Event)?|stage)\.(?:mouseX|mouseY)'),
            "name": "mouse_tracking",
            "level": AnomalyLevel.INFO,
            "description": "Mouse position tracking",
        },
        {
            "pattern": re.compile(r'KeyboardEvent.*keyCode.*(?:interval|timer|delay)', re.DOTALL | re.IGNORECASE),
            "name": "keystroke_timing",
            "level": AnomalyLevel.WARNING,
            "description": "Keystroke timing analysis - possible bot detection",
        },
        {
            "pattern": re.compile(r'Capabilities\.(?:screenResolutionX|screenDPI|playerType)'),
            "name": "environment_fingerprint",
            "level": AnomalyLevel.INFO,
            "description": "Environment fingerprinting",
        },
        {
            "pattern": re.compile(r'ExternalInterface\.call\s*\(\s*["\'](?:navigator|screen|window)\.["\']'),
            "name": "browser_fingerprint",
            "level": AnomalyLevel.WARNING,
            "description": "Browser fingerprinting via JavaScript",
        },
    ]
    
    # Injection patterns
    INJECTION_PATTERNS = [
        {
            "pattern": re.compile(r'eval\s*\(\s*(?:unescape|decodeURI|atob)\s*\('),
            "name": "eval_decode",
            "level": AnomalyLevel.CRITICAL,
            "description": "Eval with decoding - high risk of code injection",
        },
        {
            "pattern": re.compile(r'new\s+Function\s*\(\s*["\'][^"\']{50,}["\']'),
            "name": "dynamic_function",
            "level": AnomalyLevel.CRITICAL,
            "description": "Dynamic function creation with long string",
        },
        {
            "pattern": re.compile(r'Loader\s*\(\s*\)\.loadBytes\s*\('),
            "name": "load_bytes",
            "level": AnomalyLevel.SUSPICIOUS,
            "description": "Dynamic SWF loading from bytes - potential payload",
        },
        {
            "pattern": re.compile(r'(?:URLRequest|URLLoader).*(?:user|admin|password|token)', re.DOTALL | re.IGNORECASE),
            "name": "credential_exfil",
            "level": AnomalyLevel.CRITICAL,
            "description": "Possible credential exfiltration",
        },
    ]
    
    def __init__(self, sensitivity: float = 0.7):
        """
        Initialize detector.
        
        Args:
            sensitivity: Detection sensitivity (0.0-1.0), higher = more alerts
        """
        self.sensitivity = max(0.0, min(1.0, sensitivity))
        self._cache: Dict[str, AnomalyReport] = {}
        
    def detect(self, code: str, file_path: str = "<unknown>") -> AnomalyReport:
        """
        Analyze code for anomalies.
        
        Args:
            code: Source code to analyze
            file_path: Path to source file
            
        Returns:
            AnomalyReport with all findings
        """
        cache_key = f"{file_path}:{hash(code)}"
        if cache_key in self._cache:
            return self._cache[cache_key]
        
        anomalies: List[Anomaly] = []
        lines = code.split('\n')
        
        # Run pattern-based detection
        anomalies.extend(self._detect_patterns(
            code, lines, self.OBFUSCATION_PATTERNS, AnomalyType.OBFUSCATION
        ))
        anomalies.extend(self._detect_patterns(
            code, lines, self.ANTI_DEBUG_PATTERNS, AnomalyType.ANTI_DEBUG
        ))
        anomalies.extend(self._detect_patterns(
            code, lines, self.BOT_DETECTION_PATTERNS, AnomalyType.BOT_DETECTION
        ))
        anomalies.extend(self._detect_patterns(
            code, lines, self.INJECTION_PATTERNS, AnomalyType.INJECTION
        ))
        
        # Entropy analysis
        entropy_analysis = self._analyze_entropy(code, lines)
        anomalies.extend(self._detect_entropy_anomalies(entropy_analysis, lines))
        
        # Statistical anomalies
        anomalies.extend(self._detect_statistical_anomalies(code, lines))
        
        # Filter by sensitivity
        threshold = 1.0 - self.sensitivity
        anomalies = [a for a in anomalies if a.confidence >= threshold]
        
        # Calculate risk score
        risk_score = self._calculate_risk_score(anomalies)
        
        # Generate summary
        summary = self._generate_summary(anomalies, risk_score)
        
        report = AnomalyReport(
            file_path=file_path,
            total_anomalies=len(anomalies),
            anomalies=anomalies,
            risk_score=risk_score,
            entropy_analysis=entropy_analysis,
            summary=summary,
        )
        
        self._cache[cache_key] = report
        return report
    
    def _detect_patterns(self, code: str, lines: List[str],
                         patterns: List[Dict], anomaly_type: AnomalyType) -> List[Anomaly]:
        """Detect patterns of a specific type"""
        anomalies = []
        
        for pat_def in patterns:
            pattern = pat_def["pattern"]
            for match in pattern.finditer(code):
                line_num = code[:match.start()].count('\n') + 1
                snippet = lines[line_num - 1].strip() if line_num <= len(lines) else ""
                
                anomalies.append(Anomaly(
                    type=anomaly_type,
                    level=pat_def["level"],
                    title=pat_def["name"].replace("_", " ").title(),
                    description=pat_def["description"],
                    line_number=line_num,
                    code_snippet=snippet[:200],
                    confidence=0.85,
                    indicators=[pat_def["name"]],
                ))
        
        return anomalies
    
    def _analyze_entropy(self, code: str, lines: List[str]) -> Dict[str, float]:
        """Analyze entropy of code sections"""
        def calc_entropy(text: str) -> float:
            if not text:
                return 0.0
            freq = Counter(text)
            length = len(text)
            return -sum((count/length) * math.log2(count/length) 
                       for count in freq.values())
        
        # Overall entropy
        overall = calc_entropy(code)
        
        # String literal entropy
        strings = re.findall(r'"([^"]{10,})"', code)
        string_entropy = sum(calc_entropy(s) for s in strings) / max(1, len(strings))
        
        # Function body entropy (approximate)
        func_bodies = re.findall(r'function[^{]*\{([^}]{50,})\}', code, re.DOTALL)
        func_entropy = sum(calc_entropy(f) for f in func_bodies) / max(1, len(func_bodies))
        
        # Line-by-line entropy for detecting high-entropy regions
        line_entropies = [calc_entropy(line) for line in lines if len(line) > 20]
        max_line_entropy = max(line_entropies) if line_entropies else 0.0
        avg_line_entropy = sum(line_entropies) / max(1, len(line_entropies))
        
        return {
            "overall": overall,
            "string_literals": string_entropy,
            "function_bodies": func_entropy,
            "max_line": max_line_entropy,
            "avg_line": avg_line_entropy,
        }
    
    def _detect_entropy_anomalies(self, entropy: Dict[str, float], 
                                   lines: List[str]) -> List[Anomaly]:
        """Detect anomalies based on entropy analysis"""
        anomalies = []
        
        # High overall entropy suggests obfuscation
        if entropy["overall"] > 5.5:
            anomalies.append(Anomaly(
                type=AnomalyType.ENTROPY_SPIKE,
                level=AnomalyLevel.WARNING,
                title="High Overall Entropy",
                description=f"Code entropy ({entropy['overall']:.2f}) is unusually high, suggesting possible obfuscation",
                line_number=0,
                code_snippet="",
                confidence=min(1.0, (entropy["overall"] - 5.0) / 2.0),
                metadata={"entropy": entropy["overall"]},
            ))
        
        # High string entropy suggests encoded payloads
        if entropy["string_literals"] > 4.5:
            anomalies.append(Anomaly(
                type=AnomalyType.HIDDEN_CODE,
                level=AnomalyLevel.SUSPICIOUS,
                title="High String Literal Entropy",
                description=f"String literals have high entropy ({entropy['string_literals']:.2f}), possible encoded data",
                line_number=0,
                code_snippet="",
                confidence=min(1.0, (entropy["string_literals"] - 4.0) / 2.0),
                metadata={"entropy": entropy["string_literals"]},
            ))
        
        return anomalies
    
    def _detect_statistical_anomalies(self, code: str, 
                                       lines: List[str]) -> List[Anomaly]:
        """Detect statistical anomalies in code structure"""
        anomalies = []
        
        # Detect very long lines (possible packed code)
        for i, line in enumerate(lines):
            if len(line) > 500:
                anomalies.append(Anomaly(
                    type=AnomalyType.OBFUSCATION,
                    level=AnomalyLevel.WARNING,
                    title="Extremely Long Line",
                    description=f"Line {i+1} has {len(line)} characters - possible minified/packed code",
                    line_number=i + 1,
                    code_snippet=line[:100] + "...",
                    confidence=min(1.0, len(line) / 1000),
                ))
        
        # Detect unusual character distributions
        alpha = sum(c.isalpha() for c in code)
        numeric = sum(c.isdigit() for c in code)
        special = sum(not c.isalnum() and not c.isspace() for c in code)
        total = max(1, alpha + numeric + special)
        
        special_ratio = special / total
        if special_ratio > 0.3:
            anomalies.append(Anomaly(
                type=AnomalyType.UNUSUAL_PATTERN,
                level=AnomalyLevel.WARNING,
                title="High Special Character Ratio",
                description=f"Code has {special_ratio:.1%} special characters - unusual pattern",
                line_number=0,
                code_snippet="",
                confidence=min(1.0, (special_ratio - 0.2) * 5),
                metadata={"special_ratio": special_ratio},
            ))
        
        # Detect repeated patterns (possible generated code)
        for length in [20, 50, 100]:
            pattern_count = Counter()
            for i in range(0, len(code) - length, length // 2):
                chunk = code[i:i+length]
                if not chunk.isspace():
                    pattern_count[chunk] += 1
            
            repeated = [(p, c) for p, c in pattern_count.items() if c > 3]
            if repeated:
                most_common = max(repeated, key=lambda x: x[1])
                anomalies.append(Anomaly(
                    type=AnomalyType.UNUSUAL_PATTERN,
                    level=AnomalyLevel.INFO,
                    title="Repeated Code Pattern",
                    description=f"Pattern of {length} chars repeated {most_common[1]} times",
                    line_number=0,
                    code_snippet=most_common[0][:50],
                    confidence=min(1.0, most_common[1] / 10),
                ))
                break
        
        return anomalies
    
    def _calculate_risk_score(self, anomalies: List[Anomaly]) -> float:
        """Calculate overall risk score"""
        if not anomalies:
            return 0.0
        
        level_weights = {
            AnomalyLevel.INFO: 5,
            AnomalyLevel.WARNING: 15,
            AnomalyLevel.SUSPICIOUS: 30,
            AnomalyLevel.CRITICAL: 50,
        }
        
        score = sum(level_weights[a.level] * a.confidence for a in anomalies)
        return min(100.0, score)
    
    def _generate_summary(self, anomalies: List[Anomaly], risk_score: float) -> str:
        """Generate human-readable summary"""
        if not anomalies:
            return "No anomalies detected. Code appears clean."
        
        by_level = Counter(a.level for a in anomalies)
        
        summary_parts = [f"Risk Score: {risk_score:.0f}/100"]
        
        if by_level[AnomalyLevel.CRITICAL]:
            summary_parts.append(f"⚠️ {by_level[AnomalyLevel.CRITICAL]} CRITICAL issues")
        if by_level[AnomalyLevel.SUSPICIOUS]:
            summary_parts.append(f"🔍 {by_level[AnomalyLevel.SUSPICIOUS]} suspicious patterns")
        if by_level[AnomalyLevel.WARNING]:
            summary_parts.append(f"⚡ {by_level[AnomalyLevel.WARNING]} warnings")
        if by_level[AnomalyLevel.INFO]:
            summary_parts.append(f"ℹ️ {by_level[AnomalyLevel.INFO]} informational")
        
        return " | ".join(summary_parts)
    
    def set_sensitivity(self, sensitivity: float) -> None:
        """Adjust detection sensitivity"""
        self.sensitivity = max(0.0, min(1.0, sensitivity))
        
    def clear_cache(self) -> None:
        """Clear detection cache"""
        self._cache.clear()
        
    def get_statistics(self) -> Dict[str, Any]:
        """Get detector statistics"""
        return {
            "sensitivity": self.sensitivity,
            "cached_reports": len(self._cache),
            "pattern_categories": {
                "obfuscation": len(self.OBFUSCATION_PATTERNS),
                "anti_debug": len(self.ANTI_DEBUG_PATTERNS),
                "bot_detection": len(self.BOT_DETECTION_PATTERNS),
                "injection": len(self.INJECTION_PATTERNS),
            },
        }


# Singleton
_detector: Optional[AnomalyDetector] = None

def get_anomaly_detector() -> AnomalyDetector:
    """Get singleton anomaly detector instance"""
    global _detector
    if _detector is None:
        _detector = AnomalyDetector()
    return _detector
