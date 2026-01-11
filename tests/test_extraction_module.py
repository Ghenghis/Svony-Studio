"""
Tests for Extraction Module - Game State, Protocol, Security Extractors
"""
import pytest
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestGameStateExtractor:
    """Tests for GameStateExtractor"""
    
    def test_import(self):
        from src.extraction.game_state_extractor import GameStateExtractor, get_game_state_extractor
        assert GameStateExtractor is not None
        
    def test_singleton(self):
        from src.extraction.game_state_extractor import get_game_state_extractor
        e1 = get_game_state_extractor()
        e2 = get_game_state_extractor()
        assert e1 is e2
        
    def test_resource_types(self):
        from src.extraction.game_state_extractor import ResourceType
        assert ResourceType.GOLD is not None
        assert ResourceType.FOOD is not None
        assert ResourceType.WOOD is not None
        
    def test_troop_types(self):
        from src.extraction.game_state_extractor import TroopType
        assert TroopType.ARCHER is not None
        assert TroopType.CAVALRY is not None
        
    def test_extract_login_response(self):
        from src.extraction.game_state_extractor import GameStateExtractor
        extractor = GameStateExtractor()
        
        login_data = {
            "playerId": 12345,
            "player": {
                "name": "TestPlayer",
                "allianceId": 100,
                "allianceName": "TestAlliance",
            },
            "cities": [
                {
                    "id": 1,
                    "name": "City1",
                    "x": 100,
                    "y": 200,
                    "resource": {"gold": 1000, "food": 2000},
                    "troops": {"archer": 500, "cavalry": 200},
                }
            ],
        }
        
        result = extractor.extract_from_packet(login_data, 0x8001)
        
        assert result is not None
        assert result.get("player_name") == "TestPlayer"
        
    def test_get_state(self):
        from src.extraction.game_state_extractor import GameStateExtractor
        extractor = GameStateExtractor()
        
        # Extract some data first
        extractor.extract_from_packet({
            "playerId": 99999,
            "player": {"name": "Test"},
            "cities": [],
        }, 0x8001)
        
        state = extractor.get_state(99999)
        assert state is not None
        assert state.player_id == 99999
        
    def test_statistics(self):
        from src.extraction.game_state_extractor import GameStateExtractor
        extractor = GameStateExtractor()
        stats = extractor.get_statistics()
        
        assert "tracked_players" in stats
        assert "extractions" in stats


class TestProtocolAnalyzer:
    """Tests for ProtocolAnalyzer"""
    
    def test_import(self):
        from src.extraction.protocol_analyzer import ProtocolAnalyzer, get_protocol_analyzer
        assert ProtocolAnalyzer is not None
        
    def test_singleton(self):
        from src.extraction.protocol_analyzer import get_protocol_analyzer
        a1 = get_protocol_analyzer()
        a2 = get_protocol_analyzer()
        assert a1 is a2
        
    def test_parameter_types(self):
        from src.extraction.protocol_analyzer import ParameterType
        assert ParameterType.INT is not None
        assert ParameterType.STRING is not None
        
    def test_validation_rule_types(self):
        from src.extraction.protocol_analyzer import ValidationRuleType
        assert ValidationRuleType.REQUIRED is not None
        assert ValidationRuleType.MIN_VALUE is not None
        
    def test_known_commands(self):
        from src.extraction.protocol_analyzer import ProtocolAnalyzer
        analyzer = ProtocolAnalyzer()
        
        # Should have pre-defined commands
        attack_cmd = analyzer.get_command(0x0010)  # ATTACK_SEND
        assert attack_cmd is not None
        assert attack_cmd.command_name == "ATTACK_SEND"
        
    def test_analyze_packet(self):
        from src.extraction.protocol_analyzer import ProtocolAnalyzer
        analyzer = ProtocolAnalyzer()
        
        result = analyzer.analyze_packet(
            0x0010,
            {"cityId": 1, "targetX": 100, "targetY": 200, "troops": {}},
            "c2s"
        )
        
        assert result is not None
        assert result.command_id == 0x0010
        
    def test_validate_command(self):
        from src.extraction.protocol_analyzer import ProtocolAnalyzer
        analyzer = ProtocolAnalyzer()
        
        valid, errors = analyzer.validate_command(
            0x0010,
            {"city_id": 1, "target_x": 100, "target_y": 200}
        )
        
        assert isinstance(valid, bool)
        assert isinstance(errors, list)
        
    def test_get_all_commands(self):
        from src.extraction.protocol_analyzer import ProtocolAnalyzer
        analyzer = ProtocolAnalyzer()
        
        commands = analyzer.get_all_commands()
        assert len(commands) > 0
        
    def test_statistics(self):
        from src.extraction.protocol_analyzer import ProtocolAnalyzer
        analyzer = ProtocolAnalyzer()
        stats = analyzer.get_statistics()
        
        assert "discovered_commands" in stats


