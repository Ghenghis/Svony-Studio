"""
Tests for Real-Time RE Automation Module
"""
import pytest
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestKeyVault:
    """Tests for KeyVault"""
    
    def test_import(self):
        """Test KeyVault can be imported"""
        from src.realtime.key_vault import KeyVault, get_key_vault
        assert KeyVault is not None
        
    def test_singleton(self):
        """Test singleton pattern"""
        from src.realtime.key_vault import get_key_vault
        v1 = get_key_vault()
        v2 = get_key_vault()
        assert v1 is v2
        
    def test_key_type(self):
        """Test KeyType enum"""
        from src.realtime.key_vault import KeyType
        assert KeyType.XOR is not None
        assert KeyType.AES_256 is not None
        assert KeyType.BLOWFISH is not None
        
    def test_key_source(self):
        """Test KeySource enum"""
        from src.realtime.key_vault import KeySource
        assert KeySource.EVONY_CLIENT is not None
        assert KeySource.AUTOEVONY is not None
        
    def test_create_key(self):
        """Test creating a key"""
        from src.realtime.key_vault import KeyVault, KeyType, KeySource
        vault = KeyVault()
        
        key = vault.create_key(
            key_type=KeyType.XOR,
            key_bytes=b"test_key_12345",
            source=KeySource.MANUAL,
            description="Test XOR key",
        )
        
        assert key is not None
        assert key.key_type == KeyType.XOR
        
    def test_add_and_get_key(self):
        """Test adding and retrieving keys"""
        from src.realtime.key_vault import KeyVault, CryptoKey, KeyType, KeySource
        vault = KeyVault()
        
        key = CryptoKey(
            key_id="test_key_001",
            key_type=KeyType.AES_256,
            key_data=b"0123456789abcdef0123456789abcdef",
            source=KeySource.EVONY_CLIENT,
        )
        
        vault.add_key(key)
        retrieved = vault.get_key("test_key_001")
        
        assert retrieved is not None
        assert retrieved.key_data == key.key_data
        
    def test_get_key_by_type(self):
        """Test getting key by type"""
        from src.realtime.key_vault import KeyVault, KeyType, KeySource
        vault = KeyVault()
        
        vault.create_key(KeyType.BLOWFISH, b"bf_key_test", KeySource.AUTOEVONY)
        
        key = vault.get_key_by_type(KeyType.BLOWFISH)
        assert key is not None
        assert key.key_type == KeyType.BLOWFISH
        
    def test_statistics(self):
        """Test vault statistics"""
        from src.realtime.key_vault import KeyVault
        vault = KeyVault()
        stats = vault.get_statistics()
        
        assert "total_keys" in stats
        assert "by_type" in stats


class TestCryptoEngine:
    """Tests for CryptoEngine"""
    
    def test_import(self):
        """Test CryptoEngine can be imported"""
        from src.realtime.crypto_engine import CryptoEngine, get_crypto_engine
        assert CryptoEngine is not None
        
    def test_singleton(self):
        """Test singleton pattern"""
        from src.realtime.crypto_engine import get_crypto_engine
        e1 = get_crypto_engine()
        e2 = get_crypto_engine()
        assert e1 is e2
        
    def test_cipher_type(self):
        """Test CipherType enum"""
        from src.realtime.crypto_engine import CipherType
        assert CipherType.XOR is not None
        assert CipherType.AES_256_CBC is not None
        assert CipherType.BLOWFISH_CBC is not None
        
    def test_xor_encrypt_decrypt(self):
        """Test XOR encryption/decryption"""
        from src.realtime.crypto_engine import CryptoEngine, CipherType
        engine = CryptoEngine()
        
        plaintext = b"Hello, Evony!"
        key = b"secret"
        
        encrypted = engine.encrypt(plaintext, key, CipherType.XOR)
        assert encrypted.success
        assert encrypted.data != plaintext
        
        decrypted = engine.decrypt(encrypted.data, key, CipherType.XOR)
        assert decrypted.success
        assert decrypted.data == plaintext
        
    def test_hash(self):
        """Test hashing"""
        from src.realtime.crypto_engine import CryptoEngine, CipherType
        engine = CryptoEngine()
        
        result = engine.hash(b"password", CipherType.SHA256)
        assert result.success
        assert len(result.data) == 32  # SHA256 is 32 bytes
        
    def test_detect_cipher(self):
        """Test cipher detection"""
        from src.realtime.crypto_engine import CryptoEngine, CipherType
        engine = CryptoEngine()
        
        # 16-byte aligned data suggests AES
        aes_like = b"0" * 32
        detected = engine.detect_cipher(aes_like)
        assert detected == CipherType.AES_256_CBC
        
        # 8-byte aligned (but not 16) suggests Blowfish
        bf_like = b"0" * 24
        detected = engine.detect_cipher(bf_like)
        assert detected == CipherType.BLOWFISH_CBC
        
    def test_statistics(self):
        """Test engine statistics"""
        from src.realtime.crypto_engine import CryptoEngine
        engine = CryptoEngine()
        stats = engine.get_statistics()
        
        assert "encryptions" in stats
        assert "decryptions" in stats


