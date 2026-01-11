"""
Svony Studio - Protocol Analyzer
Evony protocol analysis and capture tool for AMF3 traffic.

Phase 4 Implementation - Network & Protocol Tools

Features:
- AMF3 message decoding/encoding
- Traffic capture (proxy mode)
- Message replay
- Protocol documentation generation
- Command handler mapping
- Game state extraction
"""

import socket
import ssl
import threading
import json
import logging
from io import BytesIO
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any, Optional, Callable, Tuple
from dataclasses import dataclass, field
from enum import Enum
from queue import Queue

logger = logging.getLogger(__name__)

# Try to import PyAMF for AMF3 support
try:
    import pyamf
    from pyamf import remoting
    HAS_PYAMF = True
except ImportError:
    HAS_PYAMF = False
    logger.warning("PyAMF not available - AMF encoding/decoding disabled")


class MessageDirection(Enum):
    """Protocol message direction"""
    CLIENT_TO_SERVER = "client_to_server"
    SERVER_TO_CLIENT = "server_to_client"


class MessageType(Enum):
    """Known Evony message types"""
    LOGIN = "login"
    LOGIN_RESPONSE = "login_response"
    COMMAND = "command"
    RESPONSE = "response"
    EVENT = "event"
    HEARTBEAT = "heartbeat"
    UNKNOWN = "unknown"


@dataclass
class ProtocolMessage:
    """Represents a captured protocol message."""
    timestamp: datetime
    direction: MessageDirection
    raw_data: bytes
    decoded_data: Any = None
    message_type: MessageType = MessageType.UNKNOWN
    command_id: Optional[int] = None
    sequence_id: Optional[int] = None
    size: int = 0
    error: Optional[str] = None

    def __post_init__(self):
        self.size = len(self.raw_data) if self.raw_data else 0


@dataclass
class CaptureSession:
    """Represents a capture session"""
    id: str
    start_time: datetime
    end_time: Optional[datetime] = None
    messages: List[ProtocolMessage] = field(default_factory=list)
    server_host: str = ""
    server_port: int = 0
    client_address: str = ""
    total_bytes: int = 0
    is_active: bool = True


@dataclass
class CommandHandler:
    """Represents a known command handler"""
    command_id: int
    name: str
    direction: MessageDirection
    description: str = ""
    parameters: List[Tuple[str, str]] = field(default_factory=list)
    response_type: Optional[str] = None


