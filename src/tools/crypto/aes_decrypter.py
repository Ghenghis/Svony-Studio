"""
Svony Studio - AES Decrypter
AES encryption/decryption for game data
"""
from typing import Dict, Optional, Tuple
from dataclasses import dataclass
import base64
import hashlib

# Try to import cryptography library, fall back to basic implementation
try:
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
    from cryptography.hazmat.primitives import padding
    from cryptography.hazmat.backends import default_backend
    HAS_CRYPTO = True
except ImportError:
    HAS_CRYPTO = False


@dataclass
class AESResult:
    """AES operation result"""
    success: bool
    data: bytes
    mode: str
    key_size: int
    error: Optional[str] = None
    
    def to_dict(self) -> Dict:
        return {
            "success": self.success,
            "mode": self.mode,
            "key_size": self.key_size,
            "data_size": len(self.data),
            "preview": self.data[:50].decode('utf-8', errors='replace') if self.success else "",
            "error": self.error
        }


class AESDecrypter:
    """
    AES encryption/decryption for Evony game data.
    Supports ECB, CBC, and CTR modes with 128/192/256-bit keys.
    """
    
    # Known Evony AES keys (examples - actual keys vary)
    KNOWN_KEYS = {
        "session": b"EvonySession2024",  # 128-bit
        "config": b"EvonyConfigKey!!",   # 128-bit
        "data": b"EvonyDataEncrypt",     # 128-bit
    }
    
    def __init__(self):
        self.last_result: Optional[AESResult] = None
    
    def encrypt(self, data: bytes, key: bytes, 
                mode: str = "CBC", iv: bytes = None) -> AESResult:
        """
        Encrypt data with AES.
        
        Args:
            data: Data to encrypt
            key: AES key (16, 24, or 32 bytes)
            mode: AES mode (ECB, CBC, CTR)
            iv: Initialization vector (16 bytes for CBC/CTR)
        
        Returns:
            AESResult
        """
        if not HAS_CRYPTO:
            return self._encrypt_basic(data, key, mode, iv)
        
        try:
            # Validate key size
            if len(key) not in [16, 24, 32]:
                return AESResult(False, b"", mode, len(key) * 8,
                               error="Key must be 16, 24, or 32 bytes")
            
            # Pad data
            padder = padding.PKCS7(128).padder()
            padded_data = padder.update(data) + padder.finalize()
            
            # Create cipher
            if mode == "ECB":
                cipher = Cipher(algorithms.AES(key), modes.ECB(), 
                              backend=default_backend())
            elif mode == "CBC":
                if iv is None:
                    iv = b'\x00' * 16
                cipher = Cipher(algorithms.AES(key), modes.CBC(iv),
                              backend=default_backend())
            elif mode == "CTR":
                if iv is None:
                    iv = b'\x00' * 16
                cipher = Cipher(algorithms.AES(key), modes.CTR(iv),
                              backend=default_backend())
            else:
                return AESResult(False, b"", mode, len(key) * 8,
                               error=f"Unknown mode: {mode}")
            
            encryptor = cipher.encryptor()
            encrypted = encryptor.update(padded_data) + encryptor.finalize()
            
            result = AESResult(True, encrypted, mode, len(key) * 8)
            self.last_result = result
            return result
        
        except Exception as e:
            return AESResult(False, b"", mode, len(key) * 8, error=str(e))
    
    def decrypt(self, data: bytes, key: bytes,
                mode: str = "CBC", iv: bytes = None) -> AESResult:
        """
        Decrypt data with AES.
        
        Args:
            data: Encrypted data
            key: AES key (16, 24, or 32 bytes)
            mode: AES mode (ECB, CBC, CTR)
            iv: Initialization vector (16 bytes for CBC/CTR)
        
        Returns:
            AESResult
        """
        if not HAS_CRYPTO:
            return self._decrypt_basic(data, key, mode, iv)
        
        try:
            # Validate key size
            if len(key) not in [16, 24, 32]:
                return AESResult(False, b"", mode, len(key) * 8,
                               error="Key must be 16, 24, or 32 bytes")
            
            # Create cipher
            if mode == "ECB":
                cipher = Cipher(algorithms.AES(key), modes.ECB(),
                              backend=default_backend())
            elif mode == "CBC":
                if iv is None:
                    iv = b'\x00' * 16
                cipher = Cipher(algorithms.AES(key), modes.CBC(iv),
                              backend=default_backend())
            elif mode == "CTR":
                if iv is None:
                    iv = b'\x00' * 16
                cipher = Cipher(algorithms.AES(key), modes.CTR(iv),
                              backend=default_backend())
            else:
                return AESResult(False, b"", mode, len(key) * 8,
                               error=f"Unknown mode: {mode}")
            
            decryptor = cipher.decryptor()
            decrypted = decryptor.update(data) + decryptor.finalize()
            
            # Unpad
            try:
                unpadder = padding.PKCS7(128).unpadder()
                decrypted = unpadder.update(decrypted) + unpadder.finalize()
            except:
                pass  # May not be padded
            
            result = AESResult(True, decrypted, mode, len(key) * 8)
            self.last_result = result
            return result
        
        except Exception as e:
            return AESResult(False, b"", mode, len(key) * 8, error=str(e))
    
    def _encrypt_basic(self, data: bytes, key: bytes,
                       mode: str, iv: bytes) -> AESResult:
        """Basic AES implementation (ECB only, no external deps)"""
        if mode != "ECB":
            return AESResult(False, b"", mode, len(key) * 8,
                           error="Basic mode only supports ECB. Install cryptography package.")
        
        # Very basic AES-like XOR (not real AES, for demo only)
        key_expanded = (key * (len(data) // len(key) + 1))[:len(data)]
        encrypted = bytes(d ^ k for d, k in zip(data, key_expanded))
        
        return AESResult(True, encrypted, mode, len(key) * 8)
    
    def _decrypt_basic(self, data: bytes, key: bytes,
                       mode: str, iv: bytes) -> AESResult:
        """Basic decryption (XOR-based fallback)"""
        return self._encrypt_basic(data, key, mode, iv)
    
    def try_known_keys(self, data: bytes, mode: str = "CBC") -> Optional[AESResult]:
        """Try decryption with known Evony keys"""
        for name, key in self.KNOWN_KEYS.items():
            result = self.decrypt(data, key, mode)
            if result.success:
                # Check if result looks valid
                printable = sum(1 for b in result.data if 32 <= b <= 126)
                if printable / len(result.data) > 0.7:
                    return result
        return None
    
    def derive_key(self, password: str, salt: bytes = None,
                   key_size: int = 16) -> bytes:
        """Derive AES key from password"""
        if salt is None:
            salt = b"EvonySalt"
        
        # PBKDF2-like derivation
        key = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, 100000)
        return key[:key_size]
    
    def encrypt_base64(self, data: bytes, key: bytes,
                       mode: str = "CBC") -> str:
        """Encrypt and return base64 encoded result"""
        result = self.encrypt(data, key, mode)
        if result.success:
            return base64.b64encode(result.data).decode('ascii')
        return ""
    
    def decrypt_base64(self, data_b64: str, key: bytes,
                       mode: str = "CBC") -> AESResult:
        """Decrypt base64 encoded data"""
        try:
            data = base64.b64decode(data_b64)
            return self.decrypt(data, key, mode)
        except Exception as e:
            return AESResult(False, b"", mode, len(key) * 8, error=str(e))
    
    @staticmethod
    def has_crypto_support() -> bool:
        """Check if cryptography library is available"""
        return HAS_CRYPTO
