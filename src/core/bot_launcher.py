"""
Svony Studio - Bot Launcher
Launches RoboEvony/AutoEvony bots with Tor node support

Port assignment: 9000-9999 (100 nodes, 10 accounts per node)
"""
import os
import subprocess
import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime

from .path_manager import get_path_manager, PathManager


@dataclass
class TorNode:
    """Represents a Tor node with port assignment"""
    port: int
    max_accounts: int = 10
    assigned_accounts: List[str] = field(default_factory=list)
    
    @property
    def available_slots(self) -> int:
        return self.max_accounts - len(self.assigned_accounts)
    
    @property
    def is_full(self) -> bool:
        return len(self.assigned_accounts) >= self.max_accounts


class BotLauncher:
    """Launches bots with Tor node management"""
    
    PORT_START = 9000
    PORT_END = 9999
    ACCOUNTS_PER_NODE = 10
    
    def __init__(self, path_manager: Optional[PathManager] = None):
        self.path_manager = path_manager or get_path_manager()
        self.nodes: Dict[int, TorNode] = {}
        self.account_assignments: Dict[str, int] = {}  # account -> port
        self._load_assignments()
    
    def _get_assignments_file(self) -> Path:
        """Get path to port assignments file"""
        appdata = os.environ.get("APPDATA", os.path.expanduser("~"))
        return Path(appdata) / "SvonyStudio" / "port_assignments.json"
    
    def _load_assignments(self):
        """Load existing port assignments"""
        assignments_file = self._get_assignments_file()
        if assignments_file.exists():
            try:
                data = json.loads(assignments_file.read_text())
                self.account_assignments = data.get("accounts", {})
                
                # Rebuild nodes from assignments
                for account, port in self.account_assignments.items():
                    if port not in self.nodes:
                        self.nodes[port] = TorNode(port=port)
                    if account not in self.nodes[port].assigned_accounts:
                        self.nodes[port].assigned_accounts.append(account)
            except Exception:
                pass
    
    def _save_assignments(self):
        """Save port assignments to file"""
        assignments_file = self._get_assignments_file()
        assignments_file.parent.mkdir(parents=True, exist_ok=True)
        
        data = {
            "accounts": self.account_assignments,
            "last_updated": datetime.now().isoformat()
        }
        assignments_file.write_text(json.dumps(data, indent=2))
    
    def assign_port(self, account_name: str, random_port: bool = False) -> int:
        """Assign a port to an account"""
        # Check if already assigned
        if account_name in self.account_assignments:
            return self.account_assignments[account_name]
        
        if random_port:
            import random
            port = random.randint(self.PORT_START, self.PORT_END)
        else:
            # Find next available port with space
            port = self._find_available_port()
        
        # Create node if needed
        if port not in self.nodes:
            self.nodes[port] = TorNode(port=port)
        
        # Assign account
        self.nodes[port].assigned_accounts.append(account_name)
        self.account_assignments[account_name] = port
        self._save_assignments()
        
        return port
    
    def _find_available_port(self) -> int:
        """Find the next available port with space"""
        # Try existing nodes first
        for port, node in sorted(self.nodes.items()):
            if not node.is_full:
                return port
        
        # Find next unused port
        for port in range(self.PORT_START, self.PORT_END + 1):
            if port not in self.nodes:
                return port
        
        # Fallback to first port
        return self.PORT_START
    
    def get_node_for_account(self, account_name: str) -> Tuple[int, int]:
        """Get (node_number, port) for an account"""
        port = self.assign_port(account_name)
        node_number = (port - self.PORT_START) // self.ACCOUNTS_PER_NODE + 1
        return node_number, port
    
    def launch_bot(self, account_name: str, use_tor: bool = True) -> bool:
        """Launch a bot for the given account"""
        # Get executable path
        exe_path = self.path_manager.config.get_account_exe_path(account_name)
        
        if not exe_path.exists():
            print(f"[Bot] Error: {exe_path} not found")
            return False
        
        # Check SOL file exists
        sol_path = self.path_manager.config.get_account_config_sol(account_name)
        if not sol_path.exists() or sol_path.stat().st_size < 100:
            print(f"[Bot] Warning: {account_name} has no valid SOL data")
        
        # Get port assignment
        node_number, port = self.get_node_for_account(account_name)
        
        print(f"[Bot] Launching {account_name} on Node {node_number}, Port {port}")
        
        try:
            # Launch the bot
            subprocess.Popen(
                [str(exe_path)],
                cwd=str(exe_path.parent),
                creationflags=subprocess.CREATE_NEW_CONSOLE if os.name == 'nt' else 0
            )
            return True
        except Exception as e:
            print(f"[Bot] Launch error: {e}")
            return False
    
    def launch_multiple(self, account_names: List[str], delay_seconds: int = 2) -> int:
        """Launch multiple bots with delay between launches"""
        import time
        
        launched = 0
        for i, account in enumerate(account_names):
            if self.launch_bot(account):
                launched += 1
            
            # Delay between launches (except for last one)
            if i < len(account_names) - 1 and delay_seconds > 0:
                time.sleep(delay_seconds)
        
        return launched
    
    def get_valid_accounts(self) -> List[Dict]:
        """Get all accounts with valid SOL files"""
        return self.path_manager.get_valid_accounts()
    
    def get_status(self) -> Dict:
        """Get current launcher status"""
        accounts = self.get_valid_accounts()
        
        nodes_in_use = len(self.nodes)
        accounts_assigned = len(self.account_assignments)
        
        return {
            "total_accounts": len(accounts),
            "accounts_assigned": accounts_assigned,
            "nodes_in_use": nodes_in_use,
            "port_range": f"{self.PORT_START}-{self.PORT_END}",
            "accounts_per_node": self.ACCOUNTS_PER_NODE
        }
    
    def reset_assignments(self):
        """Reset all port assignments"""
        self.nodes = {}
        self.account_assignments = {}
        self._save_assignments()


