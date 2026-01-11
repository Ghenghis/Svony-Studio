"""
Evony SWF Studio - SOL (Local Shared Object) Manager
Handles Flash cookie files for account management
"""

import os
import json
import shutil
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Any
import struct
import sqlite3

# Try to import Py3AMF for SOL parsing
try:
    import pyamf.sol
    HAS_PYAMF = True
except ImportError:
    HAS_PYAMF = False


class SOLManager:
    """Manages Flash Local Shared Objects (SOL files / Flash cookies)"""
    
    # Known Evony-related SOL names
    EVONY_SOL_NAMES = [
        "cevony_sol",
        "evony_sol",
        "evony_settings",
        "evony_cache",
        "robo_sol",
        "roboevony",
        "autoevony",
    ]
    
    # Known Evony domains
    EVONY_DOMAINS = [
        "evony.com",
        "evony2.com",
        "cevony",
        "robo",
        "autoevony",
        "localhost",
    ]
    
    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path
        self.sol_locations = self._get_sol_locations()
        self.accounts = []
        
        # Initialize database if path provided
        if db_path:
            self._init_db()
            
    def _get_sol_locations(self) -> List[Path]:
        """Get standard SOL file locations"""
        locations = []
        
        # Windows locations
        appdata = os.environ.get("APPDATA", "")
        if appdata:
            locations.extend([
                Path(appdata) / "Macromedia" / "Flash Player" / "#SharedObjects",
                Path(appdata) / "Adobe" / "Flash Player" / "SharedObjects",
            ])
            
        # Additional Windows paths
        localappdata = os.environ.get("LOCALAPPDATA", "")
        if localappdata:
            locations.append(
                Path(localappdata) / "Macromedia" / "Flash Player" / "#SharedObjects"
            )
            
        # Linux paths
        home = os.path.expanduser("~")
        locations.extend([
            Path(home) / ".macromedia" / "Flash_Player" / "#SharedObjects",
            Path(home) / ".adobe" / "Flash_Player" / "SharedObjects",
        ])
        
        # macOS paths
        locations.append(
            Path(home) / "Library" / "Preferences" / "Macromedia" / "Flash Player" / "#SharedObjects"
        )
        
        return [loc for loc in locations if loc.exists()]
        
    def _init_db(self):
        """Initialize SQLite database for account storage"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS accounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT,
                password TEXT,
                server TEXT,
                server_ip TEXT,
                player_id TEXT,
                player_name TEXT,
                alliance TEXT,
                last_login TEXT,
                sol_path TEXT,
                created_at TEXT,
                updated_at TEXT,
                UNIQUE(username, server)
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sol_backups (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                account_id INTEGER,
                backup_path TEXT,
                created_at TEXT,
                FOREIGN KEY (account_id) REFERENCES accounts(id)
            )
        ''')
        
        conn.commit()
        conn.close()
        
    def scan_all(self, filter_evony: bool = True) -> List[Dict]:
        """Scan all SOL locations and extract accounts
        
        Args:
            filter_evony: If True, only return Evony-related SOL files
            
        Returns:
            List of account dictionaries
        """
        accounts = []
        
        for base_path in self.sol_locations:
            accounts.extend(self._scan_location(base_path, filter_evony))
            
        self.accounts = accounts
        return accounts
        
    def _scan_location(self, base_path: Path, filter_evony: bool) -> List[Dict]:
        """Scan a single SOL location"""
        accounts = []
        
        # SOL files are stored in: #SharedObjects/<random>/<domain>/<name>.sol
        for random_dir in base_path.iterdir():
            if not random_dir.is_dir():
                continue
                
            for domain_dir in random_dir.iterdir():
                if not domain_dir.is_dir():
                    continue
                    
                domain = domain_dir.name
                
                # Filter for Evony domains
                if filter_evony and not self._is_evony_domain(domain):
                    continue
                    
                # Scan SOL files
                for sol_file in domain_dir.glob("*.sol"):
                    try:
                        account = self._parse_sol(sol_file, domain)
                        if account:
                            accounts.append(account)
                    except Exception as e:
                        # Log error but continue
                        pass
                        
        return accounts
        
    def _is_evony_domain(self, domain: str) -> bool:
        """Check if domain is Evony-related"""
        domain_lower = domain.lower()
        return any(kw in domain_lower for kw in self.EVONY_DOMAINS)
        
    def _parse_sol(self, sol_path: Path, domain: str) -> Optional[Dict]:
        """Parse a SOL file and extract account data"""
        account = {
            "sol_path": str(sol_path),
            "sol_name": sol_path.stem,
            "domain": domain,
            "raw_data": {}
        }
        
        if HAS_PYAMF:
            return self._parse_sol_pyamf(sol_path, account)
        else:
            return self._parse_sol_basic(sol_path, account)
            
    def _parse_sol_pyamf(self, sol_path: Path, account: Dict) -> Optional[Dict]:
        """Parse SOL using Py3AMF library"""
        try:
            with open(sol_path, "rb") as f:
                sol_data = pyamf.sol.load(f)
                
            account["raw_data"] = dict(sol_data)
            
            # Extract known fields
            account.update({
                "username": sol_data.get("username", sol_data.get("user", "")),
                "password": sol_data.get("password", sol_data.get("pwd", "")),
                "server": sol_data.get("server", sol_data.get("serverName", "")),
                "serverIp": sol_data.get("serverIp", sol_data.get("ip", "")),
                "playerId": sol_data.get("playerId", sol_data.get("uid", "")),
                "playerName": sol_data.get("playerName", sol_data.get("name", "")),
                "alliance": sol_data.get("alliance", sol_data.get("allianceName", "")),
                "lastLogin": sol_data.get("lastLogin", ""),
            })
            
            # Clean empty strings
            account = {k: v for k, v in account.items() if v != ""}
            
            return account
            
        except Exception as e:
            account["error"] = str(e)
            return account
            
    def _parse_sol_basic(self, sol_path: Path, account: Dict) -> Optional[Dict]:
        """Basic SOL parsing without Py3AMF - extracts readable strings"""
        try:
            with open(sol_path, "rb") as f:
                data = f.read()
                
            # SOL header check
            if not data.startswith(b'\x00\xbf'):
                return None
                
            # Extract readable strings (basic approach)
            strings = self._extract_strings(data)
            
            # Try to identify known patterns
            for s in strings:
                s_lower = s.lower()
                if "@" in s and "." in s:
                    account["username"] = s
                elif s_lower.startswith(("server", "cc", "na", "eu", "s")):
                    if not account.get("server"):
                        account["server"] = s
                        
            account["extracted_strings"] = strings[:20]  # First 20 strings
            
            return account
            
        except Exception as e:
            account["error"] = str(e)
            return account
            
    def _extract_strings(self, data: bytes, min_length: int = 4) -> List[str]:
        """Extract readable ASCII strings from binary data"""
        strings = []
        current = []
        
        for byte in data:
            if 32 <= byte <= 126:  # Printable ASCII
                current.append(chr(byte))
            else:
                if len(current) >= min_length:
                    strings.append("".join(current))
                current = []
                
        if len(current) >= min_length:
            strings.append("".join(current))
            
        return strings
        
    def save_sol(self, sol_path: str, data: Dict, name: str = "cevony_sol") -> bool:
        """Save data to SOL file
        
        Args:
            sol_path: Path to save SOL file
            data: Dictionary of data to save
            name: SOL object name
            
        Returns:
            True if successful
        """
        if not HAS_PYAMF:
            raise ImportError("Py3AMF is required to save SOL files")
            
        try:
            with open(sol_path, "wb") as f:
                pyamf.sol.save(f, data, name)
            return True
        except Exception:
            return False
            
    def backup_sol(self, sol_path: str, backup_dir: str) -> str:
        """Create a backup of a SOL file
        
        Args:
            sol_path: Path to original SOL file
            backup_dir: Directory to save backup
            
        Returns:
            Path to backup file
        """
        os.makedirs(backup_dir, exist_ok=True)
        
        sol_path = Path(sol_path)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_name = f"{sol_path.stem}_{timestamp}{sol_path.suffix}"
        backup_path = Path(backup_dir) / backup_name
        
        shutil.copy2(sol_path, backup_path)
        
        return str(backup_path)
        
    def export_to_json(self, account: Dict, output_path: str) -> bool:
        """Export account to JSON file
        
        Args:
            account: Account dictionary
            output_path: Path to save JSON
            
        Returns:
            True if successful
        """
        try:
            # Remove non-serializable data
            export_data = {
                k: v for k, v in account.items() 
                if k not in ["raw_data", "extracted_strings"]
            }
            
            with open(output_path, "w") as f:
                json.dump(export_data, f, indent=2, default=str)
                
            return True
            
        except Exception:
            return False
            
    def import_from_json(self, json_path: str, target_sol: str) -> bool:
        """Import account from JSON and save to SOL
        
        Args:
            json_path: Path to JSON file
            target_sol: Path to save SOL
            
        Returns:
            True if successful
        """
        try:
            with open(json_path, "r") as f:
                data = json.load(f)
                
            return self.save_sol(target_sol, data)
            
        except Exception:
            return False
            
    def get_account_by_server(self, server: str) -> List[Dict]:
        """Get all accounts for a specific server"""
        return [acc for acc in self.accounts if acc.get("server") == server]
        
    def get_account_by_username(self, username: str) -> Optional[Dict]:
        """Get account by username"""
        for acc in self.accounts:
            if acc.get("username") == username:
                return acc
        return None
        
    def save_to_db(self, account: Dict) -> bool:
        """Save account to database"""
        if not self.db_path:
            return False
            
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            now = datetime.now().isoformat()
            
            cursor.execute('''
                INSERT OR REPLACE INTO accounts 
                (username, password, server, server_ip, player_id, 
                 player_name, alliance, last_login, sol_path, 
                 created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 
                        COALESCE((SELECT created_at FROM accounts 
                                  WHERE username=? AND server=?), ?), ?)
            ''', (
                account.get("username"),
                account.get("password"),
                account.get("server"),
                account.get("serverIp"),
                account.get("playerId"),
                account.get("playerName"),
                account.get("alliance"),
                account.get("lastLogin"),
                account.get("sol_path"),
                account.get("username"),
                account.get("server"),
                now,
                now
            ))
            
            conn.commit()
            conn.close()
            return True
            
        except Exception:
            return False
            
    def load_from_db(self) -> List[Dict]:
        """Load all accounts from database"""
        if not self.db_path:
            return []
            
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('SELECT * FROM accounts ORDER BY server, username')
            rows = cursor.fetchall()
            
            columns = [desc[0] for desc in cursor.description]
            accounts = [dict(zip(columns, row)) for row in rows]
            
            conn.close()
            return accounts
            
        except Exception:
            return []


class SOLEditor:
    """GUI-friendly SOL editor class"""
    
    def __init__(self, sol_path: str):
        self.sol_path = sol_path
        self.data = {}
        self.modified = False
        
        self._load()
        
    def _load(self):
        """Load SOL data"""
        if HAS_PYAMF:
            with open(self.sol_path, "rb") as f:
                self.data = dict(pyamf.sol.load(f))
        else:
            raise ImportError("Py3AMF required for SOL editing")
            
    def get(self, key: str, default: Any = None) -> Any:
        """Get a value"""
        return self.data.get(key, default)
        
    def set(self, key: str, value: Any):
        """Set a value"""
        self.data[key] = value
        self.modified = True
        
    def delete(self, key: str) -> bool:
        """Delete a key"""
        if key in self.data:
            del self.data[key]
            self.modified = True
            return True
        return False
        
    def keys(self) -> List[str]:
        """Get all keys"""
        return list(self.data.keys())
        
    def save(self, backup: bool = True) -> bool:
        """Save changes
        
        Args:
            backup: Create backup before saving
        """
        try:
            if backup:
                # Create backup
                backup_path = f"{self.sol_path}.bak"
                shutil.copy2(self.sol_path, backup_path)
                
            # Determine SOL name from filename
            name = Path(self.sol_path).stem
            
            with open(self.sol_path, "wb") as f:
                pyamf.sol.save(f, self.data, name)
                
            self.modified = False
            return True
            
        except Exception:
            return False
            
    def reload(self):
        """Reload from file, discarding changes"""
        self._load()
        self.modified = False


# ========== SOL MANAGER V2.0 ENHANCEMENTS ==========

class SOLDiff:
    """Compare two SOL files and track differences"""

    def __init__(self, sol1_path: str, sol2_path: str):
        self.sol1_path = sol1_path
        self.sol2_path = sol2_path
        self.differences: Dict[str, Any] = {}
        self._compare()

    def _compare(self):
        """Compare the two SOL files"""
        if not HAS_PYAMF:
            self.differences = {"error": "PyAMF required for comparison"}
            return

        try:
            with open(self.sol1_path, "rb") as f:
                data1 = dict(pyamf.sol.load(f))
            with open(self.sol2_path, "rb") as f:
                data2 = dict(pyamf.sol.load(f))

            all_keys = set(data1.keys()) | set(data2.keys())

            for key in all_keys:
                if key not in data1:
                    self.differences[key] = {"type": "added", "value": data2[key]}
                elif key not in data2:
                    self.differences[key] = {"type": "removed", "value": data1[key]}
                elif data1[key] != data2[key]:
                    self.differences[key] = {
                        "type": "modified",
                        "old": data1[key],
                        "new": data2[key]
                    }
        except Exception as e:
            self.differences = {"error": str(e)}

    def has_changes(self) -> bool:
        """Check if there are any differences"""
        return len(self.differences) > 0 and "error" not in self.differences

    def get_summary(self) -> Dict[str, int]:
        """Get summary of changes"""
        if "error" in self.differences:
            return {"error": 1}

        summary = {"added": 0, "removed": 0, "modified": 0}
        for diff in self.differences.values():
            if isinstance(diff, dict) and "type" in diff:
                summary[diff["type"]] = summary.get(diff["type"], 0) + 1
        return summary


class SOLMerger:
    """Merge multiple SOL files"""

    def __init__(self):
        self.sources: List[str] = []
        self.merged_data: Dict[str, Any] = {}

    def add_source(self, sol_path: str, priority: int = 0):
        """Add a SOL file as merge source"""
        self.sources.append((sol_path, priority))

    def merge(self, conflict_strategy: str = "latest") -> Dict[str, Any]:
        """
        Merge all sources.

        Args:
            conflict_strategy: How to handle conflicts
                - "latest": Use value from highest priority source
                - "first": Use first encountered value
                - "combine": Combine lists/dicts

        Returns:
            Merged data dictionary
        """
        if not HAS_PYAMF:
            raise ImportError("PyAMF required for SOL merging")

        # Sort by priority
        sorted_sources = sorted(self.sources, key=lambda x: x[1])

        for sol_path, _ in sorted_sources:
            try:
                with open(sol_path, "rb") as f:
                    data = dict(pyamf.sol.load(f))

                for key, value in data.items():
                    if key not in self.merged_data:
                        self.merged_data[key] = value
                    elif conflict_strategy == "latest":
                        self.merged_data[key] = value
                    elif conflict_strategy == "combine":
                        self._combine_values(key, value)
            except Exception:
                continue

        return self.merged_data

    def _combine_values(self, key: str, new_value: Any):
        """Combine values for merge"""
        existing = self.merged_data.get(key)

        if isinstance(existing, list) and isinstance(new_value, list):
            self.merged_data[key] = existing + new_value
        elif isinstance(existing, dict) and isinstance(new_value, dict):
            existing.update(new_value)
        else:
            self.merged_data[key] = new_value

    def save(self, output_path: str, name: str = "merged_sol") -> bool:
        """Save merged data to SOL file"""
        if not HAS_PYAMF:
            return False

        try:
            with open(output_path, "wb") as f:
                pyamf.sol.save(f, self.merged_data, name)
            return True
        except Exception:
            return False


class SOLWatcher:
    """Watch SOL files for changes"""

    def __init__(self, callback: Optional[Any] = None):
        self.watched_paths: Dict[str, float] = {}  # path -> last_modified
        self.callback = callback
        self._running = False
        self._thread: Optional[Any] = None

    def watch(self, sol_path: str):
        """Add a SOL file to watch"""
        path = Path(sol_path)
        if path.exists():
            self.watched_paths[str(path)] = path.stat().st_mtime

    def unwatch(self, sol_path: str):
        """Remove a SOL file from watch"""
        self.watched_paths.pop(str(Path(sol_path)), None)

    def start(self, interval: float = 1.0):
        """Start watching for changes"""
        import threading

        self._running = True
        self._thread = threading.Thread(
            target=self._watch_loop,
            args=(interval,),
            daemon=True
        )
        self._thread.start()

    def stop(self):
        """Stop watching"""
        self._running = False

    def _watch_loop(self, interval: float):
        """Watch loop"""
        import time

        while self._running:
            for path, last_mtime in list(self.watched_paths.items()):
                try:
                    current_mtime = Path(path).stat().st_mtime
                    if current_mtime > last_mtime:
                        self.watched_paths[path] = current_mtime
                        if self.callback:
                            self.callback(path)
                except Exception:
                    pass
            time.sleep(interval)


class SOLValidator:
    """Validate SOL file structure and data"""

    # Expected fields for Evony SOL files
    EVONY_REQUIRED_FIELDS = ["username", "server"]
    EVONY_OPTIONAL_FIELDS = [
        "password", "serverIp", "playerId", "playerName",
        "alliance", "lastLogin", "settings"
    ]

    def __init__(self, sol_path: str):
        self.sol_path = sol_path
        self.errors: List[str] = []
        self.warnings: List[str] = []
        self.data: Dict[str, Any] = {}

    def validate(self) -> bool:
        """
        Validate the SOL file.

        Returns:
            True if valid, False if errors found
        """
        self.errors = []
        self.warnings = []

        # Check file exists
        if not Path(self.sol_path).exists():
            self.errors.append(f"File not found: {self.sol_path}")
            return False

        # Check file size
        size = Path(self.sol_path).stat().st_size
        if size < 10:
            self.errors.append("File too small to be valid SOL")
            return False

        # Check header
        with open(self.sol_path, "rb") as f:
            header = f.read(2)
            if header != b'\x00\xbf':
                self.errors.append("Invalid SOL header")
                return False

        # Try to parse
        if HAS_PYAMF:
            try:
                with open(self.sol_path, "rb") as f:
                    self.data = dict(pyamf.sol.load(f))
            except Exception as e:
                self.errors.append(f"Parse error: {e}")
                return False

            # Check required fields
            for field in self.EVONY_REQUIRED_FIELDS:
                if field not in self.data:
                    self.warnings.append(f"Missing recommended field: {field}")

        return len(self.errors) == 0

    def get_report(self) -> Dict[str, Any]:
        """Get validation report"""
        return {
            "valid": len(self.errors) == 0,
            "errors": self.errors,
            "warnings": self.warnings,
            "fields": list(self.data.keys()) if self.data else []
        }


class SOLEncryption:
    """Encrypt/decrypt SOL data for secure storage"""

    def __init__(self, key: Optional[bytes] = None):
        """
        Initialize encryption.

        Args:
            key: 32-byte encryption key (generated if not provided)
        """
        self.key = key or self._generate_key()

    def _generate_key(self) -> bytes:
        """Generate a random encryption key"""
        import os
        return os.urandom(32)

    def encrypt_sol(self, sol_path: str, output_path: str) -> bool:
        """
        Encrypt a SOL file.

        Args:
            sol_path: Path to source SOL
            output_path: Path for encrypted output

        Returns:
            True if encryption succeeded
        """
        try:
            with open(sol_path, "rb") as f:
                data = f.read()

            encrypted = self._xor_encrypt(data)

            with open(output_path, "wb") as f:
                f.write(encrypted)

            return True
        except Exception:
            return False

    def decrypt_sol(self, encrypted_path: str, output_path: str) -> bool:
        """
        Decrypt an encrypted SOL file.

        Args:
            encrypted_path: Path to encrypted file
            output_path: Path for decrypted SOL

        Returns:
            True if decryption succeeded
        """
        try:
            with open(encrypted_path, "rb") as f:
                data = f.read()

            decrypted = self._xor_encrypt(data)  # XOR is symmetric

            with open(output_path, "wb") as f:
                f.write(decrypted)

            return True
        except Exception:
            return False

    def _xor_encrypt(self, data: bytes) -> bytes:
        """Simple XOR encryption"""
        result = bytearray(len(data))
        key_len = len(self.key)

        for i, byte in enumerate(data):
            result[i] = byte ^ self.key[i % key_len]

        return bytes(result)
