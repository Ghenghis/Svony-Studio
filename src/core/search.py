"""
Svony Studio - Code Search Engine
Searches SWF scripts for patterns, strings, and Evony-specific elements
"""
import re
import os
from pathlib import Path
from typing import List, Dict, Optional, Generator
from dataclasses import dataclass, field
from enum import Enum


class SearchType(Enum):
    """Types of search operations"""
    TEXT = "text"
    REGEX = "regex"
    CLASS = "class"
    FUNCTION = "function"
    STRING = "string"
    NETWORK = "network"
    SHAREDOBJECT = "sharedobject"


@dataclass
class SearchResult:
    """Represents a single search result"""
    file_path: str
    line_number: int
    line_content: str
    match_start: int
    match_end: int
    context_before: List[str] = field(default_factory=list)
    context_after: List[str] = field(default_factory=list)
    
    @property
    def match_text(self) -> str:
        return self.line_content[self.match_start:self.match_end]


@dataclass 
class SearchQuery:
    """Search query configuration"""
    pattern: str
    search_type: SearchType = SearchType.TEXT
    case_sensitive: bool = False
    whole_word: bool = False
    include_context: bool = True
    context_lines: int = 2
    file_extensions: List[str] = field(default_factory=lambda: [".as", ".txt", ".xml"])
    max_results: int = 1000


class CodeSearchEngine:
    """
    Search engine for ActionScript code extracted from SWFs
    """
    
    # Evony-specific search presets
    PRESETS = {
        "sharedobject": r"SharedObject|getLocal|flush|data\[",
        "network": r"URLLoader|URLRequest|send|load|Socket|connect",
        "crypto": r"MD5|SHA|encrypt|decrypt|hash|cipher",
        "login": r"login|password|username|email|auth|token",
        "server": r"server|serverIp|\.php|\.aspx|api\.|ws://|wss://",
        "commands": r"sendCommand|doCommand|executeCommand|cmdType",
        "buildings": r"building|castle|wall|barrack|stable|workshop",
        "troops": r"troop|archer|warrior|cavalry|catapult|ballista",
        "resources": r"gold|food|lumber|stone|iron|resource",
        "alliance": r"alliance|guild|member|join|leave|invite",
    }
    
    def __init__(self):
        self.results: List[SearchResult] = []
        self.search_dirs: List[Path] = []
        self._cancel_flag = False
    
    def add_search_directory(self, path: str):
        """Add a directory to search"""
        p = Path(path)
        if p.exists() and p.is_dir():
            self.search_dirs.append(p)
    
    def search(self, query: SearchQuery) -> List[SearchResult]:
        """Execute search and return results"""
        self.results = []
        self._cancel_flag = False
        
        # Build regex pattern
        pattern = self._build_pattern(query)
        if not pattern:
            return []
        
        # Search all directories
        for search_dir in self.search_dirs:
            if self._cancel_flag:
                break
            self._search_directory(search_dir, pattern, query)
        
        return self.results[:query.max_results]
    
    def search_preset(self, preset_name: str, search_dir: str) -> List[SearchResult]:
        """Search using a preset pattern"""
        if preset_name not in self.PRESETS:
            return []
        
        self.add_search_directory(search_dir)
        query = SearchQuery(
            pattern=self.PRESETS[preset_name],
            search_type=SearchType.REGEX,
            case_sensitive=False
        )
        return self.search(query)
    
    def search_text(self, text: str, search_dir: str, 
                    case_sensitive: bool = False) -> List[SearchResult]:
        """Simple text search"""
        self.search_dirs = [Path(search_dir)]
        query = SearchQuery(
            pattern=text,
            search_type=SearchType.TEXT,
            case_sensitive=case_sensitive
        )
        return self.search(query)
    
    def search_regex(self, pattern: str, search_dir: str) -> List[SearchResult]:
        """Regex search"""
        self.search_dirs = [Path(search_dir)]
        query = SearchQuery(
            pattern=pattern,
            search_type=SearchType.REGEX
        )
        return self.search(query)
    
    def cancel(self):
        """Cancel ongoing search"""
        self._cancel_flag = True
    
    def _build_pattern(self, query: SearchQuery) -> Optional[re.Pattern]:
        """Build regex pattern from query"""
        try:
            pattern = query.pattern
            
            if query.search_type == SearchType.TEXT:
                pattern = re.escape(pattern)
            
            if query.whole_word:
                pattern = rf"\b{pattern}\b"
            
            flags = 0 if query.case_sensitive else re.IGNORECASE
            return re.compile(pattern, flags)
        except re.error:
            return None
    
    def _search_directory(self, directory: Path, pattern: re.Pattern, 
                          query: SearchQuery):
        """Search all matching files in directory"""
        for file_path in self._get_files(directory, query.file_extensions):
            if self._cancel_flag:
                break
            if len(self.results) >= query.max_results:
                break
            self._search_file(file_path, pattern, query)
    
    def _get_files(self, directory: Path, 
                   extensions: List[str]) -> Generator[Path, None, None]:
        """Get all files matching extensions"""
        for root, _, files in os.walk(directory):
            for filename in files:
                if any(filename.endswith(ext) for ext in extensions):
                    yield Path(root) / filename
    
    def _search_file(self, file_path: Path, pattern: re.Pattern, 
                     query: SearchQuery):
        """Search a single file"""
        try:
            lines = file_path.read_text(encoding='utf-8', errors='ignore').splitlines()
        except Exception:
            return
        
        for i, line in enumerate(lines):
            if self._cancel_flag:
                break
            
            for match in pattern.finditer(line):
                result = SearchResult(
                    file_path=str(file_path),
                    line_number=i + 1,
                    line_content=line,
                    match_start=match.start(),
                    match_end=match.end()
                )
                
                if query.include_context:
                    start = max(0, i - query.context_lines)
                    end = min(len(lines), i + query.context_lines + 1)
                    result.context_before = lines[start:i]
                    result.context_after = lines[i+1:end]
                
                self.results.append(result)
                
                if len(self.results) >= query.max_results:
                    return


