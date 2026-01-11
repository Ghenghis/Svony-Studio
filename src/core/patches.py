"""
Svony Studio - SWF Patching System
Modifies SWF files for server redirection, version bypass, and custom modifications
"""
import os
import re
import shutil
import struct
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class PatchType(Enum):
    """Types of patches"""
    SERVER_URL = "server_url"
    VERSION_CHECK = "version_check"
    STRING_REPLACE = "string_replace"
    BINARY_REPLACE = "binary_replace"
    SCRIPT_INJECT = "script_inject"


@dataclass
class Patch:
    """Represents a single patch operation"""
    name: str
    description: str
    patch_type: PatchType
    search_pattern: bytes
    replace_pattern: bytes
    enabled: bool = True
    applied: bool = False
    

@dataclass
class PatchResult:
    """Result of a patch operation"""
    success: bool
    patch_name: str
    matches_found: int
    matches_replaced: int
    error: Optional[str] = None


class SWFPatcher:
    """
    Applies patches to SWF files
    """
    
    # Common Evony server patterns
    SERVER_PATTERNS = [
        b"evony.com",
        b"evony2.com", 
        b"cevony.com",
        b"www1.evony.com",
        b"www2.evony.com",
    ]
    
    # Version check patterns
    VERSION_PATTERNS = [
        b"checkVersion",
        b"versionCheck",
        b"clientVersion",
        b"minVersion",
    ]
    
    def __init__(self, backup_dir: Optional[str] = None):
        self.backup_dir = Path(backup_dir) if backup_dir else None
        self.patches: List[Patch] = []
        self._init_default_patches()
    
    def _init_default_patches(self):
        """Initialize default Evony patches"""
        # Server URL redirect patch
        self.patches.append(Patch(
            name="Server Redirect",
            description="Redirect game server to custom server",
            patch_type=PatchType.SERVER_URL,
            search_pattern=b"evony.com",
            replace_pattern=b"localhost"
        ))
        
        # Version check bypass
        self.patches.append(Patch(
            name="Version Bypass",
            description="Bypass version check on login",
            patch_type=PatchType.VERSION_CHECK,
            search_pattern=b"checkVersion",
            replace_pattern=b"skipVersion"
        ))
    
    def add_patch(self, patch: Patch):
        """Add a custom patch"""
        self.patches.append(patch)
    
    def create_backup(self, swf_path: str) -> Optional[str]:
        """Create backup of SWF before patching"""
        src = Path(swf_path)
        if not src.exists():
            return None
        
        if self.backup_dir:
            backup_base = self.backup_dir
        else:
            backup_base = src.parent / "backups"
        
        backup_base.mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_name = f"{src.stem}_{timestamp}{src.suffix}"
        backup_path = backup_base / backup_name
        
        shutil.copy2(src, backup_path)
        return str(backup_path)
    
    def patch_server_url(self, swf_path: str, new_server: str, 
                         create_backup: bool = True) -> PatchResult:
        """Patch server URL in SWF"""
        if create_backup:
            self.create_backup(swf_path)
        
        try:
            data = Path(swf_path).read_bytes()
            original_size = len(data)
            matches_found = 0
            matches_replaced = 0
            
            new_server_bytes = new_server.encode('utf-8')
            
            for pattern in self.SERVER_PATTERNS:
                count = data.count(pattern)
                if count > 0:
                    matches_found += count
                    # Pad replacement to same length
                    replacement = new_server_bytes.ljust(len(pattern), b'\x00')[:len(pattern)]
                    data = data.replace(pattern, replacement)
                    matches_replaced += count
            
            if matches_replaced > 0:
                Path(swf_path).write_bytes(data)
            
            return PatchResult(
                success=matches_replaced > 0,
                patch_name="Server URL",
                matches_found=matches_found,
                matches_replaced=matches_replaced
            )
        except Exception as e:
            return PatchResult(
                success=False,
                patch_name="Server URL",
                matches_found=0,
                matches_replaced=0,
                error=str(e)
            )
    
    def patch_version_check(self, swf_path: str, 
                            create_backup: bool = True) -> PatchResult:
        """Disable version check in SWF"""
        if create_backup:
            self.create_backup(swf_path)
        
        try:
            data = Path(swf_path).read_bytes()
            matches_found = 0
            matches_replaced = 0
            
            # Common version check bypass patterns
            bypass_patterns = [
                (b"checkVersion", b"skipVersion_"),
                (b"versionCheck", b"versionSkip_"),
                (b"if(version", b"if(true||v"),
            ]
            
            for search, replace in bypass_patterns:
                count = data.count(search)
                if count > 0:
                    matches_found += count
                    replacement = replace.ljust(len(search), b'_')[:len(search)]
                    data = data.replace(search, replacement)
                    matches_replaced += count
            
            if matches_replaced > 0:
                Path(swf_path).write_bytes(data)
            
            return PatchResult(
                success=matches_replaced > 0,
                patch_name="Version Check",
                matches_found=matches_found,
                matches_replaced=matches_replaced
            )
        except Exception as e:
            return PatchResult(
                success=False,
                patch_name="Version Check",
                matches_found=0,
                matches_replaced=0,
                error=str(e)
            )
    
    def patch_string(self, swf_path: str, search: str, replace: str,
                     create_backup: bool = True) -> PatchResult:
        """Replace string in SWF"""
        if create_backup:
            self.create_backup(swf_path)
        
        try:
            data = Path(swf_path).read_bytes()
            search_bytes = search.encode('utf-8')
            replace_bytes = replace.encode('utf-8')
            
            matches_found = data.count(search_bytes)
            
            if matches_found > 0:
                # Ensure replacement is same length
                if len(replace_bytes) < len(search_bytes):
                    replace_bytes = replace_bytes.ljust(len(search_bytes), b'\x00')
                elif len(replace_bytes) > len(search_bytes):
                    replace_bytes = replace_bytes[:len(search_bytes)]
                
                data = data.replace(search_bytes, replace_bytes)
                Path(swf_path).write_bytes(data)
            
            return PatchResult(
                success=matches_found > 0,
                patch_name=f"String: {search[:20]}...",
                matches_found=matches_found,
                matches_replaced=matches_found
            )
        except Exception as e:
            return PatchResult(
                success=False,
                patch_name=f"String: {search[:20]}...",
                matches_found=0,
                matches_replaced=0,
                error=str(e)
            )
    
    def apply_all_patches(self, swf_path: str, 
                          create_backup: bool = True) -> List[PatchResult]:
        """Apply all enabled patches"""
        results = []
        
        if create_backup:
            self.create_backup(swf_path)
        
        for patch in self.patches:
            if not patch.enabled:
                continue
            
            if patch.patch_type == PatchType.SERVER_URL:
                result = self.patch_string(
                    swf_path,
                    patch.search_pattern.decode('utf-8'),
                    patch.replace_pattern.decode('utf-8'),
                    create_backup=False
                )
            elif patch.patch_type == PatchType.VERSION_CHECK:
                result = self.patch_version_check(swf_path, create_backup=False)
            else:
                result = self.patch_string(
                    swf_path,
                    patch.search_pattern.decode('utf-8'),
                    patch.replace_pattern.decode('utf-8'),
                    create_backup=False
                )
            
            patch.applied = result.success
            results.append(result)
        
        return results
    
    def find_strings(self, swf_path: str, min_length: int = 4) -> List[str]:
        """Extract all strings from SWF"""
        strings = []
        
        try:
            data = Path(swf_path).read_bytes()
            # Simple string extraction
            current = []
            
            for byte in data:
                if 32 <= byte <= 126:  # Printable ASCII
                    current.append(chr(byte))
                else:
                    if len(current) >= min_length:
                        strings.append(''.join(current))
                    current = []
            
            if len(current) >= min_length:
                strings.append(''.join(current))
                
        except Exception:
            pass
        
        return strings
    
    def find_urls(self, swf_path: str) -> List[str]:
        """Find all URLs in SWF"""
        strings = self.find_strings(swf_path, min_length=10)
        url_pattern = re.compile(r'https?://[^\s<>"{}|\\^`\[\]]+')
        
        urls = []
        for s in strings:
            matches = url_pattern.findall(s)
            urls.extend(matches)
        
        return list(set(urls))


