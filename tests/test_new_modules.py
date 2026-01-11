"""
Tests for New RE Automation Modules - Auth, Anti-Cheat, Game Logic, AMF Codec
"""
import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestAuthManager:
    """Tests for AuthManager"""
    
    def test_import(self):
        from src.realtime.auth_manager import AuthManager, get_auth_manager
        assert AuthManager is not None
        
    def test_singleton(self):
        from src.realtime.auth_manager import get_auth_manager
        m1 = get_auth_manager()
        m2 = get_auth_manager()
        assert m1 is m2
        
    def test_auth_states(self):
        from src.realtime.auth_manager import AuthState
        assert AuthState.AUTHENTICATED is not None
        assert AuthState.DISCONNECTED is not None
        
    def test_token_types(self):
        from src.realtime.auth_manager import TokenType
        assert TokenType.SESSION is not None
        assert TokenType.REFRESH is not None
        assert TokenType.GAME is not None
        
    def test_login_credentials(self):
        from src.realtime.auth_manager import LoginCredentials
        creds = LoginCredentials(
            username="test_user",
            password="test_pass",
            server_id=1,
        )
        assert creds.username == "test_user"
        assert creds.server_id == 1
        
    def test_login_flow(self):
        from src.realtime.auth_manager import AuthManager, LoginCredentials
        manager = AuthManager()
        
        creds = LoginCredentials(
            username="test_user",
            password="test_pass",
            server_id=1,
        )
        
        success, session = manager.login(creds)
        assert success is True
        assert session is not None
        
    def test_get_statistics(self):
        from src.realtime.auth_manager import AuthManager
        manager = AuthManager()
        stats = manager.get_statistics()
        assert "total_sessions" in stats


class TestAntiCheatManager:
    """Tests for AntiCheatManager"""
    
    def test_import(self):
        from src.realtime.anti_cheat import AntiCheatManager, get_anti_cheat_manager
        assert AntiCheatManager is not None
        
    def test_singleton(self):
        from src.realtime.anti_cheat import get_anti_cheat_manager
        m1 = get_anti_cheat_manager()
        m2 = get_anti_cheat_manager()
        assert m1 is m2
        
    def test_detection_risk(self):
        from src.realtime.anti_cheat import DetectionRisk
        assert DetectionRisk.SAFE is not None
        assert DetectionRisk.CRITICAL is not None
        
    def test_action_types(self):
        from src.realtime.anti_cheat import ActionType
        assert ActionType.ATTACK is not None
        assert ActionType.BUILD is not None
        
    def test_can_execute(self):
        from src.realtime.anti_cheat import AntiCheatManager, ActionType
        manager = AntiCheatManager()
        
        can_exec, wait_time = manager.can_execute(ActionType.ATTACK)
        assert isinstance(can_exec, bool)
        assert isinstance(wait_time, float)
        
    def test_get_safe_delay(self):
        from src.realtime.anti_cheat import AntiCheatManager, ActionType
        manager = AntiCheatManager()
        
        delay = manager.get_safe_delay(ActionType.ATTACK)
        assert delay > 0
        
    def test_record_action(self):
        from src.realtime.anti_cheat import AntiCheatManager, ActionType
        manager = AntiCheatManager()
        
        manager.record_action(ActionType.ATTACK, success=True)
        stats = manager.get_statistics()
        assert stats["total_actions"] > 0
        
    def test_assess_risk(self):
        from src.realtime.anti_cheat import AntiCheatManager, DetectionRisk
        manager = AntiCheatManager()
        
        risk, factors = manager.assess_risk()
        assert isinstance(risk, DetectionRisk)
        assert isinstance(factors, list)
        
    def test_behavior_profiles(self):
        from src.realtime.anti_cheat import AntiCheatManager
        manager = AntiCheatManager()
        
        manager.set_behavior_profile("casual")
        stats = manager.get_statistics()
        assert stats["active_profile"] == "casual"
        
    def test_fingerprint(self):
        from src.realtime.anti_cheat import AntiCheatManager
        manager = AntiCheatManager()
        
        fp = manager.get_fingerprint()
        assert fp is not None
        assert fp.user_agent is not None


