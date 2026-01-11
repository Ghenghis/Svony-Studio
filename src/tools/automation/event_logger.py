"""
Svony Studio - Event Logger
Log and analyze game events for debugging and automation
"""
from typing import Dict, List, Optional, Callable
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import json
from pathlib import Path


class EventType(Enum):
    """Event categories"""
    COMMAND = "command"
    RESPONSE = "response"
    ERROR = "error"
    MARCH = "march"
    BUILD = "build"
    TRAIN = "train"
    RESOURCE = "resource"
    CHAT = "chat"
    ATTACK = "attack"
    SCOUT = "scout"
    SYSTEM = "system"


class EventLevel(Enum):
    """Event severity levels"""
    DEBUG = 0
    INFO = 1
    WARNING = 2
    ERROR = 3
    CRITICAL = 4


@dataclass
class GameEvent:
    """Single game event"""
    id: int
    timestamp: datetime
    event_type: EventType
    level: EventLevel
    message: str
    data: Dict = field(default_factory=dict)
    city_id: str = ""
    
    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "time": self.timestamp.isoformat(),
            "type": self.event_type.value,
            "level": self.level.name,
            "message": self.message,
            "city": self.city_id,
            "data": self.data
        }
    
    def to_line(self) -> str:
        ts = self.timestamp.strftime("%H:%M:%S")
        return f"[{ts}] [{self.level.name}] [{self.event_type.value}] {self.message}"


class EventLogger:
    """
    Log and analyze game events.
    Provides filtering, searching, and export capabilities.
    """
    
    MAX_EVENTS = 10000
    
    def __init__(self, 
                 on_event: Optional[Callable[[GameEvent], None]] = None,
                 log_file: str = None):
        self.on_event = on_event
        self.log_file = log_file
        
        self.events: List[GameEvent] = []
        self.event_counter = 0
        self.min_level = EventLevel.DEBUG
        
        # Statistics
        self.stats: Dict[str, int] = {}
        for et in EventType:
            self.stats[et.value] = 0
    
    def log(self, event_type: EventType, message: str,
            level: EventLevel = EventLevel.INFO,
            city_id: str = "", **data) -> GameEvent:
        """
        Log a game event.
        
        Args:
            event_type: Type of event
            message: Event message
            level: Severity level
            city_id: Related city ID
            **data: Additional event data
        
        Returns:
            GameEvent
        """
        if level.value < self.min_level.value:
            return None
        
        self.event_counter += 1
        event = GameEvent(
            id=self.event_counter,
            timestamp=datetime.now(),
            event_type=event_type,
            level=level,
            message=message,
            data=data,
            city_id=city_id
        )
        
        self.events.append(event)
        self.stats[event_type.value] += 1
        
        # Trim if too large
        if len(self.events) > self.MAX_EVENTS:
            self.events = self.events[-self.MAX_EVENTS:]
        
        # Callback
        if self.on_event:
            self.on_event(event)
        
        # Write to file
        if self.log_file:
            self._write_to_file(event)
        
        return event
    
    def _write_to_file(self, event: GameEvent):
        """Append event to log file"""
        try:
            with open(self.log_file, 'a', encoding='utf-8') as f:
                f.write(event.to_line() + '\n')
        except:
            pass
    
    # Convenience methods
    def debug(self, message: str, event_type: EventType = EventType.SYSTEM, **data):
        return self.log(event_type, message, EventLevel.DEBUG, **data)
    
    def info(self, message: str, event_type: EventType = EventType.SYSTEM, **data):
        return self.log(event_type, message, EventLevel.INFO, **data)
    
    def warning(self, message: str, event_type: EventType = EventType.SYSTEM, **data):
        return self.log(event_type, message, EventLevel.WARNING, **data)
    
    def error(self, message: str, event_type: EventType = EventType.ERROR, **data):
        return self.log(event_type, message, EventLevel.ERROR, **data)
    
    def critical(self, message: str, event_type: EventType = EventType.ERROR, **data):
        return self.log(event_type, message, EventLevel.CRITICAL, **data)
    
    # Specific event types
    def log_command(self, command: str, **data):
        return self.log(EventType.COMMAND, f"Command: {command}", **data)
    
    def log_response(self, response: str, **data):
        return self.log(EventType.RESPONSE, f"Response: {response}", **data)
    
    def log_march(self, from_city: str, to: str, troops: int, **data):
        return self.log(EventType.MARCH, 
                       f"March from {from_city} to {to} with {troops} troops",
                       city_id=from_city, **data)
    
    def log_build(self, building: str, level: int, city_id: str, **data):
        return self.log(EventType.BUILD,
                       f"Building {building} to level {level}",
                       city_id=city_id, **data)
    
    def log_train(self, troop: str, quantity: int, city_id: str, **data):
        return self.log(EventType.TRAIN,
                       f"Training {quantity} {troop}",
                       city_id=city_id, **data)
    
    def log_resource(self, resource: str, amount: int, city_id: str, **data):
        return self.log(EventType.RESOURCE,
                       f"Resource {resource}: {amount:,}",
                       city_id=city_id, **data)
    
    # Query methods
    def get_events(self, event_type: EventType = None,
                   level: EventLevel = None,
                   city_id: str = None,
                   since: datetime = None,
                   limit: int = 100) -> List[GameEvent]:
        """Get filtered events"""
        events = self.events
        
        if event_type:
            events = [e for e in events if e.event_type == event_type]
        
        if level:
            events = [e for e in events if e.level.value >= level.value]
        
        if city_id:
            events = [e for e in events if e.city_id == city_id]
        
        if since:
            events = [e for e in events if e.timestamp >= since]
        
        return events[-limit:]
    
    def get_errors(self, limit: int = 50) -> List[GameEvent]:
        """Get error events"""
        return self.get_events(level=EventLevel.ERROR, limit=limit)
    
    def search(self, pattern: str, limit: int = 100) -> List[GameEvent]:
        """Search events by message"""
        pattern_lower = pattern.lower()
        matches = [e for e in self.events if pattern_lower in e.message.lower()]
        return matches[-limit:]
    
    def get_statistics(self) -> Dict:
        """Get event statistics"""
        by_level = {}
        for level in EventLevel:
            by_level[level.name] = sum(1 for e in self.events if e.level == level)
        
        return {
            "total_events": len(self.events),
            "by_type": self.stats.copy(),
            "by_level": by_level,
            "oldest": self.events[0].timestamp.isoformat() if self.events else None,
            "newest": self.events[-1].timestamp.isoformat() if self.events else None
        }
    
    def export(self, filepath: str, format: str = "json"):
        """Export events to file"""
        if format == "json":
            data = {
                "exported_at": datetime.now().isoformat(),
                "statistics": self.get_statistics(),
                "events": [e.to_dict() for e in self.events]
            }
            with open(filepath, 'w') as f:
                json.dump(data, f, indent=2)
        
        elif format == "txt":
            with open(filepath, 'w') as f:
                for event in self.events:
                    f.write(event.to_line() + '\n')
    
    def clear(self):
        """Clear all events"""
        self.events.clear()
        for key in self.stats:
            self.stats[key] = 0
    
    def set_min_level(self, level: EventLevel):
        """Set minimum logging level"""
        self.min_level = level
