"""
Svony Studio - Connection Logger
Log and analyze network connections with detailed statistics
"""
import time
import json
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from collections import defaultdict
import threading


class LogLevel(Enum):
    """Log levels"""
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass
class LogEntry:
    """Single log entry"""
    timestamp: datetime
    level: LogLevel
    category: str
    message: str
    source_ip: str = ""
    dest_ip: str = ""
    source_port: int = 0
    dest_port: int = 0
    data_size: int = 0
    extra: Dict = field(default_factory=dict)
    
    def to_dict(self) -> Dict:
        return {
            "timestamp": self.timestamp.isoformat(),
            "level": self.level.value,
            "category": self.category,
            "message": self.message,
            "source": f"{self.source_ip}:{self.source_port}" if self.source_ip else "",
            "dest": f"{self.dest_ip}:{self.dest_port}" if self.dest_ip else "",
            "size": self.data_size,
            "extra": self.extra
        }
    
    def to_line(self) -> str:
        """Format as log line"""
        ts = self.timestamp.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        level = self.level.value.upper().ljust(8)
        src = f"{self.source_ip}:{self.source_port}" if self.source_ip else "-"
        dst = f"{self.dest_ip}:{self.dest_port}" if self.dest_ip else "-"
        return f"[{ts}] {level} [{self.category}] {src} -> {dst} | {self.message}"


@dataclass
class ConnectionStats:
    """Connection statistics"""
    total_connections: int = 0
    active_connections: int = 0
    bytes_sent: int = 0
    bytes_received: int = 0
    packets_sent: int = 0
    packets_received: int = 0
    errors: int = 0
    avg_latency_ms: float = 0.0
    
    def to_dict(self) -> Dict:
        return {
            "connections": {
                "total": self.total_connections,
                "active": self.active_connections
            },
            "bytes": {
                "sent": self.bytes_sent,
                "received": self.bytes_received,
                "total": self.bytes_sent + self.bytes_received
            },
            "packets": {
                "sent": self.packets_sent,
                "received": self.packets_received
            },
            "errors": self.errors,
            "avg_latency_ms": round(self.avg_latency_ms, 2)
        }