class QuickPatchMenu:
    """
    Quick patch presets for common Evony modifications
    """
    
    PRESETS = {
        "redirect_localhost": {
            "name": "Redirect to Localhost",
            "description": "Redirect all server calls to localhost",
            "patches": [
                ("evony.com", "127.0.0.1"),
                ("evony2.com", "127.0.0.1"),
            ]
        },
        "disable_ads": {
            "name": "Disable Ads",
            "description": "Remove advertisement calls",
            "patches": [
                ("showAd", "skipAd"),
                ("loadAd", "nopeAd"),
            ]
        },
        "unlock_features": {
            "name": "Unlock Features",
            "description": "Enable debug/developer features",
            "patches": [
                ("isDebug=false", "isDebug=true_"),
                ("devMode=0", "devMode=1"),
            ]
        },
        "speed_hack": {
            "name": "Speed Modifier",
            "description": "Modify animation speeds",
            "patches": [
                ("animSpeed=1.0", "animSpeed=2.0"),
            ]
        },
    }
    
    def __init__(self, patcher: Optional[SWFPatcher] = None):
        self.patcher = patcher or SWFPatcher()
    
    def apply_preset(self, swf_path: str, preset_name: str) -> List[PatchResult]:
        """Apply a preset patch set"""
        if preset_name not in self.PRESETS:
            return []
        
        preset = self.PRESETS[preset_name]
        results = []
        
        # Create single backup
        self.patcher.create_backup(swf_path)
        
        for search, replace in preset["patches"]:
            result = self.patcher.patch_string(
                swf_path, search, replace, create_backup=False
            )
            results.append(result)
        
        return results
    
    def get_preset_names(self) -> List[str]:
        """Get list of available presets"""
        return list(self.PRESETS.keys())
    
    def get_preset_info(self, preset_name: str) -> Optional[Dict]:
        """Get information about a preset"""
        return self.PRESETS.get(preset_name)


# Singleton instance
_patcher: Optional[SWFPatcher] = None

def get_patcher() -> SWFPatcher:
    """Get singleton patcher instance"""
    global _patcher
    if _patcher is None:
        _patcher = SWFPatcher()
    return _patcher