class EvonyCodeAnalyzer:
    """
    Analyzes Evony-specific code patterns
    """
    
    # Known Evony class patterns
    EVONY_CLASSES = {
        "client": r"com\.evony\.client\.\w+",
        "common": r"com\.evony\.common\.\w+",
        "protocol": r"com\.evony\.protocol\.\w+",
        "autoevony": r"autoevony\.\w+",
        "roboevony": r"roboevony\.\w+",
    }
    
    # Known network endpoints
    ENDPOINT_PATTERNS = [
        r"(https?://[^\s\"']+)",
        r"(ws://[^\s\"']+)",
        r"(wss://[^\s\"']+)",
        r"serverIp\s*=\s*[\"']([^\"']+)[\"']",
        r"serverPort\s*=\s*(\d+)",
    ]
    
    def __init__(self, search_engine: Optional[CodeSearchEngine] = None):
        self.search = search_engine or CodeSearchEngine()
    
    def find_all_endpoints(self, scripts_dir: str) -> List[Dict]:
        """Find all network endpoints in scripts"""
        endpoints = []
        
        for pattern in self.ENDPOINT_PATTERNS:
            results = self.search.search_regex(pattern, scripts_dir)
            for r in results:
                endpoints.append({
                    "file": r.file_path,
                    "line": r.line_number,
                    "endpoint": r.match_text,
                    "context": r.line_content
                })
        
        return endpoints
    
    def find_all_classes(self, scripts_dir: str) -> Dict[str, List[str]]:
        """Find all Evony-related classes"""
        classes = {key: [] for key in self.EVONY_CLASSES}
        
        for category, pattern in self.EVONY_CLASSES.items():
            results = self.search.search_regex(pattern, scripts_dir)
            for r in results:
                class_name = r.match_text
                if class_name not in classes[category]:
                    classes[category].append(class_name)
        
        return classes
    
    def find_sharedobjects(self, scripts_dir: str) -> List[Dict]:
        """Find all SharedObject usage"""
        results = self.search.search_preset("sharedobject", scripts_dir)
        
        sol_usage = []
        for r in results:
            sol_usage.append({
                "file": r.file_path,
                "line": r.line_number,
                "code": r.line_content.strip(),
                "type": self._classify_sol_usage(r.line_content)
            })
        
        return sol_usage
    
    def _classify_sol_usage(self, line: str) -> str:
        """Classify the type of SharedObject usage"""
        if "getLocal" in line:
            return "read"
        elif "flush" in line:
            return "write"
        elif "data[" in line or "data." in line:
            return "access"
        return "unknown"


# Singleton instance
_search_engine: Optional[CodeSearchEngine] = None

def get_search_engine() -> CodeSearchEngine:
    """Get singleton search engine"""
    global _search_engine
    if _search_engine is None:
        _search_engine = CodeSearchEngine()
    return _search_engine