class TestSecurityExtractor:
    """Tests for SecurityExtractor"""
    
    def test_import(self):
        from src.extraction.security_extractor import SecurityExtractor, get_security_extractor
        assert SecurityExtractor is not None
        
    def test_singleton(self):
        from src.extraction.security_extractor import get_security_extractor
        s1 = get_security_extractor()
        s2 = get_security_extractor()
        assert s1 is s2
        
    def test_key_rotation_types(self):
        from src.extraction.security_extractor import KeyRotationType
        assert KeyRotationType.TIME_BASED is not None
        assert KeyRotationType.PACKET_COUNT is not None
        
    def test_auth_flow_steps(self):
        from src.extraction.security_extractor import AuthFlowStep
        assert AuthFlowStep.INITIAL_REQUEST is not None
        assert AuthFlowStep.SESSION_ESTABLISHED is not None
        
    def test_extract_from_login(self):
        from src.extraction.security_extractor import SecurityExtractor
        extractor = SecurityExtractor()
        
        request_data = {"salt": "abc123", "hashAlg": "sha256"}
        response_data = {
            "serverSalt": "def456",
            "sessionToken": "a" * 32,
        }
        
        params = extractor.extract_from_login(request_data, response_data, "sess_001")
        
        assert params is not None
        assert params.session_id == "sess_001"
        assert params.session_token is not None
        
    def test_capture_auth_flow(self):
        from src.extraction.security_extractor import SecurityExtractor, AuthFlowStep
        extractor = SecurityExtractor()
        
        flow = extractor.capture_auth_flow("flow_001")
        assert flow is not None
        
        extractor.add_auth_step("flow_001", AuthFlowStep.INITIAL_REQUEST, {"user": "test"})
        
        flow = extractor.get_auth_flow("flow_001")
        assert len(flow.steps) == 1
        
    def test_statistics(self):
        from src.extraction.security_extractor import SecurityExtractor
        extractor = SecurityExtractor()
        stats = extractor.get_statistics()
        
        assert "tracked_sessions" in stats


class TestPacketTypeDetector:
    """Tests for PacketTypeDetector"""
    
    def test_import(self):
        from src.realtime.packet_type_detector import PacketTypeDetector, get_packet_type_detector
        assert PacketTypeDetector is not None
        
    def test_singleton(self):
        from src.realtime.packet_type_detector import get_packet_type_detector
        d1 = get_packet_type_detector()
        d2 = get_packet_type_detector()
        assert d1 is d2
        
    def test_packet_direction(self):
        from src.realtime.packet_type_detector import PacketDirection
        assert PacketDirection.CLIENT_TO_SERVER is not None
        assert PacketDirection.SERVER_TO_CLIENT is not None
        
    def test_packet_category(self):
        from src.realtime.packet_type_detector import PacketCategory
        assert PacketCategory.LOGIN is not None
        assert PacketCategory.ARMY is not None
        assert PacketCategory.CITY is not None
        
    def test_command_ids(self):
        from src.realtime.packet_type_detector import CommandID
        assert CommandID.LOGIN_REQUEST is not None
        assert CommandID.ATTACK_SEND is not None
        
    def test_detect_packet(self):
        import struct
        from src.realtime.packet_type_detector import PacketTypeDetector, PacketDirection
        
        detector = PacketTypeDetector()
        
        # Create a simple packet with header
        header = struct.pack("<HHHHH", 0x0001, 20, 0x0010, 1, 0)
        payload = b"test_payload"
        packet = header + payload
        
        result = detector.detect(packet, PacketDirection.CLIENT_TO_SERVER)
        
        assert result is not None
        assert result.command_id == 0x0010
        
    def test_get_command_info(self):
        from src.realtime.packet_type_detector import PacketTypeDetector
        detector = PacketTypeDetector()
        
        info = detector.get_command_info(0x0010)
        assert info is not None
        assert info["name"] == "ATTACK_SEND"
        
    def test_get_all_commands(self):
        from src.realtime.packet_type_detector import PacketTypeDetector
        detector = PacketTypeDetector()
        
        commands = detector.get_all_commands()
        assert len(commands) > 0
        
    def test_statistics(self):
        from src.realtime.packet_type_detector import PacketTypeDetector
        detector = PacketTypeDetector()
        stats = detector.get_statistics()
        
        assert "total_packets" in stats


class TestExtractionModuleIntegration:
    """Integration tests for extraction module"""
    
    def test_all_imports(self):
        from src.extraction import (
            GameStateExtractor,
            GameState,
            ResourceData,
            TroopData,
            BuildingData,
            get_game_state_extractor,
            ProtocolAnalyzer,
            CommandDefinition,
            ValidationRule,
            get_protocol_analyzer,
            SecurityExtractor,
            SecurityParams,
            KeyRotationEvent,
            get_security_extractor,
        )
        
        assert all([
            GameStateExtractor, GameState, ResourceData, get_game_state_extractor,
            ProtocolAnalyzer, CommandDefinition, get_protocol_analyzer,
            SecurityExtractor, SecurityParams, get_security_extractor,
        ])
        
    def test_full_extraction_pipeline(self):
        """Test extracting data through the full pipeline"""
        from src.extraction import get_game_state_extractor, get_protocol_analyzer
        
        extractor = get_game_state_extractor()
        analyzer = get_protocol_analyzer()
        
        # Simulate login
        login_data = {
            "playerId": 77777,
            "player": {"name": "PipelineTest"},
            "cities": [
                {
                    "id": 1,
                    "name": "MainCity",
                    "resource": {"gold": 5000, "food": 10000},
                }
            ],
        }
        
        # Extract game state
        state_result = extractor.extract_from_packet(login_data, 0x8001)
        
        # Analyze protocol
        analyzer.analyze_packet(0x8001, login_data, "s2c")
        
        # Verify both worked
        assert state_result is not None
        
        state = extractor.get_state(77777)
        assert state is not None
        assert state.player_name == "PipelineTest"
