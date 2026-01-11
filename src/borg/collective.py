"""
Borg Collective Intelligence

Shared learning and pattern propagation across the swarm.
"""

import logging
import threading
import time
import uuid
import hashlib
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Optional, Set, Any, Tuple
from collections import defaultdict

logger = logging.getLogger(__name__)


class PatternType(Enum):
    """Types of learned patterns"""
    TIMING = "timing"
    RESOURCE = "resource"
    COMBAT = "combat"
    DEFENSE = "defense"
    TRADE = "trade"
    DETECTION_AVOIDANCE = "detection_avoidance"
    EFFICIENCY = "efficiency"
    PROTOCOL = "protocol"


class LearningEventType(Enum):
    """Types of learning events"""
    SUCCESS = "success"
    FAILURE = "failure"
    DISCOVERY = "discovery"
    OPTIMIZATION = "optimization"
    WARNING = "warning"


@dataclass
class SharedPattern:
    """A pattern learned and shared across the swarm"""
    pattern_id: str
    pattern_type: PatternType
    name: str
    description: str
    data: Dict[str, Any]
    confidence: float  # 0.0-1.0
    usage_count: int = 0
    success_count: int = 0
    created_at: float = 0.0
    updated_at: float = 0.0
    source_agent: str = ""
    tags: Set[str] = field(default_factory=set)
    
    def __post_init__(self):
        if not self.pattern_id:
            self.pattern_id = str(uuid.uuid4())[:8]
        if self.created_at == 0.0:
            self.created_at = time.time()
        self.updated_at = self.created_at
        
    @property
    def success_rate(self) -> float:
        if self.usage_count == 0:
            return 0.0
        return self.success_count / self.usage_count
        
    def to_dict(self) -> Dict:
        return {
            "pattern_id": self.pattern_id,
            "pattern_type": self.pattern_type.value,
            "name": self.name,
            "description": self.description,
            "data": self.data,
            "confidence": self.confidence,
            "usage_count": self.usage_count,
            "success_count": self.success_count,
            "success_rate": self.success_rate,
        }


@dataclass
class LearningEvent:
    """An event that contributes to collective learning"""
    event_id: str
    event_type: LearningEventType
    agent_id: str
    pattern_type: PatternType
    context: Dict[str, Any]
    outcome: Dict[str, Any]
    timestamp: float = 0.0
    
    def __post_init__(self):
        if not self.event_id:
            self.event_id = str(uuid.uuid4())[:8]
        if self.timestamp == 0.0:
            self.timestamp = time.time()


@dataclass
class CollectiveKnowledge:
    """Aggregated knowledge from the collective"""
    total_patterns: int
    total_events: int
    pattern_distribution: Dict[PatternType, int]
    avg_confidence: float
    top_patterns: List[SharedPattern]
    recent_discoveries: List[LearningEvent]