class ConnectionLogger:
    """
    Comprehensive connection logging with statistics and analysis.
    Tracks all network activity for debugging and analysis.
    """
    
    MAX_LOG_SIZE = 10000
    
    def __init__(self, 
                 on_log: Optional[Callable[[LogEntry], None]] = None,
                 log_to_file: str = None):
        self.on_log = on_log
        self.log_file = log_to_file
        
        self.entries: List[LogEntry] = []
        self.stats = ConnectionStats()
        self.host_stats: Dict[str, ConnectionStats] = defaultdict(ConnectionStats)
        self.command_stats: Dict[str, int] = defaultdict(int)
        
        self._lock = threading.Lock()
        self._start_time = datetime.now()
        
        # File handle
        self._file_handle = None
        if log_to_file:
            self._file_handle = open(log_to_file, 'a', encoding='utf-8')
    
    def log(self, level: LogLevel, category: str, message: str,
            source_ip: str = "", dest_ip: str = "",
            source_port: int = 0, dest_port: int = 0,
            data_size: int = 0, **extra) -> LogEntry:
        """
        Log a connection event.
        
        Args:
            level: Log level
            category: Event category (connect, disconnect, send, receive, error)
            message: Log message
            source_ip: Source IP address
            dest_ip: Destination IP address
            source_port: Source port
            dest_port: Destination port
            data_size: Size of data in bytes
            **extra: Additional data
        
        Returns:
            LogEntry
        """
        entry = LogEntry(
            timestamp=datetime.now(),
            level=level,
            category=category,
            message=message,
            source_ip=source_ip,
            dest_ip=dest_ip,
            source_port=source_port,
            dest_port=dest_port,
            data_size=data_size,
            extra=extra
        )
        
        with self._lock:
            # Add to log
            self.entries.append(entry)
            
            # Trim if too large
            if len(self.entries) > self.MAX_LOG_SIZE:
                self.entries = self.entries[-self.MAX_LOG_SIZE:]
            
            # Update stats
            self._update_stats(entry)
            
            # Write to file
            if self._file_handle:
                self._file_handle.write(entry.to_line() + "\n")
                self._file_handle.flush()
        
        # Callback
        if self.on_log:
            self.on_log(entry)
        
        return entry
    
    def _update_stats(self, entry: LogEntry):
        """Update statistics from log entry"""
        # Overall stats
        if entry.category == "connect":
            self.stats.total_connections += 1
            self.stats.active_connections += 1
        elif entry.category == "disconnect":
            self.stats.active_connections = max(0, self.stats.active_connections - 1)
        elif entry.category == "send":
            self.stats.bytes_sent += entry.data_size
            self.stats.packets_sent += 1
        elif entry.category == "receive":
            self.stats.bytes_received += entry.data_size
            self.stats.packets_received += 1
        elif entry.category == "error":
            self.stats.errors += 1
        
        # Host stats
        if entry.dest_ip:
            host_key = entry.dest_ip
            host = self.host_stats[host_key]
            
            if entry.category == "connect":
                host.total_connections += 1
                host.active_connections += 1
            elif entry.category == "disconnect":
                host.active_connections = max(0, host.active_connections - 1)
            elif entry.category == "send":
                host.bytes_sent += entry.data_size
                host.packets_sent += 1
            elif entry.category == "receive":
                host.bytes_received += entry.data_size
                host.packets_received += 1
        
        # Command stats
        if "command" in entry.extra:
            self.command_stats[entry.extra["command"]] += 1
    
    # Convenience methods
    def log_connect(self, host: str, port: int, **extra):
        """Log connection"""
        return self.log(
            LogLevel.INFO, "connect",
            f"Connected to {host}:{port}",
            dest_ip=host, dest_port=port, **extra
        )
    
    def log_disconnect(self, host: str, port: int, reason: str = "", **extra):
        """Log disconnection"""
        msg = f"Disconnected from {host}:{port}"
        if reason:
            msg += f" ({reason})"
        return self.log(
            LogLevel.INFO, "disconnect",
            msg, dest_ip=host, dest_port=port, **extra
        )
    
    def log_send(self, host: str, port: int, data_size: int, 
                 command: str = "", **extra):
        """Log sent data"""
        msg = f"Sent {data_size} bytes"
        if command:
            msg += f" [{command}]"
            extra["command"] = command
        return self.log(
            LogLevel.DEBUG, "send",
            msg, dest_ip=host, dest_port=port,
            data_size=data_size, **extra
        )
    
    def log_receive(self, host: str, port: int, data_size: int,
                    command: str = "", **extra):
        """Log received data"""
        msg = f"Received {data_size} bytes"
        if command:
            msg += f" [{command}]"
            extra["command"] = command
        return self.log(
            LogLevel.DEBUG, "receive",
            msg, source_ip=host, source_port=port,
            data_size=data_size, **extra
        )
    
    def log_error(self, message: str, host: str = "", port: int = 0, **extra):
        """Log error"""
        return self.log(
            LogLevel.ERROR, "error",
            message, dest_ip=host, dest_port=port, **extra
        )
    
    def log_latency(self, host: str, latency_ms: float):
        """Log latency measurement"""
        # Update average
        if self.stats.avg_latency_ms == 0:
            self.stats.avg_latency_ms = latency_ms
        else:
            self.stats.avg_latency_ms = (self.stats.avg_latency_ms + latency_ms) / 2
        
        return self.log(
            LogLevel.DEBUG, "latency",
            f"Latency: {latency_ms:.2f}ms",
            dest_ip=host, latency=latency_ms
        )
    
    # Query methods
    def get_entries(self, level: LogLevel = None, category: str = None,
                    since: datetime = None, limit: int = 100) -> List[LogEntry]:
        """Get log entries with filters"""
        with self._lock:
            entries = self.entries.copy()
        
        if level:
            entries = [e for e in entries if e.level == level]
        
        if category:
            entries = [e for e in entries if e.category == category]
        
        if since:
            entries = [e for e in entries if e.timestamp >= since]
        
        return entries[-limit:]
    
    def get_errors(self, limit: int = 50) -> List[LogEntry]:
        """Get error entries"""
        return self.get_entries(level=LogLevel.ERROR, limit=limit)
    
    def get_stats(self) -> Dict:
        """Get connection statistics"""
        uptime = (datetime.now() - self._start_time).total_seconds()
        
        return {
            "uptime_seconds": int(uptime),
            "overall": self.stats.to_dict(),
            "by_host": {h: s.to_dict() for h, s in self.host_stats.items()},
            "by_command": dict(self.command_stats),
            "log_size": len(self.entries)
        }
    
    def get_bandwidth(self) -> Dict:
        """Get bandwidth statistics"""
        uptime = max(1, (datetime.now() - self._start_time).total_seconds())
        
        return {
            "bytes_per_second": {
                "sent": self.stats.bytes_sent / uptime,
                "received": self.stats.bytes_received / uptime,
                "total": (self.stats.bytes_sent + self.stats.bytes_received) / uptime
            },
            "packets_per_second": {
                "sent": self.stats.packets_sent / uptime,
                "received": self.stats.packets_received / uptime
            }
        }
    
    def get_top_commands(self, limit: int = 10) -> List[tuple]:
        """Get most frequent commands"""
        sorted_commands = sorted(
            self.command_stats.items(),
            key=lambda x: x[1],
            reverse=True
        )
        return sorted_commands[:limit]
    
    def get_top_hosts(self, limit: int = 10) -> List[tuple]:
        """Get hosts with most traffic"""
        host_traffic = [
            (host, stats.bytes_sent + stats.bytes_received)
            for host, stats in self.host_stats.items()
        ]
        return sorted(host_traffic, key=lambda x: x[1], reverse=True)[:limit]
    
    # Export methods
    def export_log(self, filepath: str, format: str = "json"):
        """Export log to file"""
        with self._lock:
            entries = self.entries.copy()
        
        if format == "json":
            data = {
                "exported_at": datetime.now().isoformat(),
                "stats": self.get_stats(),
                "entries": [e.to_dict() for e in entries]
            }
            with open(filepath, 'w') as f:
                json.dump(data, f, indent=2)
        
        elif format == "txt":
            with open(filepath, 'w') as f:
                for entry in entries:
                    f.write(entry.to_line() + "\n")
        
        elif format == "csv":
            with open(filepath, 'w') as f:
                f.write("timestamp,level,category,source,dest,size,message\n")
                for entry in entries:
                    src = f"{entry.source_ip}:{entry.source_port}" if entry.source_ip else ""
                    dst = f"{entry.dest_ip}:{entry.dest_port}" if entry.dest_ip else ""
                    f.write(f"{entry.timestamp},{entry.level.value},{entry.category},{src},{dst},{entry.data_size},{entry.message}\n")
    
    def clear(self):
        """Clear log entries"""
        with self._lock:
            self.entries.clear()
    
    def reset_stats(self):
        """Reset statistics"""
        with self._lock:
            self.stats = ConnectionStats()
            self.host_stats.clear()
            self.command_stats.clear()
            self._start_time = datetime.now()
    
    def close(self):
        """Close logger and file handle"""
        if self._file_handle:
            self._file_handle.close()
            self._file_handle = None
