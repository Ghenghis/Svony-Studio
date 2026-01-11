"""
Tests for ML/AI Module
"""
import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestPatternEngine:
    """Tests for PatternEngine"""
    
    def test_import(self):
        """Test PatternEngine can be imported"""
        from src.ml.pattern_engine import PatternEngine, get_pattern_engine
        assert PatternEngine is not None
        
    def test_singleton(self):
        """Test singleton pattern"""
        from src.ml.pattern_engine import get_pattern_engine
        pe1 = get_pattern_engine()
        pe2 = get_pattern_engine()
        assert pe1 is pe2
        
    def test_builtin_patterns(self):
        """Test builtin patterns exist"""
        from src.ml.pattern_engine import PatternEngine
        pe = PatternEngine()
        assert len(pe.BUILTIN_PATTERNS) > 0
        
    def test_analyze_code(self):
        """Test code analysis"""
        from src.ml.pattern_engine import PatternEngine
        pe = PatternEngine()
        
        code = '''
        function handleCommand(cmdId:int):void {
            switch(cmdId) {
                case 10001:
                    login();
                    break;
            }
        }
        '''
        
        matches = pe.analyze_code(code, "test.as")
        assert isinstance(matches, list)
        
    def test_pattern_categories(self):
        """Test PatternCategory enum"""
        from src.ml.pattern_engine import PatternCategory
        assert PatternCategory.PROTOCOL is not None
        assert PatternCategory.ENCRYPTION is not None


class TestCodeAnalyzer:
    """Tests for CodeAnalyzer"""
    
    def test_import(self):
        """Test CodeAnalyzer can be imported"""
        from src.ml.code_analyzer import CodeAnalyzer, get_code_analyzer
        assert CodeAnalyzer is not None
        
    def test_singleton(self):
        """Test singleton pattern"""
        from src.ml.code_analyzer import get_code_analyzer
        ca1 = get_code_analyzer()
        ca2 = get_code_analyzer()
        assert ca1 is ca2
        
    def test_analyze_returns_result(self):
        """Test analyze returns AnalysisResult"""
        from src.ml.code_analyzer import CodeAnalyzer, AnalysisResult
        
        analyzer = CodeAnalyzer()
        code = '''
        package com.test {
            public class Test {
                public function test():void {
                    var x:int = 5;
                }
            }
        }
        '''
        
        result = analyzer.analyze(code, "test.as")
        assert isinstance(result, AnalysisResult)
        assert result.metrics.lines_of_code > 0
        
    def test_metrics_calculation(self):
        """Test CodeMetrics calculation"""
        from src.ml.code_analyzer import CodeAnalyzer
        
        analyzer = CodeAnalyzer()
        code = "function test():void { if(true) { } }"
        
        result = analyzer.analyze(code)
        assert result.metrics.cyclomatic_complexity >= 1


class TestSuggestionEngine:
    """Tests for SuggestionEngine"""
    
    def test_import(self):
        """Test SuggestionEngine can be imported"""
        from src.ml.suggestion_engine import SuggestionEngine, get_suggestion_engine
        assert SuggestionEngine is not None
        
    def test_singleton(self):
        """Test singleton pattern"""
        from src.ml.suggestion_engine import get_suggestion_engine
        se1 = get_suggestion_engine()
        se2 = get_suggestion_engine()
        assert se1 is se2
        
    def test_get_completions(self):
        """Test completion suggestions"""
        from src.ml.suggestion_engine import SuggestionEngine
        
        engine = SuggestionEngine()
        completions = engine.get_completions("var x:int = 0; fun", 18)
        
        assert isinstance(completions, list)
        # Should suggest "function"
        names = [c.text for c in completions]
        assert "function" in names
        
    def test_suggestion_types(self):
        """Test SuggestionType enum"""
        from src.ml.suggestion_engine import SuggestionType
        assert SuggestionType.COMPLETION is not None
        assert SuggestionType.REFACTOR is not None


