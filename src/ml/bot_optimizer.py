"""
ML-Powered Bot Script Optimizer

Optimizes bot scripts for:
- Resource efficiency
- Action timing
- Task prioritization
- Risk minimization
- Detection avoidance
"""

import re
import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Optional, Set, Tuple, Any, Callable
from collections import defaultdict
import random

logger = logging.getLogger(__name__)


class OptimizationType(Enum):
    """Types of optimization"""
    TIMING = "timing"
    RESOURCE = "resource"
    PRIORITY = "priority"
    SAFETY = "safety"
    EFFICIENCY = "efficiency"


class RiskLevel(Enum):
    """Risk levels for bot actions"""
    MINIMAL = "minimal"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class BotAction:
    """Represents a bot action"""
    action_type: str
    target: str
    parameters: Dict[str, Any] = field(default_factory=dict)
    delay_ms: int = 0
    priority: int = 5  # 1-10, higher = more important
    risk_level: RiskLevel = RiskLevel.LOW
    estimated_duration_ms: int = 1000
    
    @property
    def total_time_ms(self) -> int:
        return self.delay_ms + self.estimated_duration_ms


@dataclass
class OptimizationSuggestion:
    """A suggestion for script optimization"""
    optimization_type: OptimizationType
    title: str
    description: str
    original_value: Any
    suggested_value: Any
    impact_score: float  # 0-1, higher = more impact
    risk_change: float  # Negative = safer
    line_number: int = 0


@dataclass
class ScriptAnalysis:
    """Analysis of a bot script"""
    total_actions: int
    total_duration_ms: int
    risk_score: float
    efficiency_score: float
    suggestions: List[OptimizationSuggestion]
    action_breakdown: Dict[str, int]
    timing_issues: List[str]
    safety_issues: List[str]


@dataclass
class TimingProfile:
    """Timing profile for human-like behavior"""
    min_delay_ms: int
    max_delay_ms: int
    avg_delay_ms: int
    variance: float
    includes_random: bool