class TestGameLogicEngine:
    """Tests for GameLogicEngine"""
    
    def test_import(self):
        from src.extraction.game_logic import GameLogicEngine, get_game_logic
        assert GameLogicEngine is not None
        
    def test_singleton(self):
        from src.extraction.game_logic import get_game_logic
        g1 = get_game_logic()
        g2 = get_game_logic()
        assert g1 is g2
        
    def test_troop_tiers(self):
        from src.extraction.game_logic import TroopTier
        assert TroopTier.T1 == 1
        assert TroopTier.T5 == 5
        
    def test_combat_types(self):
        from src.extraction.game_logic import CombatType
        assert CombatType.INFANTRY is not None
        assert CombatType.CAVALRY is not None
        
    def test_get_troop_stats(self):
        from src.extraction.game_logic import GameLogicEngine
        engine = GameLogicEngine()
        
        archer = engine.get_troop_stats("archer")
        assert archer is not None
        assert archer.attack > 0
        assert archer.range > 0
        
    def test_combat_calculation(self):
        from src.extraction.game_logic import GameLogicEngine
        engine = GameLogicEngine()
        
        result = engine.calculate_combat(
            attacker_troops={"archer": 10000},
            defender_troops={"warrior": 5000},
        )
        
        assert "winner" in result
        assert "attacker_losses" in result
        assert "defender_losses" in result
        
    def test_npc_attack(self):
        from src.extraction.game_logic import GameLogicEngine
        engine = GameLogicEngine()
        
        result = engine.calculate_npc_attack(
            troops={"archer": 5000},
            npc_level=5,
        )
        
        assert "winner" in result
        
    def test_minimum_troops_for_npc(self):
        from src.extraction.game_logic import GameLogicEngine
        engine = GameLogicEngine()
        
        min_troops = engine.get_minimum_troops_for_npc(5, "archer")
        assert min_troops > 0
        
    def test_resource_production(self):
        from src.extraction.game_logic import GameLogicEngine
        engine = GameLogicEngine()
        
        production = engine.calculate_resource_production(
            buildings={"farm": 9, "sawmill": 9},
            research={},
        )
        
        assert production["food"] > 0
        assert production["wood"] > 0
        
    def test_food_consumption(self):
        from src.extraction.game_logic import GameLogicEngine
        engine = GameLogicEngine()
        
        consumption = engine.calculate_food_consumption({"archer": 10000})
        assert consumption > 0
        
    def test_march_time(self):
        from src.extraction.game_logic import GameLogicEngine
        engine = GameLogicEngine()
        
        time = engine.calculate_march_time(
            troops={"archer": 1000},
            distance=10,
        )
        assert time > 0
        
    def test_edge_case_handler(self):
        from src.extraction.game_logic import GameLogicEngine
        engine = GameLogicEngine()
        
        result = engine.handle_edge_case("negative_resources", {"amount": -100})
        assert result["action"] == "clip_to_zero"
        
    def test_food_flip_setup(self):
        from src.extraction.game_logic import GameLogicEngine
        engine = GameLogicEngine()
        
        result = engine.calculate_food_flip_setup(
            target_food=500000000,
            current_food=100000000,
            production_rate=50000,
        )
        assert "archers_needed" in result