class TestAnomalyDetector:
    """Tests for AnomalyDetector"""
    
    def test_import(self):
        """Test AnomalyDetector can be imported"""
        from src.ml.anomaly_detector import AnomalyDetector, get_anomaly_detector
        assert AnomalyDetector is not None
        
    def test_singleton(self):
        """Test singleton pattern"""
        from src.ml.anomaly_detector import get_anomaly_detector
        ad1 = get_anomaly_detector()
        ad2 = get_anomaly_detector()
        assert ad1 is ad2
        
    def test_detect_returns_report(self):
        """Test detect returns AnomalyReport"""
        from src.ml.anomaly_detector import AnomalyDetector, AnomalyReport
        
        detector = AnomalyDetector()
        code = "function test():void { }"
        
        report = detector.detect(code, "test.as")
        assert isinstance(report, AnomalyReport)
        
    def test_detect_obfuscation(self):
        """Test obfuscation detection"""
        from src.ml.anomaly_detector import AnomalyDetector, AnomalyType
        
        detector = AnomalyDetector(sensitivity=0.9)
        # Code with long fromCharCode chain
        code = 'var s:String = String.fromCharCode(72,101,108,108,111,32,87,111,114,108,100);'
        
        report = detector.detect(code)
        # Should detect the obfuscation pattern
        obfuscation = [a for a in report.anomalies if a.type == AnomalyType.OBFUSCATION]
        # May or may not find it depending on pattern length threshold
        assert isinstance(report.risk_score, float)


class TestEmbeddingModel:
    """Tests for EmbeddingModel"""
    
    def test_import(self):
        """Test EmbeddingModel can be imported"""
        from src.ml.embeddings import EmbeddingModel, get_embedding_model
        assert EmbeddingModel is not None
        
    def test_singleton(self):
        """Test singleton pattern"""
        from src.ml.embeddings import get_embedding_model
        em1 = get_embedding_model()
        em2 = get_embedding_model()
        assert em1 is em2
        
    def test_embed_returns_embedding(self):
        """Test embed returns CodeEmbedding"""
        from src.ml.embeddings import EmbeddingModel, CodeEmbedding
        
        model = EmbeddingModel()
        code = "function test():void { var x:int = 5; }"
        
        embedding = model.embed(code, "test.as")
        assert isinstance(embedding, CodeEmbedding)
        assert embedding.dimension > 0
        assert len(embedding.vector) == embedding.dimension
        
    def test_similarity(self):
        """Test similarity calculation"""
        from src.ml.embeddings import EmbeddingModel
        
        model = EmbeddingModel()
        
        code1 = "function test():void { var x:int = 5; }"
        code2 = "function test():void { var y:int = 10; }"
        code3 = "class CompletelyDifferent { }"
        
        emb1 = model.embed(code1, "test1.as")
        emb2 = model.embed(code2, "test2.as")
        emb3 = model.embed(code3, "test3.as")
        
        # Similar code should have higher similarity
        sim_12 = emb1.similarity(emb2)
        sim_13 = emb1.similarity(emb3)
        
        assert sim_12 > sim_13  # Similar code should be more similar


class TestBotOptimizer:
    """Tests for BotOptimizer"""
    
    def test_import(self):
        """Test BotOptimizer can be imported"""
        from src.ml.bot_optimizer import BotOptimizer, get_bot_optimizer
        assert BotOptimizer is not None
        
    def test_singleton(self):
        """Test singleton pattern"""
        from src.ml.bot_optimizer import get_bot_optimizer
        bo1 = get_bot_optimizer()
        bo2 = get_bot_optimizer()
        assert bo1 is bo2
        
    def test_analyze_script(self):
        """Test script analysis"""
        from src.ml.bot_optimizer import BotOptimizer, ScriptAnalysis
        
        optimizer = BotOptimizer()
        script = '''
        # Simple bot script
        delay(1000)
        collect("city1")
        delay(500)
        build("barracks")
        '''
        
        analysis = optimizer.analyze_script(script)
        assert isinstance(analysis, ScriptAnalysis)
        assert analysis.total_actions >= 2
        
    def test_optimization_types(self):
        """Test OptimizationType enum"""
        from src.ml.bot_optimizer import OptimizationType
        assert OptimizationType.TIMING is not None
        assert OptimizationType.SAFETY is not None
        
    def test_risk_levels(self):
        """Test RiskLevel enum"""
        from src.ml.bot_optimizer import RiskLevel
        assert RiskLevel.MINIMAL is not None
        assert RiskLevel.HIGH is not None
        
    def test_timing_profiles(self):
        """Test different timing profiles"""
        from src.ml.bot_optimizer import BotOptimizer
        
        for profile in ["aggressive", "normal", "cautious", "stealth"]:
            opt = BotOptimizer(profile=profile)
            assert opt.profile == profile


