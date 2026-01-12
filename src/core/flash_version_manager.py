"""
Svony Studio - Flash Version Manager
Manages Flash Player versions and playerglobal.swc files for compilation.
"""

import os
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)


@dataclass
class FlashVersion:
    """Represents a Flash Player version"""
    major: int
    minor: int
    file_path: Path
    file_size: int
    is_air: bool = False
    
    @property
    def version_string(self) -> str:
        return f"{self.major}.{self.minor}"
    
    @property
    def display_name(self) -> str:
        if self.is_air:
            return "AIR Global"
        return f"Flash Player {self.major}.{self.minor}"
    
    def __lt__(self, other):
        return (self.major, self.minor) < (other.major, other.minor)


class FlashVersionManager:
    """
    Manages Flash Player versions and playerglobal.swc files.
    
    Features:
    - Scan and list available versions
    - Get playerglobal.swc for target version
    - Version comparison and recommendations
    - SWF version detection
    """
    
    # SWF version to Flash Player version mapping
    SWF_TO_FLASH = {
        9: (9, 0),
        10: (10, 0),
        11: (10, 2),
        12: (10, 3),
        13: (11, 0),
        14: (11, 1),
        15: (11, 2),
        16: (11, 3),
        17: (11, 4),
        18: (11, 5),
        19: (11, 6),
        20: (11, 7),
        21: (11, 8),
        22: (11, 9),
        23: (12, 0),
        24: (13, 0),
        25: (14, 0),
        26: (15, 0),
        27: (16, 0),
        28: (17, 0),
        29: (18, 0),
        30: (19, 0),
        31: (20, 0),
        32: (21, 0),
        33: (22, 0),
        34: (23, 0),
        35: (24, 0),
        36: (25, 0),
        37: (26, 0),
        38: (27, 0),
        39: (28, 0),
        40: (29, 0),
        41: (30, 0),
        42: (31, 0),
        43: (32, 0),
    }
    
    def __init__(self, flashlib_dir: Optional[str] = None):
        if flashlib_dir:
            self.flashlib_dir = Path(flashlib_dir)
        else:
            # Default to project resources/flashlib
            self.flashlib_dir = Path(__file__).parent.parent.parent / "resources" / "flashlib"
        
        self._versions: Dict[str, FlashVersion] = {}
        self._current_version: Optional[str] = None
        
        # Scan for available versions
        self._scan_versions()
    
    def _scan_versions(self):
        """Scan flashlib directory for available versions"""
        self._versions.clear()
        
        if not self.flashlib_dir.exists():
            logger.warning(f"Flash library directory not found: {self.flashlib_dir}")
            return
        
        # Pattern for playerglobal files: playerglobal{major}_{minor}.swc
        pattern = re.compile(r'playerglobal(\d+)_(\d+)\.swc')
        
        for file_path in self.flashlib_dir.glob("*.swc"):
            filename = file_path.name
            
            # Check for AIR global
            if filename == "airglobal.swc":
                self._versions["air"] = FlashVersion(
                    major=0,
                    minor=0,
                    file_path=file_path,
                    file_size=file_path.stat().st_size,
                    is_air=True
                )
                continue
            
            # Parse playerglobal version
            match = pattern.match(filename)
            if match:
                major = int(match.group(1))
                minor = int(match.group(2))
                version_key = f"{major}.{minor}"
                
                self._versions[version_key] = FlashVersion(
                    major=major,
                    minor=minor,
                    file_path=file_path,
                    file_size=file_path.stat().st_size
                )
        
        logger.info(f"Found {len(self._versions)} Flash versions")
    
    def get_available_versions(self) -> List[FlashVersion]:
        """Get list of available Flash versions, sorted"""
        versions = [v for v in self._versions.values() if not v.is_air]
        return sorted(versions)
    
    def get_version(self, version_str: str) -> Optional[FlashVersion]:
        """Get a specific version"""
        return self._versions.get(version_str)
    
    def get_latest_version(self) -> Optional[FlashVersion]:
        """Get the latest available version"""
        versions = self.get_available_versions()
        return versions[-1] if versions else None
    
    def get_playerglobal_path(self, version_str: Optional[str] = None) -> Optional[Path]:
        """Get path to playerglobal.swc for specified version"""
        if version_str is None:
            version_str = self._current_version
        
        if version_str is None:
            # Use latest
            latest = self.get_latest_version()
            return latest.file_path if latest else None
        
        version = self._versions.get(version_str)
        return version.file_path if version else None
    
    def get_air_global_path(self) -> Optional[Path]:
        """Get path to airglobal.swc"""
        air = self._versions.get("air")
        return air.file_path if air else None
    
    def set_current_version(self, version_str: str) -> bool:
        """Set the current target version"""
        if version_str in self._versions:
            self._current_version = version_str
            logger.info(f"Set Flash version to {version_str}")
            return True
        return False
    
    def get_current_version(self) -> Optional[str]:
        """Get the current target version"""
        return self._current_version
    
    def get_version_for_swf(self, swf_version: int) -> Optional[FlashVersion]:
        """Get recommended Flash version for a SWF version"""
        if swf_version in self.SWF_TO_FLASH:
            major, minor = self.SWF_TO_FLASH[swf_version]
            version_str = f"{major}.{minor}"
            
            # Try exact match first
            if version_str in self._versions:
                return self._versions[version_str]
            
            # Find closest available version
            for v in self.get_available_versions():
                if v.major >= major:
                    return v
        
        # Default to latest
        return self.get_latest_version()
    
    def detect_swf_version(self, swf_path: str) -> Optional[int]:
        """Detect SWF version from file"""
        try:
            with open(swf_path, 'rb') as f:
                header = f.read(4)
                if len(header) >= 4:
                    return header[3]
        except Exception as e:
            logger.error(f"Failed to read SWF version: {e}")
        return None
    
    def get_recommended_version(self, swf_path: str) -> Optional[FlashVersion]:
        """Get recommended Flash version for a SWF file"""
        swf_ver = self.detect_swf_version(swf_path)
        if swf_ver:
            return self.get_version_for_swf(swf_ver)
        return self.get_latest_version()
    
    def get_version_info(self) -> Dict[str, any]:
        """Get comprehensive version information"""
        versions = self.get_available_versions()
        return {
            "flashlib_dir": str(self.flashlib_dir),
            "total_versions": len(versions),
            "current_version": self._current_version,
            "latest_version": versions[-1].version_string if versions else None,
            "has_air": "air" in self._versions,
            "versions": [
                {
                    "version": v.version_string,
                    "display_name": v.display_name,
                    "file": v.file_path.name,
                    "size_kb": v.file_size // 1024
                }
                for v in versions
            ]
        }
    
    def get_version_dropdown_values(self) -> List[str]:
        """Get version strings for UI dropdown"""
        versions = self.get_available_versions()
        return [v.display_name for v in versions]
    
    def version_from_display_name(self, display_name: str) -> Optional[str]:
        """Convert display name back to version string"""
        for v in self._versions.values():
            if v.display_name == display_name:
                return v.version_string
        return None


# Singleton instance
_manager: Optional[FlashVersionManager] = None


def get_flash_version_manager(flashlib_dir: Optional[str] = None) -> FlashVersionManager:
    """Get or create the Flash version manager singleton"""
    global _manager
    if _manager is None:
        _manager = FlashVersionManager(flashlib_dir)
    return _manager
