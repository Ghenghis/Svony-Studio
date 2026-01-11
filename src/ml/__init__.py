"""
Svony Studio ML/AI Module
========================

Provides machine learning and AI capabilities for:
- Pattern recognition in SWF/AS3 code
- Intelligent code suggestions and auto-completion
- Anomaly detection for suspicious code patterns
- Protocol message classification
- Bot behavior optimization
"""

from .pattern_engine import PatternEngine, CodePattern, PatternMatch
from .code_analyzer import CodeAnalyzer, AnalysisResult, CodeMetrics
from .suggestion_engine import SuggestionEngine, Suggestion, SuggestionType
from .anomaly_detector import AnomalyDetector, Anomaly, AnomalyLevel
from .embeddings import EmbeddingModel, CodeEmbedding
from .protocol_analyzer import ProtocolAnalyzer, ProtocolMessage, MessageType
from .bot_optimizer import BotOptimizer, BotAction, OptimizationType

__all__ = [
    # Pattern Engine
    "PatternEngine",
    "CodePattern", 
    "PatternMatch",
    # Code Analyzer
    "CodeAnalyzer",
    "AnalysisResult",
    "CodeMetrics",
    # Suggestions
    "SuggestionEngine",
    "Suggestion",
    "SuggestionType",
    # Anomaly Detection
    "AnomalyDetector",
    "Anomaly",
    "AnomalyLevel",
    # Embeddings
    "EmbeddingModel",
    "CodeEmbedding",
    # Protocol Analysis
    "ProtocolAnalyzer",
    "ProtocolMessage",
    "MessageType",
    # Bot Optimization
    "BotOptimizer",
    "BotAction",
    "OptimizationType",
]