# Singleton instance
_bot_launcher: Optional[BotLauncher] = None

def get_bot_launcher() -> BotLauncher:
    """Get singleton BotLauncher instance"""
    global _bot_launcher
    if _bot_launcher is None:
        _bot_launcher = BotLauncher()
    return _bot_launcher


# ========== BOT LAUNCHER V2.0 ENHANCEMENTS ==========

@dataclass
class BotProcess:
    """Represents a running bot process"""
    account_name: str
    process_id: int
    port: int
    start_time: datetime
    status: str = "running"
    cpu_usage: float = 0.0
    memory_mb: float = 0.0


@dataclass
class BotSchedule:
    """Represents a scheduled bot launch"""
    account_name: str
    start_time: datetime
    repeat_interval: Optional[int] = None  # seconds
    enabled: bool = True
    last_run: Optional[datetime] = None


class BotMonitor:
    """Monitor running bot processes"""

    def __init__(self):
        self.processes: Dict[str, BotProcess] = {}
        self._monitoring = False
        self._monitor_thread: Optional[Any] = None

    def register_process(self, account_name: str, pid: int, port: int):
        """Register a new bot process"""
        self.processes[account_name] = BotProcess(
            account_name=account_name,
            process_id=pid,
            port=port,
            start_time=datetime.now()
        )

    def unregister_process(self, account_name: str):
        """Unregister a bot process"""
        self.processes.pop(account_name, None)

    def get_process(self, account_name: str) -> Optional[BotProcess]:
        """Get process info for an account"""
        return self.processes.get(account_name)

    def is_running(self, account_name: str) -> bool:
        """Check if a bot is running for an account"""
        proc = self.processes.get(account_name)
        if not proc:
            return False

        # Check if process is still alive
        try:
            import psutil
            return psutil.pid_exists(proc.process_id)
        except ImportError:
            # Fallback without psutil
            return proc.status == "running"

    def get_all_running(self) -> List[BotProcess]:
        """Get all running bot processes"""
        return [p for p in self.processes.values() if self.is_running(p.account_name)]

    def start_monitoring(self, interval: int = 5):
        """Start background monitoring"""
        import threading

        self._monitoring = True
        self._monitor_thread = threading.Thread(
            target=self._monitor_loop,
            args=(interval,),
            daemon=True
        )
        self._monitor_thread.start()

    def stop_monitoring(self):
        """Stop background monitoring"""
        self._monitoring = False

    def _monitor_loop(self, interval: int):
        """Monitoring loop"""
        import time

        while self._monitoring:
            self._update_process_stats()
            time.sleep(interval)

    def _update_process_stats(self):
        """Update process statistics"""
        try:
            import psutil

            for account_name, proc in list(self.processes.items()):
                try:
                    p = psutil.Process(proc.process_id)
                    proc.cpu_usage = p.cpu_percent()
                    proc.memory_mb = p.memory_info().rss / (1024 * 1024)
                    proc.status = "running"
                except psutil.NoSuchProcess:
                    proc.status = "stopped"
        except ImportError:
            pass

    def kill_process(self, account_name: str) -> bool:
        """Kill a bot process"""
        proc = self.processes.get(account_name)
        if not proc:
            return False

        try:
            import psutil
            p = psutil.Process(proc.process_id)
            p.terminate()
            p.wait(timeout=5)
            self.unregister_process(account_name)
            return True
        except Exception:
            return False

    def kill_all(self) -> int:
        """Kill all bot processes"""
        killed = 0
        for account_name in list(self.processes.keys()):
            if self.kill_process(account_name):
                killed += 1
        return killed