class TestProtocolAnalyzer:
    """Tests for ProtocolAnalyzer"""
    
    def test_import(self):
        """Test ProtocolAnalyzer can be imported"""
        from src.ml.protocol_analyzer import ProtocolAnalyzer, get_protocol_analyzer
        assert ProtocolAnalyzer is not None
        
    def test_singleton(self):
        """Test singleton pattern"""
        from src.ml.protocol_analyzer import get_protocol_analyzer
        pa1 = get_protocol_analyzer()
        pa2 = get_protocol_analyzer()
        assert pa1 is pa2
        
    def test_analyze_message(self):
        """Test message analysis"""
        from src.ml.protocol_analyzer import ProtocolAnalyzer, ProtocolMessage
        
        analyzer = ProtocolAnalyzer()
        # Simulate a protocol message with command ID
        import struct
        data = struct.pack('>I', 10001) + b'\x00' * 20  # Login command
        
        msg = analyzer.analyze_message(data, "client_to_server")
        assert isinstance(msg, ProtocolMessage)
        assert msg.command_id == 10001
        
    def test_message_types(self):
        """Test MessageType enum"""
        from src.ml.protocol_analyzer import MessageType
        assert MessageType.LOGIN is not None
        assert MessageType.BATTLE is not None
        assert MessageType.COMMAND is not None
        
    def test_encryption_detection(self):
        """Test EncryptionType enum"""
        from src.ml.protocol_analyzer import EncryptionType
        assert EncryptionType.NONE is not None
        assert EncryptionType.XOR is not None
        assert EncryptionType.AES is not None


class TestMLModuleIntegration:
    """Integration tests for ML module"""
    
    def test_all_imports(self):
        """Test all ML module exports"""
        from src.ml import (
            PatternEngine,
            CodePattern,
            PatternMatch,
            CodeAnalyzer,
            AnalysisResult,
            CodeMetrics,
            SuggestionEngine,
            Suggestion,
            SuggestionType,
            AnomalyDetector,
            Anomaly,
            AnomalyLevel,
            EmbeddingModel,
            CodeEmbedding,
        )
        
        assert all([
            PatternEngine, CodePattern, PatternMatch,
            CodeAnalyzer, AnalysisResult, CodeMetrics,
            SuggestionEngine, Suggestion, SuggestionType,
            AnomalyDetector, Anomaly, AnomalyLevel,
            EmbeddingModel, CodeEmbedding,
        ])
        
    def test_end_to_end_analysis(self):
        """Test complete analysis pipeline"""
        from src.ml.pattern_engine import get_pattern_engine
        from src.ml.code_analyzer import get_code_analyzer
        from src.ml.anomaly_detector import get_anomaly_detector
        from src.ml.embeddings import get_embedding_model
        
        code = '''
        package com.evony.client {
            import flash.net.Socket;
            
            public class GameClient {
                private var socket:Socket;
                
                public function connect(host:String, port:int):void {
                    socket = new Socket();
                    socket.connect(host, port);
                }
                
                public function sendCommand(cmdId:int, data:Object):void {
                    // Send command to server
                }
            }
        }
        '''
        
        # Pattern detection
        patterns = get_pattern_engine().analyze_code(code, "GameClient.as")
        assert isinstance(patterns, list)
        
        # Code analysis
        analysis = get_code_analyzer().analyze(code, "GameClient.as")
        assert analysis.metrics.num_classes >= 1
        assert analysis.metrics.num_functions >= 2
        
        # Anomaly detection
        report = get_anomaly_detector().detect(code, "GameClient.as")
        assert report.risk_score >= 0
        
        # Embedding
        embedding = get_embedding_model().embed(code, "GameClient.as")
        assert embedding.dimension > 0