class TestActionRecorder:
    """Tests for ActionRecorder"""
    
    def test_import(self):
        """Test ActionRecorder can be imported"""
        from src.realtime.action_recorder import ActionRecorder, get_action_recorder
        assert ActionRecorder is not None
        
    def test_singleton(self):
        """Test singleton pattern"""
        from src.realtime.action_recorder import get_action_recorder
        r1 = get_action_recorder()
        r2 = get_action_recorder()
        assert r1 is r2
        
    def test_action_type(self):
        """Test ActionType enum"""
        from src.realtime.action_recorder import ActionType
        assert ActionType.CLICK is not None
        assert ActionType.TEXT_INPUT is not None
        assert ActionType.COMMAND is not None
        
    def test_start_stop_recording(self):
        """Test starting and stopping recording"""
        from src.realtime.action_recorder import ActionRecorder
        recorder = ActionRecorder()
        
        session = recorder.start_recording("Test Session")
        assert session is not None
        assert recorder.is_recording
        
        stopped = recorder.stop_recording()
        assert stopped is not None
        assert not recorder.is_recording
        
    def test_record_click(self):
        """Test recording a click"""
        from src.realtime.action_recorder import ActionRecorder
        recorder = ActionRecorder()
        
        recorder.start_recording("Click Test")
        
        action = recorder.record_click("btnAttack", 100, 200)
        assert action is not None
        assert action.target == "btnAttack"
        assert action.coordinates == (100, 200)
        
        recorder.stop_recording()
        
    def test_record_input(self):
        """Test recording text input"""
        from src.realtime.action_recorder import ActionRecorder
        recorder = ActionRecorder()
        
        recorder.start_recording("Input Test")
        
        action = recorder.record_input("txtUsername", "player1")
        assert action is not None
        assert action.value == "player1"
        
        recorder.stop_recording()
        
    def test_record_command(self):
        """Test recording a command"""
        from src.realtime.action_recorder import ActionRecorder
        recorder = ActionRecorder()
        
        recorder.start_recording("Command Test")
        
        action = recorder.record_command("attack", {"target": [123, 456]})
        assert action is not None
        assert action.value == "attack"
        
        recorder.stop_recording()
        
    def test_export_to_script(self):
        """Test exporting to script"""
        from src.realtime.action_recorder import ActionRecorder
        recorder = ActionRecorder()
        
        session = recorder.start_recording("Script Test")
        recorder.record_click("btn1", 10, 20)
        recorder.record_input("txt1", "value")
        recorder.stop_recording()
        
        script = recorder.export_to_script(session.session_id)
        assert script is not None
        assert "click" in script
        assert "input" in script
        
    def test_statistics(self):
        """Test recorder statistics"""
        from src.realtime.action_recorder import ActionRecorder
        recorder = ActionRecorder()
        stats = recorder.get_statistics()
        
        assert "state" in stats
        assert "total_sessions" in stats


class TestRealtimeModuleIntegration:
    """Integration tests for realtime module"""
    
    def test_all_imports(self):
        """Test all realtime module exports"""
        from src.realtime import (
            KeyVault,
            CryptoKey,
            KeyType,
            get_key_vault,
            CryptoEngine,
            CipherType,
            get_crypto_engine,
            ActionRecorder,
            RecordedAction,
            ActionType,
            get_action_recorder,
        )
        
        assert all([
            KeyVault, CryptoKey, KeyType, get_key_vault,
            CryptoEngine, CipherType, get_crypto_engine,
            ActionRecorder, RecordedAction, ActionType, get_action_recorder,
        ])
        
    def test_key_vault_with_crypto_engine(self):
        """Test using key vault with crypto engine"""
        from src.realtime import (
            get_key_vault, get_crypto_engine,
            KeyType, KeySource, CipherType
        )
        
        vault = get_key_vault()
        engine = get_crypto_engine()
        
        # Create a key
        key = vault.create_key(
            key_type=KeyType.XOR,
            key_bytes=b"integration_test_key",
            source=KeySource.MANUAL,
        )
        
        # Use the key for encryption
        plaintext = b"Test message for encryption"
        encrypted = engine.encrypt(plaintext, key.key_data, CipherType.XOR)
        
        assert encrypted.success
        
        # Decrypt with same key
        decrypted = engine.decrypt(encrypted.data, key.key_data, CipherType.XOR)
        
        assert decrypted.success
        assert decrypted.data == plaintext
        
    def test_recording_with_packets(self):
        """Test recording packets"""
        from src.realtime import get_action_recorder, ActionType
        
        recorder = get_action_recorder()
        
        recorder.start_recording("Packet Recording")
        
        # Simulate packet capture
        recorder.record_packet("out", b"\x00\x03AMF_DATA", {"cmd": "login"})
        recorder.record_packet("in", b"\x00\x03RESPONSE", {"status": "ok"})
        
        session = recorder.stop_recording()
        
        assert session.action_count >= 2