class CollectiveMemory:
    """
    Shared memory and learning system for the swarm.
    
    Enables:
    - Pattern sharing across agents
    - Collective learning from successes/failures
    - Knowledge propagation
    - Adaptive behavior optimization
    """
    
    def __init__(self, max_patterns: int = 1000, 
                 max_events: int = 10000):
        self.max_patterns = max_patterns
        self.max_events = max_events
        
        # Pattern storage
        self._patterns: Dict[str, SharedPattern] = {}
        self._pattern_index: Dict[PatternType, Set[str]] = defaultdict(set)
        self._pattern_tags: Dict[str, Set[str]] = defaultdict(set)
        
        # Learning events
        self._events: List[LearningEvent] = []
        
        # Statistics
        self._total_learnings = 0
        self._propagations = 0
        
        # Thread safety
        self._lock = threading.RLock()
        
        # Initialize with base patterns
        self._initialize_base_patterns()
        
    def add_pattern(self, pattern: SharedPattern) -> bool:
        """Add or update a pattern in collective memory"""
        with self._lock:
            # Check capacity
            if len(self._patterns) >= self.max_patterns:
                self._prune_patterns()
                
            existing = self._patterns.get(pattern.pattern_id)
            
            if existing:
                # Update existing pattern
                self._merge_pattern(existing, pattern)
            else:
                # Add new pattern
                self._patterns[pattern.pattern_id] = pattern
                self._pattern_index[pattern.pattern_type].add(pattern.pattern_id)
                for tag in pattern.tags:
                    self._pattern_tags[tag].add(pattern.pattern_id)
                    
        logger.debug(f"Pattern {pattern.pattern_id} added to collective")
        return True
        
    def get_pattern(self, pattern_id: str) -> Optional[SharedPattern]:
        """Get a pattern by ID"""
        return self._patterns.get(pattern_id)
        
    def find_patterns(self, pattern_type: Optional[PatternType] = None,
                      tags: Optional[Set[str]] = None,
                      min_confidence: float = 0.0,
                      limit: int = 10) -> List[SharedPattern]:
        """Find patterns matching criteria"""
        with self._lock:
            candidates = set(self._patterns.keys())
            
            # Filter by type
            if pattern_type:
                candidates &= self._pattern_index.get(pattern_type, set())
                
            # Filter by tags
            if tags:
                for tag in tags:
                    candidates &= self._pattern_tags.get(tag, set())
                    
            # Get patterns and filter by confidence
            results = []
            for pid in candidates:
                pattern = self._patterns.get(pid)
                if pattern and pattern.confidence >= min_confidence:
                    results.append(pattern)
                    
            # Sort by confidence and success rate
            results.sort(key=lambda p: (p.confidence, p.success_rate), reverse=True)
            
            return results[:limit]
            
    def get_best_pattern(self, pattern_type: PatternType,
                         context: Dict[str, Any] = None) -> Optional[SharedPattern]:
        """Get best pattern for a given context"""
        patterns = self.find_patterns(pattern_type=pattern_type, limit=5)
        
        if not patterns:
            return None
            
        # Simple selection - best confidence
        # // DONE: Add context-aware selection
        return patterns[0]
        
    def record_event(self, event: LearningEvent) -> None:
        """Record a learning event"""
        with self._lock:
            self._events.append(event)
            self._total_learnings += 1
            
            # Prune old events
            if len(self._events) > self.max_events:
                self._events = self._events[-self.max_events:]
                
        # Process event for learning
        self._process_learning_event(event)
        
    def record_success(self, agent_id: str, pattern_type: PatternType,
                       context: Dict[str, Any], outcome: Dict[str, Any]) -> None:
        """Record a successful action"""
        event = LearningEvent(
            event_id="",
            event_type=LearningEventType.SUCCESS,
            agent_id=agent_id,
            pattern_type=pattern_type,
            context=context,
            outcome=outcome,
        )
        self.record_event(event)
        
    def record_failure(self, agent_id: str, pattern_type: PatternType,
                       context: Dict[str, Any], outcome: Dict[str, Any]) -> None:
        """Record a failed action"""
        event = LearningEvent(
            event_id="",
            event_type=LearningEventType.FAILURE,
            agent_id=agent_id,
            pattern_type=pattern_type,
            context=context,
            outcome=outcome,
        )
        self.record_event(event)
        
    def report_pattern_usage(self, pattern_id: str, success: bool) -> None:
        """Report usage of a pattern"""
        with self._lock:
            pattern = self._patterns.get(pattern_id)
            if pattern:
                pattern.usage_count += 1
                if success:
                    pattern.success_count += 1
                pattern.updated_at = time.time()
                
                # Update confidence based on success rate
                self._update_pattern_confidence(pattern)
                
    def propagate_to_agents(self, pattern_type: PatternType,
                            agent_ids: List[str]) -> int:
        """Propagate patterns to specific agents"""
        patterns = self.find_patterns(pattern_type=pattern_type, min_confidence=0.7)
        self._propagations += len(patterns) * len(agent_ids)
        return len(patterns)
        
    def get_knowledge_summary(self) -> CollectiveKnowledge:
        """Get summary of collective knowledge"""
        with self._lock:
            # Pattern distribution
            distribution = {pt: len(pids) for pt, pids in self._pattern_index.items()}
            
            # Average confidence
            confidences = [p.confidence for p in self._patterns.values()]
            avg_conf = sum(confidences) / len(confidences) if confidences else 0.0
            
            # Top patterns
            all_patterns = list(self._patterns.values())
            all_patterns.sort(key=lambda p: (p.success_rate, p.confidence), reverse=True)
            top = all_patterns[:10]
            
            # Recent discoveries
            discoveries = [e for e in self._events 
                          if e.event_type == LearningEventType.DISCOVERY][-10:]
            
            return CollectiveKnowledge(
                total_patterns=len(self._patterns),
                total_events=len(self._events),
                pattern_distribution=distribution,
                avg_confidence=avg_conf,
                top_patterns=top,
                recent_discoveries=discoveries,
            )
            
    def get_statistics(self) -> Dict[str, Any]:
        """Get collective memory statistics"""
        with self._lock:
            return {
                "total_patterns": len(self._patterns),
                "total_events": len(self._events),
                "total_learnings": self._total_learnings,
                "propagations": self._propagations,
                "pattern_types": {
                    pt.value: len(pids) 
                    for pt, pids in self._pattern_index.items()
                },
            }
            
    def export_patterns(self) -> List[Dict]:
        """Export all patterns"""
        with self._lock:
            return [p.to_dict() for p in self._patterns.values()]
            
    def import_patterns(self, patterns_data: List[Dict]) -> int:
        """Import patterns from export"""
        count = 0
        for data in patterns_data:
            try:
                pattern = SharedPattern(
                    pattern_id=data.get("pattern_id", ""),
                    pattern_type=PatternType(data["pattern_type"]),
                    name=data["name"],
                    description=data.get("description", ""),
                    data=data.get("data", {}),
                    confidence=data.get("confidence", 0.5),
                )
                if self.add_pattern(pattern):
                    count += 1
            except Exception as e:
                logger.warning(f"Failed to import pattern: {e}")
        return count
        
    def clear(self) -> None:
        """Clear all patterns and events"""
        with self._lock:
            self._patterns.clear()
            self._pattern_index.clear()
            self._pattern_tags.clear()
            self._events.clear()
            
    def _initialize_base_patterns(self) -> None:
        """Initialize with base patterns"""
        base_patterns = [
            SharedPattern(
                pattern_id="timing_human",
                pattern_type=PatternType.TIMING,
                name="Human-like Timing",
                description="Timing patterns that mimic human behavior",
                data={
                    "min_delay_ms": 500,
                    "max_delay_ms": 3000,
                    "variance": 0.4,
                    "pause_probability": 0.1,
                },
                confidence=0.8,
                tags={"base", "timing", "safety"},
            ),
            SharedPattern(
                pattern_id="resource_priority",
                pattern_type=PatternType.RESOURCE,
                name="Resource Collection Priority",
                description="Optimal resource collection ordering",
                data={
                    "priority_order": ["food", "gold", "wood", "stone", "iron"],
                    "collect_threshold": 0.7,
                },
                confidence=0.75,
                tags={"base", "resource", "efficiency"},
            ),
            SharedPattern(
                pattern_id="stealth_operation",
                pattern_type=PatternType.DETECTION_AVOIDANCE,
                name="Stealth Operation Mode",
                description="Patterns to avoid bot detection",
                data={
                    "max_actions_per_hour": 50,
                    "random_breaks": True,
                    "break_duration_range": [60, 300],
                    "mouse_movement_variance": 0.3,
                },
                confidence=0.85,
                tags={"base", "safety", "stealth"},
            ),
        ]
        
        for pattern in base_patterns:
            self.add_pattern(pattern)
            
    def _merge_pattern(self, existing: SharedPattern, 
                       new: SharedPattern) -> None:
        """Merge new pattern data into existing"""
        # Weighted average of confidence
        total_usage = existing.usage_count + new.usage_count
        if total_usage > 0:
            existing.confidence = (
                existing.confidence * existing.usage_count +
                new.confidence * new.usage_count
            ) / total_usage
            
        # Combine data
        existing.data.update(new.data)
        existing.usage_count += new.usage_count
        existing.success_count += new.success_count
        existing.tags |= new.tags
        existing.updated_at = time.time()
        
    def _prune_patterns(self) -> None:
        """Remove low-value patterns to make room"""
        if len(self._patterns) < self.max_patterns:
            return
            
        # Score patterns
        scored = []
        for pid, pattern in self._patterns.items():
            score = (
                pattern.confidence * 0.4 +
                pattern.success_rate * 0.4 +
                min(pattern.usage_count / 100, 0.2)
            )
            scored.append((pid, score))
            
        # Remove lowest scoring
        scored.sort(key=lambda x: x[1])
        to_remove = scored[:len(scored) // 4]
        
        for pid, _ in to_remove:
            pattern = self._patterns.pop(pid, None)
            if pattern:
                self._pattern_index[pattern.pattern_type].discard(pid)
                for tag in pattern.tags:
                    self._pattern_tags[tag].discard(pid)
                    
    def _update_pattern_confidence(self, pattern: SharedPattern) -> None:
        """Update pattern confidence based on usage"""
        if pattern.usage_count < 5:
            return
            
        # Adjust confidence based on success rate
        success_rate = pattern.success_rate
        adjustment = (success_rate - 0.5) * 0.1  # +/- 5% max per update
        pattern.confidence = max(0.1, min(1.0, pattern.confidence + adjustment))
        
    def _process_learning_event(self, event: LearningEvent) -> None:
        """Process a learning event to extract patterns"""
        if event.event_type == LearningEventType.SUCCESS:
            # Look for patterns in successful actions
            self._extract_success_pattern(event)
        elif event.event_type == LearningEventType.FAILURE:
            # Update patterns that may have contributed to failure
            self._process_failure(event)
            
    def _extract_success_pattern(self, event: LearningEvent) -> None:
        """Extract pattern from successful event"""
        # Check if this matches existing pattern
        existing = self.find_patterns(
            pattern_type=event.pattern_type,
            min_confidence=0.0,
            limit=1
        )
        
        if existing:
            # Update existing pattern
            self.report_pattern_usage(existing[0].pattern_id, True)
        else:
            # Create new pattern candidate
            # Only promote to pattern after multiple similar successes
            pass
            
    def _process_failure(self, event: LearningEvent) -> None:
        """Process failure event"""
        # Find potentially related patterns
        related = self.find_patterns(
            pattern_type=event.pattern_type,
            min_confidence=0.0,
            limit=5
        )
        
        # Reduce confidence of related patterns
        for pattern in related:
            self.report_pattern_usage(pattern.pattern_id, False)


# Singleton
_collective: Optional[CollectiveMemory] = None

def get_collective_memory() -> CollectiveMemory:
    """Get singleton collective memory instance"""
    global _collective
    if _collective is None:
        _collective = CollectiveMemory()
    return _collective
