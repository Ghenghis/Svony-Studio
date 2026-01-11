"""
Svony Studio - Path Manager
Handles all path mappings for Evony accounts

Ensures consistency between:
- Bot folder: {drive}:/{folder}/{account}/roboevony.exe
- Macromedia SOL: #localWithNet/{folder}/{account}/roboevony.exe/config.sol

When user changes drive/folder, ALL paths update correctly.
"""
import json
import shutil
import os
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any


def get_macromedia_base() -> Path:
    """Get the Macromedia SharedObjects base path"""
    appdata = os.environ.get("APPDATA", os.path.expanduser("~"))
    return Path(appdata) / "Macromedia" / "Flash Player" / "#SharedObjects"


@dataclass
class PathConfig:
    """Current path configuration"""
    drive_letter: str = "C"
    folder_name: str = "evony"
    
    @property
    def bot_path(self) -> Path:
        """Bot folder: drive:/folder"""
        return Path(f"{self.drive_letter}:/{self.folder_name}")
    
    @property
    def macromedia_path(self) -> Path:
        """Macromedia SOL path: #localWithNet/folder"""
        hash_folder = self._get_hash_folder()
        if hash_folder:
            return hash_folder / "#localWithNet" / self.folder_name
        # Fallback
        return get_macromedia_base() / "UNKNOWN" / "#localWithNet" / self.folder_name
    
    @property
    def localhost_path(self) -> Path:
        """Macromedia localhost path for original evony folder"""
        hash_folder = self._get_hash_folder()
        if hash_folder:
            return hash_folder / "localhost" / self.folder_name
        return get_macromedia_base() / "UNKNOWN" / "localhost" / self.folder_name
    
    def _get_hash_folder(self) -> Optional[Path]:
        """Get the hash folder in SharedObjects (e.g., YUGK6X86)"""
        base = get_macromedia_base()
        if base.exists():
            for item in base.iterdir():
                if item.is_dir() and not item.name.startswith('.') and not item.name.startswith('#'):
                    return item
        return None
    
    def get_account_bot_path(self, account_name: str) -> Path:
        """Get bot folder for specific account"""
        return self.bot_path / account_name
    
    def get_account_exe_path(self, account_name: str) -> Path:
        """Get roboevony.exe path"""
        return self.bot_path / account_name / "roboevony.exe"
    
    def get_account_sol_path(self, account_name: str) -> Path:
        """Get SOL folder path"""
        return self.macromedia_path / account_name / "roboevony.exe"
    
    def get_account_config_sol(self, account_name: str) -> Path:
        """Get config.sol path"""
        return self.get_account_sol_path(account_name) / "config.sol"