class TestAMFCodec:
    """Tests for AMF Codec"""
    
    def test_import(self):
        from src.realtime.amf_codec import ProtocolCodec, get_protocol_codec
        assert ProtocolCodec is not None
        
    def test_singleton(self):
        from src.realtime.amf_codec import get_protocol_codec
        c1 = get_protocol_codec()
        c2 = get_protocol_codec()
        assert c1 is c2
        
    def test_amf_types(self):
        from src.realtime.amf_codec import AMF0Type, AMF3Type
        assert AMF0Type.STRING == 0x02
        assert AMF3Type.OBJECT == 0x0A
        
    def test_json_codec_encode(self):
        from src.realtime.amf_codec import JSONCodec
        
        data = {"key": "value", "number": 42}
        encoded = JSONCodec.encode(data)
        assert isinstance(encoded, bytes)
        
    def test_json_codec_decode(self):
        from src.realtime.amf_codec import JSONCodec
        
        data = b'{"key":"value","number":42}'
        decoded = JSONCodec.decode(data)
        assert decoded["key"] == "value"
        assert decoded["number"] == 42
        
    def test_xml_codec_encode(self):
        from src.realtime.amf_codec import XMLCodec
        
        data = {"key": "value", "number": 42}
        encoded = XMLCodec.encode(data)
        assert isinstance(encoded, bytes)
        assert b"<key>" in encoded
        
    def test_xml_codec_decode(self):
        from src.realtime.amf_codec import XMLCodec
        
        data = b"<root><key>value</key><number>42</number></root>"
        decoded = XMLCodec.decode(data)
        assert decoded["key"] == "value"
        assert decoded["number"] == 42
        
    def test_format_detection_json(self):
        from src.realtime.amf_codec import ProtocolCodec
        codec = ProtocolCodec()
        
        assert codec.detect_format(b'{"key": "value"}') == "json"
        assert codec.detect_format(b'[1, 2, 3]') == "json"
        
    def test_format_detection_xml(self):
        from src.realtime.amf_codec import ProtocolCodec
        codec = ProtocolCodec()
        
        assert codec.detect_format(b'<root></root>') == "xml"
        assert codec.detect_format(b'<?xml version="1.0"?>') == "xml"
        
    def test_amf_encoder_value(self):
        from src.realtime.amf_codec import AMFEncoder
        encoder = AMFEncoder()
        
        # Encode simple values
        encoded = encoder.encode_value(42, amf_version=0)
        assert isinstance(encoded, bytes)
        assert len(encoded) > 0
        
    def test_amf_encoder_dict(self):
        from src.realtime.amf_codec import AMFEncoder
        encoder = AMFEncoder()
        
        data = {"name": "test", "value": 123}
        encoded = encoder.encode_value(data, amf_version=0)
        assert isinstance(encoded, bytes)
        
    def test_protocol_codec_decode_json(self):
        from src.realtime.amf_codec import ProtocolCodec
        codec = ProtocolCodec()
        
        format_type, data = codec.decode(b'{"test": 123}')
        assert format_type == "json"
        assert data["test"] == 123
        
    def test_protocol_codec_encode(self):
        from src.realtime.amf_codec import ProtocolCodec
        codec = ProtocolCodec()
        
        data = {"command": "attack", "target": 100}
        encoded = codec.encode(data, "json")
        assert isinstance(encoded, bytes)
        
    def test_statistics(self):
        from src.realtime.amf_codec import ProtocolCodec
        codec = ProtocolCodec()
        stats = codec.get_statistics()
        assert "formats_supported" in stats


class TestModuleIntegration:
    """Integration tests for all new modules"""
    
    def test_all_realtime_imports(self):
        from src.realtime import (
            get_auth_manager,
            get_anti_cheat_manager,
            get_protocol_codec,
            AuthState,
            TokenType,
            DetectionRisk,
            ActionType,
        )
        
        assert all([
            get_auth_manager,
            get_anti_cheat_manager,
            get_protocol_codec,
            AuthState,
            TokenType,
            DetectionRisk,
        ])
        
    def test_all_extraction_imports(self):
        from src.extraction import (
            get_game_logic,
            GameLogicEngine,
            TroopStats,
            TroopTier,
            CombatType,
        )
        
        assert all([
            get_game_logic,
            GameLogicEngine,
            TroopStats,
            TroopTier,
            CombatType,
        ])
        
    def test_full_automation_pipeline(self):
        """Test a simulated automation pipeline"""
        from src.realtime import get_auth_manager, get_anti_cheat_manager
        from src.extraction import get_game_logic
        
        auth = get_auth_manager()
        anti_cheat = get_anti_cheat_manager()
        game_logic = get_game_logic()
        
        # Check if can execute attack
        can_attack, wait = anti_cheat.can_execute(
            __import__('src.realtime.anti_cheat', fromlist=['ActionType']).ActionType.ATTACK
        )
        
        # Calculate combat
        result = game_logic.calculate_npc_attack(
            troops={"archer": 10000},
            npc_level=5,
        )
        
        assert "winner" in result
