"""
Code Analyzer for ActionScript/SWF Analysis

Provides deep analysis of ActionScript code including:
- Complexity metrics
- Dependency graphs
- Code quality scoring
- Security vulnerability detection
"""

import re
import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Optional, Set, Tuple, Any
from pathlib import Path
from collections import defaultdict

logger = logging.getLogger(__name__)


class ComplexityLevel(Enum):
    """Code complexity levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    VERY_HIGH = "very_high"


class SecurityRisk(Enum):
    """Security risk levels"""
    NONE = "none"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class CodeMetrics:
    """Metrics for a code unit"""
    lines_of_code: int = 0
    lines_of_comments: int = 0
    blank_lines: int = 0
    cyclomatic_complexity: int = 1
    cognitive_complexity: int = 0
    max_nesting_depth: int = 0
    num_functions: int = 0
    num_classes: int = 0
    num_imports: int = 0
    num_variables: int = 0
    avg_function_length: float = 0.0
    
    @property
    def complexity_level(self) -> ComplexityLevel:
        """Determine overall complexity level"""
        if self.cyclomatic_complexity <= 5:
            return ComplexityLevel.LOW
        elif self.cyclomatic_complexity <= 10:
            return ComplexityLevel.MEDIUM
        elif self.cyclomatic_complexity <= 20:
            return ComplexityLevel.HIGH
        return ComplexityLevel.VERY_HIGH
    
    @property
    def code_to_comment_ratio(self) -> float:
        """Calculate code to comment ratio"""
        if self.lines_of_comments == 0:
            return float('inf')
        return self.lines_of_code / self.lines_of_comments


@dataclass
class SecurityIssue:
    """Represents a potential security issue"""
    name: str
    description: str
    risk_level: SecurityRisk
    line_number: int
    code_snippet: str
    recommendation: str


@dataclass
class Dependency:
    """Represents a code dependency"""
    name: str
    dep_type: str  # "import", "extends", "implements", "uses"
    source_file: str
    target: str
    line_number: int


@dataclass
class AnalysisResult:
    """Complete analysis result for a code file"""
    file_path: str
    metrics: CodeMetrics
    dependencies: List[Dependency] = field(default_factory=list)
    security_issues: List[SecurityIssue] = field(default_factory=list)
    classes: List[Dict[str, Any]] = field(default_factory=list)
    functions: List[Dict[str, Any]] = field(default_factory=list)
    strings: List[str] = field(default_factory=list)
    urls: List[str] = field(default_factory=list)
    
    @property
    def overall_risk(self) -> SecurityRisk:
        """Get the highest security risk level"""
        if not self.security_issues:
            return SecurityRisk.NONE
        return max(issue.risk_level for issue in self.security_issues)
    
    @property
    def quality_score(self) -> float:
        """Calculate overall code quality score (0-100)"""
        score = 100.0
        
        # Penalize high complexity
        if self.metrics.cyclomatic_complexity > 10:
            score -= min(30, (self.metrics.cyclomatic_complexity - 10) * 2)
        
        # Penalize deep nesting
        if self.metrics.max_nesting_depth > 4:
            score -= min(20, (self.metrics.max_nesting_depth - 4) * 5)
        
        # Penalize security issues
        risk_penalties = {
            SecurityRisk.LOW: 5,
            SecurityRisk.MEDIUM: 10,
            SecurityRisk.HIGH: 20,
            SecurityRisk.CRITICAL: 40,
        }
        for issue in self.security_issues:
            score -= risk_penalties.get(issue.risk_level, 0)
        
        # Bonus for good comment ratio
        if 3 <= self.metrics.code_to_comment_ratio <= 10:
            score += 5
        
        return max(0.0, min(100.0, score))


class CodeAnalyzer:
    """
    Analyzes ActionScript code for metrics, dependencies, and security issues.
    """
    
    # Patterns for AS3 analysis
    CLASS_PATTERN = re.compile(
        r'(?:public|internal|final)?\s*class\s+(\w+)(?:\s+extends\s+(\w+))?(?:\s+implements\s+([\w,\s]+))?',
        re.MULTILINE
    )
    FUNCTION_PATTERN = re.compile(
        r'(?:public|private|protected|internal|static|override)?\s*function\s+(\w+)\s*\(([^)]*)\)\s*(?::\s*(\w+))?',
        re.MULTILINE
    )
    IMPORT_PATTERN = re.compile(r'import\s+([\w.]+);', re.MULTILINE)
    VARIABLE_PATTERN = re.compile(
        r'(?:var|const)\s+(\w+)\s*:\s*(\w+)',
        re.MULTILINE
    )
    
    # Security-sensitive patterns
    SECURITY_PATTERNS = [
        (re.compile(r'eval\s*\(', re.IGNORECASE), 
         "eval_usage", "Dynamic code execution via eval()", SecurityRisk.CRITICAL,
         "Avoid eval() - use explicit function calls instead"),
        (re.compile(r'navigateToURL\s*\([^)]*\)', re.IGNORECASE),
         "navigate_url", "URL navigation - potential redirect vulnerability", SecurityRisk.MEDIUM,
         "Validate URLs before navigation"),
        (re.compile(r'ExternalInterface\.call\s*\(', re.IGNORECASE),
         "external_interface", "JavaScript interop - XSS risk", SecurityRisk.HIGH,
         "Sanitize data passed to ExternalInterface"),
        (re.compile(r'Security\.allowDomain\s*\(', re.IGNORECASE),
         "allow_domain", "Cross-domain policy modification", SecurityRisk.HIGH,
         "Restrict allowDomain to specific trusted domains"),
        (re.compile(r'\.load(?:Bytes|Variables)?\s*\(', re.IGNORECASE),
         "remote_load", "Remote content loading", SecurityRisk.MEDIUM,
         "Validate and sanitize loaded content"),
        (re.compile(r'SharedObject\.getLocal\s*\(', re.IGNORECASE),
         "shared_object", "Local storage access", SecurityRisk.LOW,
         "Be cautious with sensitive data in SharedObjects"),
        (re.compile(r'(?:password|passwd|pwd|secret|token|key)\s*[=:]', re.IGNORECASE),
         "hardcoded_secret", "Potential hardcoded credential", SecurityRisk.CRITICAL,
         "Never hardcode credentials - use secure configuration"),
        (re.compile(r'MD5|SHA1(?![\d])', re.IGNORECASE),
         "weak_hash", "Weak cryptographic hash function", SecurityRisk.MEDIUM,
         "Use SHA-256 or stronger hash functions"),
    ]
    
    # URL extraction pattern
    URL_PATTERN = re.compile(
        r'(?:https?|ftp|amf)://[^\s"\'\)>]+',
        re.IGNORECASE
    )
    
    # String extraction pattern  
    STRING_PATTERN = re.compile(r'"([^"\\]*(?:\\.[^"\\]*)*)"|\'([^\'\\]*(?:\\.[^\'\\]*)*)\'')
    
    def __init__(self):
        self._cache: Dict[str, AnalysisResult] = {}
        
    def analyze(self, code: str, file_path: str = "<unknown>") -> AnalysisResult:
        """
        Perform comprehensive analysis of ActionScript code.
        
        Args:
            code: Source code to analyze
            file_path: Path to source file
            
        Returns:
            AnalysisResult with all metrics and findings
        """
        # Check cache
        cache_key = f"{file_path}:{hash(code)}"
        if cache_key in self._cache:
            return self._cache[cache_key]
        
        metrics = self._calculate_metrics(code)
        dependencies = self._extract_dependencies(code, file_path)
        security_issues = self._find_security_issues(code)
        classes = self._extract_classes(code)
        functions = self._extract_functions(code)
        strings = self._extract_strings(code)
        urls = self._extract_urls(code)
        
        result = AnalysisResult(
            file_path=file_path,
            metrics=metrics,
            dependencies=dependencies,
            security_issues=security_issues,
            classes=classes,
            functions=functions,
            strings=strings,
            urls=urls,
        )
        
        self._cache[cache_key] = result
        return result
    
    def _calculate_metrics(self, code: str) -> CodeMetrics:
        """Calculate code metrics"""
        lines = code.split('\n')
        
        loc = 0
        comments = 0
        blanks = 0
        in_block_comment = False
        
        for line in lines:
            stripped = line.strip()
            
            if not stripped:
                blanks += 1
                continue
                
            # Handle block comments
            if '/*' in stripped:
                in_block_comment = True
            if in_block_comment:
                comments += 1
                if '*/' in stripped:
                    in_block_comment = False
                continue
                
            # Line comments
            if stripped.startswith('//'):
                comments += 1
                continue
                
            loc += 1
        
        # Calculate cyclomatic complexity (simplified)
        complexity = 1
        complexity += len(re.findall(r'\bif\b', code))
        complexity += len(re.findall(r'\belse\s+if\b', code))
        complexity += len(re.findall(r'\bwhile\b', code))
        complexity += len(re.findall(r'\bfor\b', code))
        complexity += len(re.findall(r'\bcase\b', code))
        complexity += len(re.findall(r'\bcatch\b', code))
        complexity += len(re.findall(r'\b\?\s*:', code))  # Ternary
        complexity += len(re.findall(r'\b(?:&&|\|\|)\b', code))
        
        # Calculate max nesting depth
        max_depth = self._calculate_nesting_depth(code)
        
        # Count elements
        num_functions = len(self.FUNCTION_PATTERN.findall(code))
        num_classes = len(self.CLASS_PATTERN.findall(code))
        num_imports = len(self.IMPORT_PATTERN.findall(code))
        num_variables = len(self.VARIABLE_PATTERN.findall(code))
        
        # Average function length
        avg_func_len = loc / max(1, num_functions)
        
        return CodeMetrics(
            lines_of_code=loc,
            lines_of_comments=comments,
            blank_lines=blanks,
            cyclomatic_complexity=complexity,
            max_nesting_depth=max_depth,
            num_functions=num_functions,
            num_classes=num_classes,
            num_imports=num_imports,
            num_variables=num_variables,
            avg_function_length=avg_func_len,
        )
    
    def _calculate_nesting_depth(self, code: str) -> int:
        """Calculate maximum nesting depth"""
        max_depth = 0
        current_depth = 0
        
        for char in code:
            if char == '{':
                current_depth += 1
                max_depth = max(max_depth, current_depth)
            elif char == '}':
                current_depth = max(0, current_depth - 1)
                
        return max_depth
    
    def _extract_dependencies(self, code: str, file_path: str) -> List[Dependency]:
        """Extract code dependencies"""
        deps = []
        lines = code.split('\n')
        
        for i, line in enumerate(lines):
            # Import statements
            for match in self.IMPORT_PATTERN.finditer(line):
                deps.append(Dependency(
                    name=match.group(1).split('.')[-1],
                    dep_type="import",
                    source_file=file_path,
                    target=match.group(1),
                    line_number=i + 1,
                ))
            
            # Class inheritance
            for match in self.CLASS_PATTERN.finditer(line):
                if match.group(2):  # extends
                    deps.append(Dependency(
                        name=match.group(1),
                        dep_type="extends",
                        source_file=file_path,
                        target=match.group(2),
                        line_number=i + 1,
                    ))
                if match.group(3):  # implements
                    for iface in match.group(3).split(','):
                        deps.append(Dependency(
                            name=match.group(1),
                            dep_type="implements",
                            source_file=file_path,
                            target=iface.strip(),
                            line_number=i + 1,
                        ))
        
        return deps
    
    def _find_security_issues(self, code: str) -> List[SecurityIssue]:
        """Find potential security issues"""
        issues = []
        lines = code.split('\n')
        
        for pattern, name, desc, risk, rec in self.SECURITY_PATTERNS:
            for match in pattern.finditer(code):
                line_num = code[:match.start()].count('\n') + 1
                snippet = lines[line_num - 1].strip() if line_num <= len(lines) else ""
                
                issues.append(SecurityIssue(
                    name=name,
                    description=desc,
                    risk_level=risk,
                    line_number=line_num,
                    code_snippet=snippet,
                    recommendation=rec,
                ))
        
        return issues
    
    def _extract_classes(self, code: str) -> List[Dict[str, Any]]:
        """Extract class definitions"""
        classes = []
        lines = code.split('\n')
        
        for match in self.CLASS_PATTERN.finditer(code):
            line_num = code[:match.start()].count('\n') + 1
            classes.append({
                "name": match.group(1),
                "extends": match.group(2),
                "implements": [i.strip() for i in match.group(3).split(',')] if match.group(3) else [],
                "line_number": line_num,
            })
        
        return classes
    
    def _extract_functions(self, code: str) -> List[Dict[str, Any]]:
        """Extract function definitions"""
        functions = []
        
        for match in self.FUNCTION_PATTERN.finditer(code):
            line_num = code[:match.start()].count('\n') + 1
            params = [p.strip() for p in match.group(2).split(',') if p.strip()]
            
            functions.append({
                "name": match.group(1),
                "parameters": params,
                "return_type": match.group(3) or "void",
                "line_number": line_num,
            })
        
        return functions
    
    def _extract_strings(self, code: str) -> List[str]:
        """Extract string literals"""
        strings = set()
        
        for match in self.STRING_PATTERN.finditer(code):
            s = match.group(1) or match.group(2)
            if s and len(s) > 3:  # Filter short strings
                strings.add(s)
        
        return list(strings)
    
    def _extract_urls(self, code: str) -> List[str]:
        """Extract URLs from code"""
        urls = set()
        
        for match in self.URL_PATTERN.finditer(code):
            urls.add(match.group(0))
        
        return list(urls)
    
    def clear_cache(self) -> None:
        """Clear analysis cache"""
        self._cache.clear()
        
    def get_statistics(self) -> Dict[str, Any]:
        """Get analyzer statistics"""
        return {
            "cached_analyses": len(self._cache),
            "security_patterns": len(self.SECURITY_PATTERNS),
        }


# Singleton
_analyzer: Optional[CodeAnalyzer] = None

def get_code_analyzer() -> CodeAnalyzer:
    """Get singleton code analyzer instance"""
    global _analyzer
    if _analyzer is None:
        _analyzer = CodeAnalyzer()
    return _analyzer
