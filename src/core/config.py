"""
Evony SWF Studio - Configuration Management
"""

import os
import json
from pathlib import Path
from typing import Any, Dict, Optional


class Config:
    """Application configuration manager"""
    
    DEFAULT_CONFIG = {
        "appearance": "dark",
        "last_directory": "",
        "last_project": "",
        "recent_projects": [],
        "recent_files": [],
        "ffdec_path": "",
        "swftools_path": "",
        "rabcdasm_path": "",
        "ruffle_path": "",
        "flash_player_path": "",
        "default_player": "Flash Player 11",
        "auto_scan_sols": True,
        "backup_sols_on_edit": True,
        "max_recent": 10,
        "console_max_lines": 1000,
        "editor_font": "Consolas",
        "editor_font_size": 11,
        "window_geometry": "1600x1000",
    }
    
    def __init__(self, config_path: Optional[str] = None):
        if config_path:
            self.config_path = Path(config_path)
        else:
            # Default to user's AppData
            appdata = os.environ.get("APPDATA", os.path.expanduser("~"))
            self.config_path = Path(appdata) / "SvonyStudio" / "config.json"
            
        self.config = {}
        self._load()
        
    def _load(self):
        """Load configuration from file"""
        if self.config_path.exists():
            try:
                with open(self.config_path, "r") as f:
                    self.config = json.load(f)
            except Exception:
                self.config = {}
                
        # Merge with defaults
        for key, value in self.DEFAULT_CONFIG.items():
            if key not in self.config:
                self.config[key] = value
                
    def save(self):
        """Save configuration to file"""
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(self.config_path, "w") as f:
            json.dump(self.config, f, indent=2)
            
    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value"""
        return self.config.get(key, default or self.DEFAULT_CONFIG.get(key))
        
    def set(self, key: str, value: Any):
        """Set configuration value"""
        self.config[key] = value
        
    def add_recent_project(self, path: str):
        """Add project to recent list"""
        recent = self.config.get("recent_projects", [])
        
        # Remove if already exists
        if path in recent:
            recent.remove(path)
            
        # Add to front
        recent.insert(0, path)
        
        # Trim to max
        self.config["recent_projects"] = recent[:self.get("max_recent", 10)]
        
    def add_recent_file(self, path: str):
        """Add file to recent list"""
        recent = self.config.get("recent_files", [])
        
        if path in recent:
            recent.remove(path)
            
        recent.insert(0, path)
        self.config["recent_files"] = recent[:self.get("max_recent", 10)]
        
    def get_recent_projects(self) -> list:
        """Get recent projects list"""
        return self.config.get("recent_projects", [])
        
    def get_recent_files(self) -> list:
        """Get recent files list"""
        return self.config.get("recent_files", [])
