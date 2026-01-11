"""
Svony Studio - Tor Manager
Tor network integration for anonymous bot operations.

Phase 5 Implementation - Bot Infrastructure

Features:
- Tor process management
- Circuit rotation
- SOCKS5 proxy configuration
- Identity management
- Connection health monitoring
"""

import os
import socket
import subprocess
import time
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum
from threading import Thread, Event

logger = logging.getLogger(__name__)

# Try to import stem for Tor control
try:
    from stem import Signal
    from stem.control import Controller
    HAS_STEM = True
except ImportError:
    HAS_STEM = False
    logger.warning("Stem not available - Tor control features disabled")


class TorStatus(Enum):
    """Tor connection status"""
    STOPPED = "stopped"
    STARTING = "starting"
    CONNECTED = "connected"
    CIRCUIT_BUILDING = "circuit_building"
    READY = "ready"
    ERROR = "error"


@dataclass
class TorCircuit:
    """Represents a Tor circuit"""
    id: str
    status: str
    path: List[str] = field(default_factory=list)
    purpose: str = ""
    created_at: float = 0.0


@dataclass
class TorIdentity:
    """Represents a Tor identity/exit node"""
    exit_ip: str
    exit_country: str = ""
    fingerprint: str = ""
    bandwidth: int = 0
    created_at: float = 0.0


@dataclass
class TorConfig:
    """Tor configuration"""
    socks_port: int = 9050
    control_port: int = 9051
    control_password: str = ""
    data_dir: str = ""
    tor_path: str = ""
    extra_config: Dict[str, str] = field(default_factory=dict)


