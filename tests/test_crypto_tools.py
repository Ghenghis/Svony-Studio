"""
Tests for Crypto Tools
Tests XOR decrypter, AES decrypter, hash calculator, and Base64 tool
"""
import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestXORDecrypter:
    """Tests for XOR encryption/decryption"""
    
    def test_import(self):
        """Test that XORDecrypter can be imported"""
        from src.tools.crypto.xor_decrypter import XORDecrypter
        decrypter = XORDecrypter()
        assert decrypter is not None
    


class TestUniversalDecryptor:
    """Tests for UniversalDecryptor"""
    
    def test_import(self):
        """Test that UniversalDecryptor can be imported"""
        from src.tools.crypto.universal_decryptor import UniversalDecryptor
        decryptor = UniversalDecryptor()
        assert decryptor is not None


class TestAESDecrypter:
    """Tests for AES encryption/decryption"""
    
    def test_import(self):
        """Test that AESDecrypter can be imported"""
        from src.tools.crypto.aes_decrypter import AESDecrypter
        decrypter = AESDecrypter()
        assert decrypter is not None


class TestHashCalculator:
    """Tests for HashCalculator"""
    
    def test_import(self):
        """Test that HashCalculator can be imported"""
        from src.tools.crypto.hash_calculator import HashCalculator
        calc = HashCalculator()
        assert calc is not None
    
    def test_md5_hash(self):
        """Test MD5 hash calculation"""
        from src.tools.crypto.hash_calculator import HashCalculator
        calc = HashCalculator()
        result = calc.md5(b"test")
        assert len(result) == 32  # MD5 produces 32 hex chars
    
    def test_sha256_hash(self):
        """Test SHA256 hash calculation"""
        from src.tools.crypto.hash_calculator import HashCalculator
        calc = HashCalculator()
        result = calc.sha256(b"test")
        assert len(result) == 64  # SHA256 produces 64 hex chars
    
    def test_hash_known_value(self):
        """Test hash against known value"""
        from src.tools.crypto.hash_calculator import HashCalculator
        calc = HashCalculator()
        # MD5 of "test" is well known
        result = calc.md5(b"test")
        assert result == "098f6bcd4621d373cade4e832627b4f6"


class TestBase64Tool:
    """Tests for Base64 encoding/decoding"""
    
    def test_import(self):
        """Test that Base64Tool can be imported"""
        from src.tools.crypto.base64_tool import Base64Tool
        tool = Base64Tool()
        assert tool is not None
    
    def test_encode_returns_result(self):
        """Test Base64 encoding returns a result"""
        from src.tools.crypto.base64_tool import Base64Tool
        tool = Base64Tool()
        result = tool.encode(b"Hello")
        # Returns a result object with data attribute
        assert result is not None
        assert hasattr(result, 'data') or isinstance(result, (str, bytes))