class ProtocolAnalyzer:
    """
    Evony protocol analysis and capture tool.

    Features:
    - AMF3 message decoding/encoding
    - Traffic capture (proxy mode)
    - Message replay
    - Protocol documentation generation
    """

    # Known Evony command IDs (partial list - expand based on RE)
    KNOWN_COMMANDS = {
        0x01: CommandHandler(0x01, "LOGIN", MessageDirection.CLIENT_TO_SERVER,
                            "Login request"),
        0x02: CommandHandler(0x02, "LOGIN_RESP", MessageDirection.SERVER_TO_CLIENT,
                            "Login response"),
        0x10: CommandHandler(0x10, "GET_CITY", MessageDirection.CLIENT_TO_SERVER,
                            "Request city data"),
        0x11: CommandHandler(0x11, "CITY_DATA", MessageDirection.SERVER_TO_CLIENT,
                            "City data response"),
        0x20: CommandHandler(0x20, "BUILD", MessageDirection.CLIENT_TO_SERVER,
                            "Build structure"),
        0x30: CommandHandler(0x30, "TRAIN", MessageDirection.CLIENT_TO_SERVER,
                            "Train troops"),
        0x40: CommandHandler(0x40, "MARCH", MessageDirection.CLIENT_TO_SERVER,
                            "Send march"),
    }

    def __init__(self):
        """Initialize protocol analyzer."""
        self.captured_messages: List[ProtocolMessage] = []
        self.sessions: Dict[str, CaptureSession] = {}
        self.message_handlers: Dict[int, Callable] = {}
        self._proxy_running = False
        self._proxy_thread: Optional[threading.Thread] = None
        self._message_queue: Queue = Queue()
        self._active_session: Optional[CaptureSession] = None

    @property
    def is_capturing(self) -> bool:
        """Check if capture is active."""
        return self._proxy_running

    # ========== AMF ENCODING/DECODING ==========

    def decode_amf(self, data: bytes, version: int = 3) -> Any:
        """
        Decode AMF data to Python objects.

        Args:
            data: Raw AMF bytes
            version: AMF version (0 or 3)

        Returns:
            Decoded Python object
        """
        if not HAS_PYAMF:
            raise ImportError("PyAMF required for AMF decoding")

        try:
            encoding = pyamf.AMF3 if version == 3 else pyamf.AMF0
            stream = BytesIO(data)
            decoder = pyamf.get_decoder(encoding, stream)
            return decoder.readElement()
        except Exception as e:
            logger.error(f"AMF decode failed: {e}")
            raise

    def encode_amf(self, data: Any, version: int = 3) -> bytes:
        """
        Encode Python objects to AMF format.

        Args:
            data: Python object to encode
            version: AMF version (0 or 3)

        Returns:
            Encoded AMF bytes
        """
        if not HAS_PYAMF:
            raise ImportError("PyAMF required for AMF encoding")

        try:
            encoding = pyamf.AMF3 if version == 3 else pyamf.AMF0
            stream = BytesIO()
            encoder = pyamf.get_encoder(encoding, stream)
            encoder.writeElement(data)
            return stream.getvalue()
        except Exception as e:
            logger.error(f"AMF encode failed: {e}")
            raise

    # ========== PROXY CAPTURE ==========

    def start_proxy(self, listen_port: int, target_host: str,
                    target_port: int, use_ssl: bool = True) -> bool:
        """
        Start transparent proxy for traffic capture.

        Args:
            listen_port: Local port to listen on
            target_host: Evony server hostname
            target_port: Evony server port
            use_ssl: Whether to use SSL/TLS

        Returns:
            True if proxy started successfully
        """
        if self._proxy_running:
            logger.warning("Proxy already running")
            return False

        self._proxy_running = True
        session_id = f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        self._active_session = CaptureSession(
            id=session_id,
            start_time=datetime.now(),
            server_host=target_host,
            server_port=target_port,
        )
        self.sessions[session_id] = self._active_session

        self._proxy_thread = threading.Thread(
            target=self._run_proxy,
            args=(listen_port, target_host, target_port, use_ssl),
            daemon=True
        )
        self._proxy_thread.start()

        logger.info(f"Proxy started on port {listen_port} -> {target_host}:{target_port}")
        return True

    def stop_proxy(self) -> bool:
        """Stop the proxy server."""
        if not self._proxy_running:
            return False

        self._proxy_running = False

        if self._active_session:
            self._active_session.end_time = datetime.now()
            self._active_session.is_active = False

        logger.info("Proxy stopped")
        return True

    def _run_proxy(self, listen_port: int, target_host: str,
                   target_port: int, use_ssl: bool):
        """Proxy server main loop."""
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

        try:
            server.bind(('127.0.0.1', listen_port))
            server.listen(5)
            server.settimeout(1.0)

            while self._proxy_running:
                try:
                    client_sock, addr = server.accept()
                    if self._active_session:
                        self._active_session.client_address = f"{addr[0]}:{addr[1]}"

                    threading.Thread(
                        target=self._handle_connection,
                        args=(client_sock, target_host, target_port, use_ssl),
                        daemon=True
                    ).start()
                except socket.timeout:
                    continue
                except Exception as e:
                    if self._proxy_running:
                        logger.error(f"Proxy accept error: {e}")
        finally:
            server.close()

    def _handle_connection(self, client_sock: socket.socket,
                           target_host: str, target_port: int,
                           use_ssl: bool):
        """Handle a single proxied connection."""
        target_sock = None

        try:
            # Connect to target
            target_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            target_sock.settimeout(30.0)

            if use_ssl:
                context = ssl.create_default_context()
                context.check_hostname = False
                context.verify_mode = ssl.CERT_NONE
                target_sock = context.wrap_socket(target_sock,
                                                  server_hostname=target_host)

            target_sock.connect((target_host, target_port))

            # Start bidirectional forwarding
            client_to_server = threading.Thread(
                target=self._forward_data,
                args=(client_sock, target_sock, MessageDirection.CLIENT_TO_SERVER),
                daemon=True
            )
            server_to_client = threading.Thread(
                target=self._forward_data,
                args=(target_sock, client_sock, MessageDirection.SERVER_TO_CLIENT),
                daemon=True
            )

            client_to_server.start()
            server_to_client.start()

            client_to_server.join()
            server_to_client.join()

        except Exception as e:
            logger.error(f"Connection handling error: {e}")
        finally:
            if target_sock:
                target_sock.close()
            client_sock.close()

    def _forward_data(self, source: socket.socket, dest: socket.socket,
                      direction: MessageDirection):
        """Forward data between sockets with capture."""
        try:
            while self._proxy_running:
                data = source.recv(8192)
                if not data:
                    break

                # Capture the message
                self._capture_message(data, direction)

                # Forward to destination
                dest.sendall(data)
        except Exception as e:
            logger.debug(f"Forward ended: {e}")

    def _capture_message(self, data: bytes, direction: MessageDirection):
        """Capture and analyze a message."""
        message = ProtocolMessage(
            timestamp=datetime.now(),
            direction=direction,
            raw_data=data,
        )

        # Try to decode
        try:
            message.decoded_data = self.decode_amf(data)
            message.message_type = self._identify_message_type(message.decoded_data)
            message.command_id = self._extract_command_id(message.decoded_data)
        except Exception as e:
            message.error = str(e)

        # Store
        self.captured_messages.append(message)
        if self._active_session:
            self._active_session.messages.append(message)
            self._active_session.total_bytes += len(data)

        # Notify handlers
        if message.command_id in self.message_handlers:
            try:
                self.message_handlers[message.command_id](message)
            except Exception as e:
                logger.error(f"Handler error: {e}")

    def _identify_message_type(self, decoded: Any) -> MessageType:
        """Identify message type from decoded data."""
        if not decoded:
            return MessageType.UNKNOWN

        if isinstance(decoded, dict):
            if "login" in str(decoded).lower():
                return MessageType.LOGIN
            if "response" in str(decoded).lower():
                return MessageType.RESPONSE
            if "event" in str(decoded).lower():
                return MessageType.EVENT

        return MessageType.COMMAND

    def _extract_command_id(self, decoded: Any) -> Optional[int]:
        """Extract command ID from decoded message."""
        if isinstance(decoded, dict):
            for key in ["cmd", "command", "commandId", "id"]:
                if key in decoded:
                    try:
                        return int(decoded[key])
                    except (ValueError, TypeError):
                        pass
        return None

    # ========== MESSAGE REPLAY ==========

    def replay_message(self, message: ProtocolMessage,
                       target_host: str, target_port: int,
                       use_ssl: bool = True) -> Optional[bytes]:
        """
        Replay a captured message to the server.

        Args:
            message: Message to replay
            target_host: Server hostname
            target_port: Server port
            use_ssl: Whether to use SSL

        Returns:
            Server response bytes or None
        """
        sock = None
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(30.0)

            if use_ssl:
                context = ssl.create_default_context()
                context.check_hostname = False
                context.verify_mode = ssl.CERT_NONE
                sock = context.wrap_socket(sock, server_hostname=target_host)

            sock.connect((target_host, target_port))
            sock.sendall(message.raw_data)

            response = sock.recv(8192)
            logger.info(f"Replay response: {len(response)} bytes")
            return response

        except Exception as e:
            logger.error(f"Replay failed: {e}")
            return None
        finally:
            if sock:
                sock.close()

    # ========== SESSION MANAGEMENT ==========

    def save_session(self, session_id: str, output_path: str) -> bool:
        """Save capture session to file."""
        if session_id not in self.sessions:
            logger.error(f"Session not found: {session_id}")
            return False

        session = self.sessions[session_id]
        output_path = Path(output_path)

        data = {
            "id": session.id,
            "start_time": session.start_time.isoformat(),
            "end_time": session.end_time.isoformat() if session.end_time else None,
            "server": f"{session.server_host}:{session.server_port}",
            "client": session.client_address,
            "total_bytes": session.total_bytes,
            "message_count": len(session.messages),
            "messages": [
                {
                    "timestamp": m.timestamp.isoformat(),
                    "direction": m.direction.value,
                    "size": m.size,
                    "type": m.message_type.value,
                    "command_id": m.command_id,
                    "raw_hex": m.raw_data.hex() if m.raw_data else None,
                    "decoded": str(m.decoded_data) if m.decoded_data else None,
                    "error": m.error,
                }
                for m in session.messages
            ],
        }

        output_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        logger.info(f"Session saved to {output_path}")
        return True

    def load_session(self, input_path: str) -> Optional[CaptureSession]:
        """Load capture session from file."""
        input_path = Path(input_path)

        if not input_path.exists():
            logger.error(f"Session file not found: {input_path}")
            return None

        try:
            data = json.loads(input_path.read_text(encoding="utf-8"))

            session = CaptureSession(
                id=data["id"],
                start_time=datetime.fromisoformat(data["start_time"]),
                end_time=datetime.fromisoformat(data["end_time"]) if data.get("end_time") else None,
                server_host=data.get("server", "").split(":")[0],
                server_port=int(data.get("server", ":0").split(":")[1]),
                client_address=data.get("client", ""),
                total_bytes=data.get("total_bytes", 0),
                is_active=False,
            )

            for msg_data in data.get("messages", []):
                session.messages.append(ProtocolMessage(
                    timestamp=datetime.fromisoformat(msg_data["timestamp"]),
                    direction=MessageDirection(msg_data["direction"]),
                    raw_data=bytes.fromhex(msg_data["raw_hex"]) if msg_data.get("raw_hex") else b"",
                    message_type=MessageType(msg_data.get("type", "unknown")),
                    command_id=msg_data.get("command_id"),
                    error=msg_data.get("error"),
                ))

            self.sessions[session.id] = session
            logger.info(f"Loaded session {session.id} with {len(session.messages)} messages")
            return session

        except Exception as e:
            logger.error(f"Failed to load session: {e}")
            return None

    # ========== PROTOCOL DOCUMENTATION ==========

    def generate_protocol_docs(self, output_path: str) -> bool:
        """
        Generate protocol documentation from captured messages.

        Creates markdown documentation of observed protocol.
        """
        output_path = Path(output_path)

        # Analyze captured messages
        command_stats: Dict[int, Dict[str, Any]] = {}

        for msg in self.captured_messages:
            if msg.command_id is not None:
                if msg.command_id not in command_stats:
                    command_stats[msg.command_id] = {
                        "count": 0,
                        "directions": set(),
                        "examples": [],
                    }
                command_stats[msg.command_id]["count"] += 1
                command_stats[msg.command_id]["directions"].add(msg.direction.value)
                if len(command_stats[msg.command_id]["examples"]) < 3:
                    command_stats[msg.command_id]["examples"].append(msg.decoded_data)

        # Generate markdown
        lines = [
            "# Evony Protocol Documentation",
            "",
            f"Generated: {datetime.now().isoformat()}",
            f"Total messages analyzed: {len(self.captured_messages)}",
            "",
            "## Known Commands",
            "",
        ]

        for cmd_id, handler in self.KNOWN_COMMANDS.items():
            lines.append(f"### 0x{cmd_id:02X} - {handler.name}")
            lines.append(f"- Direction: {handler.direction.value}")
            lines.append(f"- Description: {handler.description}")
            lines.append("")

        lines.append("## Observed Commands")
        lines.append("")

        for cmd_id, stats in sorted(command_stats.items()):
            known = self.KNOWN_COMMANDS.get(cmd_id)
            name = known.name if known else "UNKNOWN"
            lines.append(f"### 0x{cmd_id:02X} - {name}")
            lines.append(f"- Occurrences: {stats['count']}")
            lines.append(f"- Directions: {', '.join(stats['directions'])}")
            lines.append("")

        output_path.write_text("\n".join(lines), encoding="utf-8")
        logger.info(f"Protocol docs generated: {output_path}")
        return True

    def register_handler(self, command_id: int, handler: Callable) -> None:
        """Register a handler for a specific command ID."""
        self.message_handlers[command_id] = handler
        logger.debug(f"Registered handler for command 0x{command_id:02X}")