class BotScheduler:
    """Schedule bot launches"""

    def __init__(self, launcher: BotLauncher):
        self.launcher = launcher
        self.schedules: Dict[str, BotSchedule] = {}
        self._running = False
        self._scheduler_thread: Optional[Any] = None

    def add_schedule(self, account_name: str, start_time: datetime,
                     repeat_interval: Optional[int] = None):
        """Add a scheduled launch"""
        self.schedules[account_name] = BotSchedule(
            account_name=account_name,
            start_time=start_time,
            repeat_interval=repeat_interval
        )

    def remove_schedule(self, account_name: str):
        """Remove a scheduled launch"""
        self.schedules.pop(account_name, None)

    def enable_schedule(self, account_name: str, enabled: bool = True):
        """Enable or disable a schedule"""
        if account_name in self.schedules:
            self.schedules[account_name].enabled = enabled

    def start(self):
        """Start the scheduler"""
        import threading

        self._running = True
        self._scheduler_thread = threading.Thread(
            target=self._scheduler_loop,
            daemon=True
        )
        self._scheduler_thread.start()

    def stop(self):
        """Stop the scheduler"""
        self._running = False

    def _scheduler_loop(self):
        """Scheduler main loop"""
        import time

        while self._running:
            now = datetime.now()

            for account_name, schedule in list(self.schedules.items()):
                if not schedule.enabled:
                    continue

                should_run = False

                if schedule.last_run is None:
                    # First run
                    if now >= schedule.start_time:
                        should_run = True
                elif schedule.repeat_interval:
                    # Repeating schedule
                    elapsed = (now - schedule.last_run).total_seconds()
                    if elapsed >= schedule.repeat_interval:
                        should_run = True

                if should_run:
                    self.launcher.launch_bot(account_name)
                    schedule.last_run = now

            time.sleep(1)

    def get_next_runs(self) -> List[Tuple[str, datetime]]:
        """Get next scheduled runs"""
        next_runs = []
        now = datetime.now()

        for account_name, schedule in self.schedules.items():
            if not schedule.enabled:
                continue

            if schedule.last_run is None:
                next_run = schedule.start_time
            elif schedule.repeat_interval:
                next_run = schedule.last_run + timedelta(seconds=schedule.repeat_interval)
            else:
                continue

            if next_run > now:
                next_runs.append((account_name, next_run))

        return sorted(next_runs, key=lambda x: x[1])


class BotLauncherV2(BotLauncher):
    """Enhanced bot launcher with monitoring and scheduling"""

    def __init__(self, path_manager: Optional[PathManager] = None):
        super().__init__(path_manager)
        self.monitor = BotMonitor()
        self.scheduler = BotScheduler(self)

    def launch_bot(self, account_name: str, use_tor: bool = True) -> bool:
        """Launch a bot with monitoring"""
        # Check if already running
        if self.monitor.is_running(account_name):
            print(f"[Bot] {account_name} is already running")
            return False

        # Get executable path
        exe_path = self.path_manager.config.get_account_exe_path(account_name)

        if not exe_path.exists():
            print(f"[Bot] Error: {exe_path} not found")
            return False

        # Get port assignment
        node_number, port = self.get_node_for_account(account_name)

        print(f"[Bot] Launching {account_name} on Node {node_number}, Port {port}")

        try:
            # Launch the bot
            proc = subprocess.Popen(
                [str(exe_path)],
                cwd=str(exe_path.parent),
                creationflags=subprocess.CREATE_NEW_CONSOLE if os.name == 'nt' else 0
            )

            # Register with monitor
            self.monitor.register_process(account_name, proc.pid, port)

            return True
        except Exception as e:
            print(f"[Bot] Launch error: {e}")
            return False

    def stop_bot(self, account_name: str) -> bool:
        """Stop a running bot"""
        return self.monitor.kill_process(account_name)

    def stop_all_bots(self) -> int:
        """Stop all running bots"""
        return self.monitor.kill_all()

    def get_running_bots(self) -> List[BotProcess]:
        """Get all running bots"""
        return self.monitor.get_all_running()

    def schedule_launch(self, account_name: str, start_time: datetime,
                        repeat_hours: Optional[int] = None):
        """Schedule a bot launch"""
        repeat_seconds = repeat_hours * 3600 if repeat_hours else None
        self.scheduler.add_schedule(account_name, start_time, repeat_seconds)

    def start_scheduler(self):
        """Start the scheduler"""
        self.scheduler.start()

    def stop_scheduler(self):
        """Stop the scheduler"""
        self.scheduler.stop()

    def get_status(self) -> Dict:
        """Get comprehensive launcher status"""
        base_status = super().get_status()

        base_status.update({
            "running_bots": len(self.monitor.get_all_running()),
            "scheduled_launches": len(self.scheduler.schedules),
            "next_launches": self.scheduler.get_next_runs()[:5]
        })

        return base_status


# Import for timedelta
from datetime import timedelta