class BotOptimizer:
    """
    ML-powered optimizer for bot scripts.
    
    Analyzes and optimizes:
    - Action timing for human-like behavior
    - Resource collection efficiency
    - Task prioritization
    - Risk/detection avoidance
    """
    
    # Action risk levels
    ACTION_RISKS = {
        "attack": RiskLevel.HIGH,
        "scout": RiskLevel.MEDIUM,
        "reinforce": RiskLevel.LOW,
        "build": RiskLevel.MINIMAL,
        "upgrade": RiskLevel.MINIMAL,
        "research": RiskLevel.MINIMAL,
        "train": RiskLevel.LOW,
        "collect": RiskLevel.MINIMAL,
        "chat": RiskLevel.MEDIUM,
        "alliance": RiskLevel.LOW,
        "trade": RiskLevel.MEDIUM,
        "move": RiskLevel.MEDIUM,
    }
    
    # Optimal timing ranges (ms)
    TIMING_PROFILES = {
        "aggressive": TimingProfile(100, 500, 300, 0.3, True),
        "normal": TimingProfile(500, 2000, 1000, 0.4, True),
        "cautious": TimingProfile(1000, 5000, 2500, 0.5, True),
        "stealth": TimingProfile(3000, 10000, 5000, 0.6, True),
    }
    
    # Action priority defaults
    DEFAULT_PRIORITIES = {
        "collect": 8,
        "build": 7,
        "upgrade": 6,
        "research": 6,
        "train": 5,
        "scout": 4,
        "reinforce": 4,
        "attack": 3,
        "trade": 3,
        "chat": 2,
        "alliance": 2,
    }
    
    def __init__(self, profile: str = "normal"):
        """
        Initialize optimizer.
        
        Args:
            profile: Timing profile to use
        """
        self.profile = profile
        self.timing = self.TIMING_PROFILES.get(profile, self.TIMING_PROFILES["normal"])
        self._action_history: List[BotAction] = []
        self._optimization_cache: Dict[str, ScriptAnalysis] = {}
        
    def analyze_script(self, script: str) -> ScriptAnalysis:
        """
        Analyze a bot script for optimization opportunities.
        
        Args:
            script: Bot script content
            
        Returns:
            ScriptAnalysis with findings and suggestions
        """
        # Parse actions from script
        actions = self._parse_actions(script)
        
        # Analyze timing
        timing_issues = self._analyze_timing(actions)
        
        # Analyze safety
        safety_issues = self._analyze_safety(actions)
        
        # Calculate scores
        risk_score = self._calculate_risk_score(actions)
        efficiency_score = self._calculate_efficiency_score(actions)
        
        # Generate suggestions
        suggestions = self._generate_suggestions(actions, script)
        
        # Action breakdown
        breakdown = defaultdict(int)
        for action in actions:
            breakdown[action.action_type] += 1
            
        total_duration = sum(a.total_time_ms for a in actions)
        
        return ScriptAnalysis(
            total_actions=len(actions),
            total_duration_ms=total_duration,
            risk_score=risk_score,
            efficiency_score=efficiency_score,
            suggestions=suggestions,
            action_breakdown=dict(breakdown),
            timing_issues=timing_issues,
            safety_issues=safety_issues,
        )
    
    def optimize_timing(self, actions: List[BotAction]) -> List[BotAction]:
        """
        Optimize action timing for human-like behavior.
        
        Args:
            actions: List of bot actions
            
        Returns:
            Optimized actions with adjusted timing
        """
        optimized = []
        
        for i, action in enumerate(actions):
            new_action = BotAction(
                action_type=action.action_type,
                target=action.target,
                parameters=action.parameters.copy(),
                delay_ms=self._generate_human_delay(i, len(actions)),
                priority=action.priority,
                risk_level=action.risk_level,
                estimated_duration_ms=action.estimated_duration_ms,
            )
            optimized.append(new_action)
            
        return optimized
    
    def prioritize_actions(self, actions: List[BotAction]) -> List[BotAction]:
        """
        Reorder actions by priority.
        
        Args:
            actions: List of bot actions
            
        Returns:
            Actions sorted by priority
        """
        # Assign default priorities if not set
        for action in actions:
            if action.priority == 5:  # Default
                action.priority = self.DEFAULT_PRIORITIES.get(
                    action.action_type, 5
                )
                
        # Sort by priority (descending)
        return sorted(actions, key=lambda a: -a.priority)
    
    def minimize_risk(self, actions: List[BotAction], 
                      max_risk: RiskLevel = RiskLevel.MEDIUM) -> List[BotAction]:
        """
        Filter and reorder actions to minimize risk.
        
        Args:
            actions: List of bot actions
            max_risk: Maximum acceptable risk level
            
        Returns:
            Risk-minimized actions
        """
        risk_order = [RiskLevel.MINIMAL, RiskLevel.LOW, RiskLevel.MEDIUM, 
                      RiskLevel.HIGH, RiskLevel.CRITICAL]
        max_index = risk_order.index(max_risk)
        
        # Filter to acceptable risk
        filtered = [a for a in actions 
                   if risk_order.index(a.risk_level) <= max_index]
        
        # Sort by risk (ascending)
        return sorted(filtered, 
                     key=lambda a: risk_order.index(a.risk_level))
    
    def generate_optimized_script(self, actions: List[BotAction]) -> str:
        """
        Generate optimized script from actions.
        
        Args:
            actions: List of optimized actions
            
        Returns:
            Script string
        """
        lines = ["# Optimized Bot Script", f"# Profile: {self.profile}", ""]
        
        for i, action in enumerate(actions):
            # Add delay
            if action.delay_ms > 0:
                lines.append(f"delay({action.delay_ms})")
                
            # Add action
            params = ", ".join(f"{k}={repr(v)}" 
                              for k, v in action.parameters.items())
            if params:
                lines.append(f"{action.action_type}({action.target}, {params})")
            else:
                lines.append(f"{action.action_type}({action.target})")
                
            # Add comment for high-risk actions
            if action.risk_level in (RiskLevel.HIGH, RiskLevel.CRITICAL):
                lines[-1] += f"  # WARNING: {action.risk_level.value} risk"
                
        return "\n".join(lines)
    
    def _parse_actions(self, script: str) -> List[BotAction]:
        """Parse actions from script"""
        actions = []
        lines = script.split('\n')
        
        # Pattern for action calls
        action_pattern = re.compile(
            r'(\w+)\s*\(\s*([^,)]+)(?:\s*,\s*(.+))?\s*\)'
        )
        
        # Pattern for delays
        delay_pattern = re.compile(r'delay\s*\(\s*(\d+)\s*\)')
        
        current_delay = 0
        
        for line_num, line in enumerate(lines, 1):
            line = line.strip()
            
            # Skip comments and empty lines
            if not line or line.startswith('#'):
                continue
                
            # Check for delay
            delay_match = delay_pattern.search(line)
            if delay_match:
                current_delay = int(delay_match.group(1))
                continue
                
            # Check for action
            action_match = action_pattern.search(line)
            if action_match:
                action_type = action_match.group(1).lower()
                target = action_match.group(2).strip().strip('"\'')
                params_str = action_match.group(3) or ""
                
                # Parse parameters
                params = {}
                if params_str:
                    for param in params_str.split(','):
                        if '=' in param:
                            key, value = param.split('=', 1)
                            params[key.strip()] = self._parse_value(value.strip())
                            
                # Determine risk level
                risk = self.ACTION_RISKS.get(action_type, RiskLevel.LOW)
                
                actions.append(BotAction(
                    action_type=action_type,
                    target=target,
                    parameters=params,
                    delay_ms=current_delay,
                    risk_level=risk,
                ))
                
                current_delay = 0
                
        return actions
    
    def _parse_value(self, value: str) -> Any:
        """Parse a parameter value"""
        value = value.strip().strip('"\'')
        
        # Try int
        try:
            return int(value)
        except ValueError:
            pass
            
        # Try float
        try:
            return float(value)
        except ValueError:
            pass
            
        # Try bool
        if value.lower() in ('true', 'false'):
            return value.lower() == 'true'
            
        return value
    
    def _analyze_timing(self, actions: List[BotAction]) -> List[str]:
        """Analyze timing issues"""
        issues = []
        
        # Check for too-fast actions
        fast_actions = [a for a in actions if a.delay_ms < 100]
        if fast_actions:
            issues.append(f"{len(fast_actions)} actions have delays < 100ms (bot-like)")
            
        # Check for constant timing
        delays = [a.delay_ms for a in actions if a.delay_ms > 0]
        if delays:
            unique_delays = len(set(delays))
            if unique_delays < len(delays) * 0.3:
                issues.append("Timing is too regular - add randomization")
                
        # Check for no delays
        no_delay = [a for a in actions if a.delay_ms == 0]
        if len(no_delay) > len(actions) * 0.5:
            issues.append("Many actions have no delay - suspicious pattern")
            
        return issues
    
    def _analyze_safety(self, actions: List[BotAction]) -> List[str]:
        """Analyze safety issues"""
        issues = []
        
        # Check for high-risk actions
        high_risk = [a for a in actions 
                    if a.risk_level in (RiskLevel.HIGH, RiskLevel.CRITICAL)]
        if high_risk:
            issues.append(f"{len(high_risk)} high-risk actions present")
            
        # Check for attack spam
        attacks = [a for a in actions if a.action_type == "attack"]
        if len(attacks) > 5:
            issues.append("Multiple attacks in sequence - high detection risk")
            
        # Check for missing collection
        has_collect = any(a.action_type == "collect" for a in actions)
        has_build = any(a.action_type in ("build", "upgrade", "train") 
                       for a in actions)
        if has_build and not has_collect:
            issues.append("Resource-consuming actions without collection")
            
        return issues
    
    def _calculate_risk_score(self, actions: List[BotAction]) -> float:
        """Calculate overall risk score (0-100)"""
        if not actions:
            return 0.0
            
        risk_weights = {
            RiskLevel.MINIMAL: 0,
            RiskLevel.LOW: 10,
            RiskLevel.MEDIUM: 25,
            RiskLevel.HIGH: 50,
            RiskLevel.CRITICAL: 100,
        }
        
        total_risk = sum(risk_weights[a.risk_level] for a in actions)
        avg_risk = total_risk / len(actions)
        
        # Timing penalty
        timing_issues = self._analyze_timing(actions)
        avg_risk += len(timing_issues) * 5
        
        return min(100.0, avg_risk)
    
    def _calculate_efficiency_score(self, actions: List[BotAction]) -> float:
        """Calculate efficiency score (0-100)"""
        if not actions:
            return 0.0
            
        score = 100.0
        
        # Penalize for no prioritization
        priorities = [a.priority for a in actions]
        if len(set(priorities)) == 1:
            score -= 10  # All same priority
            
        # Penalize for excessive delays
        total_delay = sum(a.delay_ms for a in actions)
        total_duration = sum(a.estimated_duration_ms for a in actions)
        if total_duration > 0:
            delay_ratio = total_delay / (total_delay + total_duration)
            if delay_ratio > 0.7:
                score -= 20  # Too much waiting
                
        # Reward for resource collection first
        collect_indices = [i for i, a in enumerate(actions) 
                         if a.action_type == "collect"]
        if collect_indices and collect_indices[0] > len(actions) * 0.3:
            score -= 10  # Collection not prioritized
            
        return max(0.0, score)
    
    def _generate_suggestions(self, actions: List[BotAction],
                               script: str) -> List[OptimizationSuggestion]:
        """Generate optimization suggestions"""
        suggestions = []
        
        # Timing suggestions
        for i, action in enumerate(actions):
            if action.delay_ms < 100:
                suggestions.append(OptimizationSuggestion(
                    optimization_type=OptimizationType.TIMING,
                    title="Increase delay",
                    description=f"Action '{action.action_type}' has very short delay",
                    original_value=action.delay_ms,
                    suggested_value=self._generate_human_delay(i, len(actions)),
                    impact_score=0.8,
                    risk_change=-20,
                ))
                
        # Priority suggestions
        collect_actions = [a for a in actions if a.action_type == "collect"]
        if collect_actions:
            first_collect_idx = actions.index(collect_actions[0])
            if first_collect_idx > 2:
                suggestions.append(OptimizationSuggestion(
                    optimization_type=OptimizationType.PRIORITY,
                    title="Prioritize resource collection",
                    description="Move collection actions earlier",
                    original_value=first_collect_idx,
                    suggested_value=0,
                    impact_score=0.6,
                    risk_change=0,
                ))
                
        # Safety suggestions
        high_risk = [a for a in actions 
                    if a.risk_level == RiskLevel.HIGH]
        if len(high_risk) > 3:
            suggestions.append(OptimizationSuggestion(
                optimization_type=OptimizationType.SAFETY,
                title="Reduce high-risk actions",
                description="Consider spacing out or reducing attacks",
                original_value=len(high_risk),
                suggested_value=max(1, len(high_risk) // 2),
                impact_score=0.9,
                risk_change=-30,
            ))
            
        return suggestions
    
    def _generate_human_delay(self, action_index: int, 
                               total_actions: int) -> int:
        """Generate human-like delay"""
        base = self.timing.avg_delay_ms
        
        # Add variance
        variance = int(base * self.timing.variance)
        delay = base + random.randint(-variance, variance)
        
        # Ensure within bounds
        delay = max(self.timing.min_delay_ms, 
                   min(self.timing.max_delay_ms, delay))
        
        # Occasional longer pause (human behavior)
        if random.random() < 0.1:
            delay = int(delay * random.uniform(1.5, 3.0))
            
        return delay
    
    def set_profile(self, profile: str) -> None:
        """Change timing profile"""
        if profile in self.TIMING_PROFILES:
            self.profile = profile
            self.timing = self.TIMING_PROFILES[profile]
        else:
            logger.warning(f"Unknown profile: {profile}")
            
    def get_statistics(self) -> Dict[str, Any]:
        """Get optimizer statistics"""
        return {
            "profile": self.profile,
            "timing": {
                "min_delay": self.timing.min_delay_ms,
                "max_delay": self.timing.max_delay_ms,
                "avg_delay": self.timing.avg_delay_ms,
            },
            "known_actions": len(self.ACTION_RISKS),
            "cached_analyses": len(self._optimization_cache),
        }


# Singleton
_optimizer: Optional[BotOptimizer] = None

def get_bot_optimizer() -> BotOptimizer:
    """Get singleton bot optimizer instance"""
    global _optimizer
    if _optimizer is None:
        _optimizer = BotOptimizer()
    return _optimizer
