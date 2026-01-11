"""
Svony Studio - Project Management
"Resistance is Futile"
"""

import os
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional
import shutil


class SvonyProject:
    """Manages an Evony SWF Studio project"""
    
    PROJECT_VERSION = "1.0"
    
    def __init__(self, path: Optional[str] = None):
        self.path = path
        self.name = ""
        self.description = ""
        self.created = None
        self.modified = None
        self.swf_files = []
        self.sol_files = []
        self.scripts = []
        self.settings = {}
        
        if path and os.path.exists(path):
            self.load(path)
            
    def create(self, path: str, name: str):
        """Create a new project"""
        self.path = path
        self.name = name
        self.created = datetime.now().isoformat()
        self.modified = self.created
        
        # Create project structure
        project_dir = Path(path)
        
        dirs = [
            "clients",
            "clients/original",
            "clients/working",
            "clients/patches",
            "bots",
            "bots/scripts",
            "accounts",
            "accounts/sol_backup",
            "assets",
            "assets/images",
            "assets/sounds",
            "assets/exports",
            "builds",
            "builds/releases",
            "docs",
        ]
        
        for d in dirs:
            (project_dir / d).mkdir(parents=True, exist_ok=True)
            
        # Create project file
        self.save()
        
        return self
        
    def load(self, path: str):
        """Load a project from file"""
        project_file = Path(path)
        
        if project_file.is_dir():
            project_file = project_file / "project.svony"
            
        if not project_file.exists():
            raise FileNotFoundError(f"Project file not found: {project_file}")
            
        with open(project_file, "r") as f:
            data = json.load(f)
            
        self.path = str(project_file.parent)
        self.name = data.get("name", "")
        self.description = data.get("description", "")
        self.created = data.get("created")
        self.modified = data.get("modified")
        self.swf_files = data.get("swf_files", [])
        self.sol_files = data.get("sol_files", [])
        self.scripts = data.get("scripts", [])
        self.settings = data.get("settings", {})
        
        return self
        
    def save(self):
        """Save the project"""
        if not self.path:
            raise ValueError("Project path not set")
            
        self.modified = datetime.now().isoformat()
        
        data = {
            "version": self.PROJECT_VERSION,
            "name": self.name,
            "description": self.description,
            "created": self.created,
            "modified": self.modified,
            "swf_files": self.swf_files,
            "sol_files": self.sol_files,
            "scripts": self.scripts,
            "settings": self.settings,
        }
        
        project_file = Path(self.path) / "project.svony"
        
        with open(project_file, "w") as f:
            json.dump(data, f, indent=2)
            
    def add_swf(self, swf_path: str, copy: bool = True) -> str:
        """Add a SWF file to the project"""
        swf_path = Path(swf_path)
        
        if copy:
            # Copy to clients/original
            dest = Path(self.path) / "clients" / "original" / swf_path.name
            shutil.copy2(swf_path, dest)
            
            # Create working copy
            working = Path(self.path) / "clients" / "working" / swf_path.name
            shutil.copy2(swf_path, working)
            
            rel_path = str(dest.relative_to(self.path))
        else:
            rel_path = str(swf_path)
            
        if rel_path not in self.swf_files:
            self.swf_files.append(rel_path)
            
        self.save()
        return rel_path
        
    def get_working_swf(self, swf_name: str) -> Optional[str]:
        """Get the working copy of a SWF"""
        working = Path(self.path) / "clients" / "working" / swf_name
        if working.exists():
            return str(working)
        return None
        
    def create_patch(self, swf_name: str, patch_name: str) -> str:
        """Create a patch backup of current working SWF"""
        working = self.get_working_swf(swf_name)
        if not working:
            raise FileNotFoundError(f"Working SWF not found: {swf_name}")
            
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        patch_dir = Path(self.path) / "clients" / "patches" / swf_name
        patch_dir.mkdir(parents=True, exist_ok=True)
        
        patch_path = patch_dir / f"{patch_name}_{timestamp}.swf"
        shutil.copy2(working, patch_path)
        
        return str(patch_path)
        
    def add_bot_script(self, script_content: str, name: str) -> str:
        """Add a bot script to the project"""
        scripts_dir = Path(self.path) / "bots" / "scripts"
        script_path = scripts_dir / f"{name}.txt"
        
        with open(script_path, "w") as f:
            f.write(script_content)
            
        rel_path = str(script_path.relative_to(self.path))
        if rel_path not in self.scripts:
            self.scripts.append(rel_path)
            
        self.save()
        return rel_path
        
    def get_project_tree(self) -> Dict:
        """Get project directory structure as tree"""
        tree = {
            "name": self.name,
            "type": "project",
            "children": []
        }
        
        def scan_dir(path: Path, parent: Dict):
            for item in sorted(path.iterdir()):
                node = {
                    "name": item.name,
                    "path": str(item),
                    "type": "directory" if item.is_dir() else "file",
                }
                
                if item.is_dir():
                    node["children"] = []
                    scan_dir(item, node)
                else:
                    # Add file-specific info
                    node["size"] = item.stat().st_size
                    node["extension"] = item.suffix.lower()
                    
                parent["children"].append(node)
                
        if self.path:
            scan_dir(Path(self.path), tree)
            
        return tree