class PathManager:
    """Manages path configuration and account copying"""
    
    def __init__(self, config_file: Optional[Path] = None):
        if config_file:
            self.config_file = config_file
        else:
            appdata = os.environ.get("APPDATA", os.path.expanduser("~"))
            self.config_file = Path(appdata) / "SvonyStudio" / "path_config.json"
        
        self.config = self._load_config()
        self._roboevony_source: Optional[Path] = None
    
    def _load_config(self) -> PathConfig:
        """Load configuration from file"""
        if self.config_file.exists():
            try:
                data = json.loads(self.config_file.read_text())
                return PathConfig(
                    drive_letter=data.get("drive_letter", "C"),
                    folder_name=data.get("folder_name", "evony")
                )
            except Exception:
                pass
        return PathConfig()
    
    def save_config(self):
        """Save configuration to file"""
        self.config_file.parent.mkdir(parents=True, exist_ok=True)
        self.config_file.write_text(json.dumps({
            "drive_letter": self.config.drive_letter,
            "folder_name": self.config.folder_name
        }, indent=2))
    
    def set_drive(self, drive_letter: str):
        """Set drive letter (C, D, E, etc.)"""
        self.config.drive_letter = drive_letter.upper().rstrip(":")
        self.save_config()
    
    def set_folder(self, folder_name: str):
        """Set folder name (evony, evony2, etc.)"""
        self.config.folder_name = folder_name
        self.save_config()
    
    def get_paths_display(self) -> Dict[str, str]:
        """Get all paths for display"""
        return {
            "drive": self.config.drive_letter,
            "folder": self.config.folder_name,
            "bot_path": str(self.config.bot_path),
            "macromedia_path": str(self.config.macromedia_path),
            "example_account": f"{self.config.bot_path}\\AccountName\\roboevony.exe",
            "example_sol": f"{self.config.macromedia_path}\\AccountName\\roboevony.exe\\config.sol"
        }
    
    def find_roboevony_source(self) -> Optional[Path]:
        """Find a roboevony.exe to copy from"""
        if self._roboevony_source and self._roboevony_source.exists():
            return self._roboevony_source
        
        # Search common locations
        search_paths = [
            Path(r"C:\evony"),
            Path(r"C:\evony2"),
            Path(r"D:\evony"),
            self.config.bot_path
        ]
        
        for base in search_paths:
            if base.exists():
                for folder in base.iterdir():
                    if folder.is_dir():
                        exe = folder / "roboevony.exe"
                        if exe.exists():
                            self._roboevony_source = exe
                            return exe
        
        return None
    
    def setup_paths(self) -> bool:
        """Create bot folder and Macromedia folder if they don't exist"""
        try:
            self.config.bot_path.mkdir(parents=True, exist_ok=True)
            self.config.macromedia_path.mkdir(parents=True, exist_ok=True)
            return True
        except Exception as e:
            print(f"Error setting up paths: {e}")
            return False
    
    def copy_account(self, account_name: str, source_sol_path: Path) -> bool:
        """
        Copy an account to current configuration.
        Creates bot folder with roboevony.exe and SOL files in Macromedia path.
        """
        try:
            # Create bot folder
            bot_folder = self.config.get_account_bot_path(account_name)
            bot_folder.mkdir(parents=True, exist_ok=True)
            
            # Copy roboevony.exe
            exe_source = self.find_roboevony_source()
            if exe_source:
                exe_dest = self.config.get_account_exe_path(account_name)
                if not exe_dest.exists():
                    shutil.copy2(exe_source, exe_dest)
            
            # Create SOL folder and copy SOL files
            sol_folder = self.config.get_account_sol_path(account_name)
            sol_folder.mkdir(parents=True, exist_ok=True)
            
            # Copy config.sol
            if source_sol_path.exists():
                dest_sol = self.config.get_account_config_sol(account_name)
                shutil.copy2(source_sol_path, dest_sol)
            
            return True
        except Exception as e:
            print(f"Error copying account {account_name}: {e}")
            return False
    
    def get_valid_accounts(self) -> List[Dict[str, Any]]:
        """Get accounts that have both bot folder AND valid SOL config"""
        accounts = []
        
        # Check bot folder
        if not self.config.bot_path.exists():
            return accounts
        
        for folder in self.config.bot_path.iterdir():
            if not folder.is_dir():
                continue
            
            account_name = folder.name
            exe_path = folder / "roboevony.exe"
            sol_path = self.config.get_account_config_sol(account_name)
            
            if exe_path.exists() and sol_path.exists() and sol_path.stat().st_size > 100:
                accounts.append({
                    "name": account_name,
                    "exe_path": str(exe_path),
                    "sol_path": str(sol_path),
                    "sol_size": sol_path.stat().st_size
                })
        
        return sorted(accounts, key=lambda x: x["name"].lower())
    
    def scan_all_backup_locations(self) -> Dict[str, List[Dict[str, Any]]]:
        """Scan all known Macromedia backup locations for accounts"""
        backup_locations = [
            Path(r"C:\EvonyToolKit\Macromedia"),
            Path(r"D:\evony\Macromedia_1-6-24_Borg (1-6-24)\Macromedia\Flash Player"),
            Path(r"D:\Evony_from_CentOS\Macromedia\Flash Player"),
            Path(r"D:\EvonyToolKit\Macromedia\Flash Player"),
            Path(r"D:\Users\Admin\AppData\Roaming\Macromedia\Flash Player"),
            Path(r"G:\C_Drive\Evony2\evony_etk2\Flash Player"),
            Path(r"G:\C_Drive\Evony2\Macromedia\Flash Player"),
            Path(r"G:\Github\Evonytoolkit\Macromedia\Flash Player"),
        ]
        
        results = {}
        
        for location in backup_locations:
            if not location.exists():
                continue
            
            accounts = []
            # Find #SharedObjects folders
            for shared_obj in location.rglob("#SharedObjects"):
                if not shared_obj.is_dir():
                    continue
                
                # Find config.sol files
                for sol_file in shared_obj.rglob("config.sol"):
                    if sol_file.stat().st_size < 100:
                        continue
                    
                    # Parse account name from path
                    parts = sol_file.parts
                    try:
                        # Find roboevony.exe or ae.exe in path
                        for i, part in enumerate(parts):
                            if part.endswith('.exe') and i > 0:
                                account_name = parts[i-1]
                                accounts.append({
                                    "name": account_name,
                                    "sol_path": str(sol_file),
                                    "sol_size": sol_file.stat().st_size
                                })
                                break
                    except Exception:
                        pass
            
            if accounts:
                results[str(location)] = accounts
        
        return results


# Singleton instance
_path_manager: Optional[PathManager] = None

def get_path_manager() -> PathManager:
    """Get singleton PathManager instance"""
    global _path_manager
    if _path_manager is None:
        _path_manager = PathManager()
    return _path_manager