class TorManager:
    """
    Tor network manager for anonymous bot operations.

    Features:
    - Tor process lifecycle management
    - Circuit rotation for IP changes
    - SOCKS5 proxy configuration
    - Identity/exit node management
    - Connection health monitoring
    """

    SEARCH_PATHS = [
        Path("tools/tor"),
        Path(r"C:\Tor\tor.exe"),
        Path(r"C:\Program Files\Tor Browser\Browser\TorBrowser\Tor\tor.exe"),
        Path(r"D:\Tor\tor.exe"),
        Path("/usr/bin/tor"),
        Path("/usr/local/bin/tor"),
        Path("/opt/tor/bin/tor"),
    ]

    def __init__(self, config: Optional[TorConfig] = None):
        """Initialize Tor manager.

        Args:
            config: Tor configuration (uses defaults if None)
        """
        self.config = config or TorConfig()
        self._tor_process: Optional[subprocess.Popen] = None
        self._controller: Optional[Any] = None
        self._status = TorStatus.STOPPED
        self._current_identity: Optional[TorIdentity] = None
        self._circuits: Dict[str, TorCircuit] = {}
        self._monitor_thread: Optional[Thread] = None
        self._stop_event = Event()

        # Find Tor binary
        if not self.config.tor_path:
            self.config.tor_path = str(self._find_tor())

    @property
    def status(self) -> TorStatus:
        """Get current Tor status."""
        return self._status

    @property
    def is_ready(self) -> bool:
        """Check if Tor is ready for use."""
        return self._status == TorStatus.READY

    @property
    def socks_proxy(self) -> str:
        """Get SOCKS5 proxy address."""
        return f"socks5://127.0.0.1:{self.config.socks_port}"

    @property
    def current_ip(self) -> Optional[str]:
        """Get current exit IP."""
        return self._current_identity.exit_ip if self._current_identity else None

    def _find_tor(self) -> Optional[Path]:
        """Auto-detect Tor installation."""
        for path in self.SEARCH_PATHS:
            if path.exists():
                return path
        return None

    # ========== PROCESS MANAGEMENT ==========

    def start(self, wait_for_ready: bool = True, timeout: int = 60) -> bool:
        """
        Start Tor process.

        Args:
            wait_for_ready: Wait for Tor to be ready
            timeout: Timeout in seconds

        Returns:
            True if started successfully
        """
        if self._tor_process and self._tor_process.poll() is None:
            logger.warning("Tor already running")
            return True

        if not self.config.tor_path:
            logger.error("Tor binary not found")
            self._status = TorStatus.ERROR
            return False

        self._status = TorStatus.STARTING
        logger.info("Starting Tor...")

        try:
            # Build command
            cmd = [self.config.tor_path]
            cmd.extend(["--SocksPort", str(self.config.socks_port)])
            cmd.extend(["--ControlPort", str(self.config.control_port)])

            if self.config.data_dir:
                cmd.extend(["--DataDirectory", self.config.data_dir])

            if self.config.control_password:
                cmd.extend(["--HashedControlPassword",
                           self._hash_password(self.config.control_password)])

            for key, value in self.config.extra_config.items():
                cmd.extend([f"--{key}", value])

            # Start process
            self._tor_process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
            )

            if wait_for_ready:
                return self._wait_for_ready(timeout)

            return True

        except Exception as e:
            logger.error(f"Failed to start Tor: {e}")
            self._status = TorStatus.ERROR
            return False

    def _wait_for_ready(self, timeout: int) -> bool:
        """Wait for Tor to be ready."""
        start_time = time.time()

        while time.time() - start_time < timeout:
            if self._check_socks_port():
                self._status = TorStatus.READY
                self._connect_controller()
                self._update_identity()
                logger.info(f"Tor ready. Exit IP: {self.current_ip}")
                return True
            time.sleep(1)

        logger.error("Tor startup timeout")
        self._status = TorStatus.ERROR
        return False

    def _check_socks_port(self) -> bool:
        """Check if SOCKS port is accepting connections."""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(1)
            result = sock.connect_ex(('127.0.0.1', self.config.socks_port))
            sock.close()
            return result == 0
        except Exception:
            return False

    def stop(self) -> bool:
        """Stop Tor process."""
        if not self._tor_process:
            return True

        logger.info("Stopping Tor...")
        self._stop_event.set()

        try:
            self._tor_process.terminate()
            self._tor_process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self._tor_process.kill()

        self._tor_process = None
        self._controller = None
        self._status = TorStatus.STOPPED
        self._current_identity = None

        logger.info("Tor stopped")
        return True

    def restart(self) -> bool:
        """Restart Tor process."""
        self.stop()
        time.sleep(2)
        return self.start()

    # ========== CONTROLLER ==========

    def _connect_controller(self) -> bool:
        """Connect to Tor control port."""
        if not HAS_STEM:
            logger.warning("Stem not available for control connection")
            return False

        try:
            self._controller = Controller.from_port(
                port=self.config.control_port
            )
            if self.config.control_password:
                self._controller.authenticate(password=self.config.control_password)
            else:
                self._controller.authenticate()

            logger.info("Connected to Tor control port")
            return True

        except Exception as e:
            logger.error(f"Control connection failed: {e}")
            return False

    def _hash_password(self, password: str) -> str:
        """Hash password for Tor config."""
        # Simple implementation - in production use tor --hash-password
        import hashlib
        return hashlib.sha256(password.encode()).hexdigest()[:32]

    # ========== CIRCUIT MANAGEMENT ==========

    def rotate_circuit(self) -> bool:
        """
        Request new Tor circuit (new IP).

        Returns:
            True if rotation successful
        """
        if not self._controller:
            logger.warning("No control connection for circuit rotation")
            return self._rotate_via_restart()

        try:
            self._controller.signal(Signal.NEWNYM)
            time.sleep(5)  # Wait for new circuit
            self._update_identity()
            logger.info(f"Circuit rotated. New IP: {self.current_ip}")
            return True

        except Exception as e:
            logger.error(f"Circuit rotation failed: {e}")
            return False

    def _rotate_via_restart(self) -> bool:
        """Rotate by restarting Tor (fallback)."""
        logger.info("Rotating via restart...")
        return self.restart()

    def get_circuits(self) -> List[TorCircuit]:
        """Get list of current circuits."""
        if not self._controller:
            return []

        circuits = []
        try:
            for circ in self._controller.get_circuits():
                circuits.append(TorCircuit(
                    id=circ.id,
                    status=circ.status,
                    path=[r[0] for r in circ.path],
                    purpose=circ.purpose,
                ))
        except Exception as e:
            logger.error(f"Failed to get circuits: {e}")

        return circuits

    # ========== IDENTITY MANAGEMENT ==========

    def _update_identity(self) -> None:
        """Update current identity information."""
        exit_ip = self._get_exit_ip()

        if exit_ip:
            self._current_identity = TorIdentity(
                exit_ip=exit_ip,
                created_at=time.time(),
            )

    def _get_exit_ip(self) -> Optional[str]:
        """Get current exit IP via check service."""
        try:
            import urllib.request

            proxy_handler = urllib.request.ProxyHandler({
                'http': f'socks5h://127.0.0.1:{self.config.socks_port}',
                'https': f'socks5h://127.0.0.1:{self.config.socks_port}',
            })
            opener = urllib.request.build_opener(proxy_handler)

            response = opener.open('https://check.torproject.org/api/ip', timeout=10)
            import json
            data = json.loads(response.read().decode())
            return data.get('IP')

        except Exception as e:
            logger.debug(f"IP check failed: {e}")
            return None

    def get_identity(self) -> Optional[TorIdentity]:
        """Get current identity."""
        return self._current_identity

    # ========== HEALTH MONITORING ==========

    def start_monitoring(self, interval: int = 30) -> None:
        """Start background health monitoring."""
        if self._monitor_thread and self._monitor_thread.is_alive():
            return

        self._stop_event.clear()
        self._monitor_thread = Thread(
            target=self._monitor_loop,
            args=(interval,),
            daemon=True
        )
        self._monitor_thread.start()
        logger.info("Started Tor health monitoring")

    def _monitor_loop(self, interval: int) -> None:
        """Health monitoring loop."""
        while not self._stop_event.wait(interval):
            if not self._check_socks_port():
                logger.warning("Tor connection lost, attempting restart")
                self._status = TorStatus.ERROR
                self.restart()

    def get_health(self) -> Dict[str, Any]:
        """Get Tor health status."""
        return {
            "status": self._status.value,
            "socks_port_open": self._check_socks_port(),
            "exit_ip": self.current_ip,
            "circuits": len(self.get_circuits()),
            "process_running": self._tor_process is not None and
                              self._tor_process.poll() is None,
        }

