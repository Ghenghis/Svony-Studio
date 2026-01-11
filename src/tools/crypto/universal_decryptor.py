"""
Svony Studio - Universal Decryptor
Auto-detect and decrypt various encryption schemes
"""
import base64
import hashlib
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from enum import Enum


class EncryptionType(Enum):
    """Detected encryption types"""
    NONE = "none"
    XOR_SINGLE = "xor_single"
    XOR_MULTI = "xor_multi"
    BASE64 = "base64"
    HEX = "hex"
    AES = "aes"
    BLOWFISH = "blowfish"
    ROT13 = "rot13"
    UNKNOWN = "unknown"


@dataclass
class DecryptionResult:
    """Result of decryption attempt"""
    encryption_type: EncryptionType
    success: bool
    decrypted_data: bytes
    key_used: Any
    confidence: float
    message: str
    
    def to_dict(self) -> Dict:
        return {
            "type": self.encryption_type.value,
            "success": self.success,
            "confidence": round(self.confidence, 3),
            "key": str(self.key_used) if self.key_used else None,
            "data_size": len(self.decrypted_data),
            "preview": self.decrypted_data[:100].decode('utf-8', errors='replace'),
            "message": self.message
        }


class UniversalDecryptor:
    """
    Universal decryptor that auto-detects encryption and attempts decryption.
    Tries multiple methods and returns best results.
    """
    
    # Known encryption keys for Evony
    KNOWN_KEYS = {
        "xor_amf": 0xAA,
        "xor_config": 0x5A,
        "aes_session": b"EvonySecret2024!",
        "blowfish": b"evony_bf_key",
    }
    
    def __init__(self):
        self.results: List[DecryptionResult] = []
    
    def decrypt(self, data: bytes, try_all: bool = True) -> List[DecryptionResult]:
        """
        Attempt to decrypt data using various methods.
        
        Args:
            data: Encrypted data
            try_all: If True, try all methods. If False, stop on first success.
        
        Returns:
            List of decryption results sorted by confidence
        """
        self.results = []
        
        # Try each method
        methods = [
            self._try_base64,
            self._try_hex,
            self._try_xor_known_keys,
            self._try_xor_auto,
            self._try_rot13,
        ]
        
        for method in methods:
            result = method(data)
            if result:
                self.results.append(result)
                if result.success and not try_all:
                    break
        
        # Sort by confidence
        self.results.sort(key=lambda r: r.confidence, reverse=True)
        
        return self.results
    
    def _try_base64(self, data: bytes) -> Optional[DecryptionResult]:
        """Try Base64 decoding"""
        try:
            # Check if it looks like base64
            if isinstance(data, bytes):
                text = data.decode('ascii', errors='strict')
            else:
                text = data
            
            # Base64 should only contain valid characters
            import re
            if not re.match(r'^[A-Za-z0-9+/=]+$', text.strip()):
                return None
            
            decoded = base64.b64decode(text)
            
            # Check if result looks valid
            printable = sum(1 for b in decoded if 32 <= b <= 126 or b in [9, 10, 13])
            ratio = printable / len(decoded) if decoded else 0
            
            return DecryptionResult(
                encryption_type=EncryptionType.BASE64,
                success=ratio > 0.5,
                decrypted_data=decoded,
                key_used=None,
                confidence=ratio,
                message="Base64 decoded successfully"
            )
        except:
            return None
    
    def _try_hex(self, data: bytes) -> Optional[DecryptionResult]:
        """Try hex decoding"""
        try:
            if isinstance(data, bytes):
                text = data.decode('ascii', errors='strict')
            else:
                text = data
            
            # Remove common hex prefixes and separators
            text = text.replace('0x', '').replace(' ', '').replace('-', '')
            
            # Check if it looks like hex
            import re
            if not re.match(r'^[A-Fa-f0-9]+$', text):
                return None
            
            if len(text) % 2 != 0:
                return None
            
            decoded = bytes.fromhex(text)
            
            printable = sum(1 for b in decoded if 32 <= b <= 126 or b in [9, 10, 13])
            ratio = printable / len(decoded) if decoded else 0
            
            return DecryptionResult(
                encryption_type=EncryptionType.HEX,
                success=ratio > 0.5,
                decrypted_data=decoded,
                key_used=None,
                confidence=ratio,
                message="Hex decoded successfully"
            )
        except:
            return None
    
    def _try_xor_known_keys(self, data: bytes) -> Optional[DecryptionResult]:
        """Try XOR with known keys"""
        best_result = None
        best_confidence = 0
        
        for name, key in self.KNOWN_KEYS.items():
            if not name.startswith("xor_"):
                continue
            
            if isinstance(key, int):
                decrypted = bytes(b ^ key for b in data)
            else:
                continue
            
            printable = sum(1 for b in decrypted if 32 <= b <= 126 or b in [9, 10, 13])
            ratio = printable / len(decrypted) if decrypted else 0
            
            if ratio > best_confidence:
                best_confidence = ratio
                best_result = DecryptionResult(
                    encryption_type=EncryptionType.XOR_SINGLE,
                    success=ratio > 0.7,
                    decrypted_data=decrypted,
                    key_used=f"0x{key:02X} ({name})",
                    confidence=ratio,
                    message=f"XOR decrypted with {name}"
                )
        
        return best_result
    
    def _try_xor_auto(self, data: bytes) -> Optional[DecryptionResult]:
        """Try XOR with auto-detected key"""
        best_result = None
        best_confidence = 0
        
        # Try all single-byte keys
        for key in range(256):
            decrypted = bytes(b ^ key for b in data[:500])
            
            printable = sum(1 for b in decrypted if 32 <= b <= 126 or b in [9, 10, 13])
            ratio = printable / len(decrypted) if decrypted else 0
            
            if ratio > best_confidence:
                best_confidence = ratio
                # Decrypt full data with best key
                full_decrypted = bytes(b ^ key for b in data)
                best_result = DecryptionResult(
                    encryption_type=EncryptionType.XOR_SINGLE,
                    success=ratio > 0.7,
                    decrypted_data=full_decrypted,
                    key_used=f"0x{key:02X}",
                    confidence=ratio,
                    message=f"XOR auto-detected key: 0x{key:02X}"
                )
        
        return best_result
    
    def _try_rot13(self, data: bytes) -> Optional[DecryptionResult]:
        """Try ROT13 decoding"""
        try:
            if isinstance(data, bytes):
                text = data.decode('ascii', errors='strict')
            else:
                text = data
            
            # Check if mostly alphabetic
            alpha = sum(1 for c in text if c.isalpha())
            if alpha / len(text) < 0.5:
                return None
            
            # Apply ROT13
            result = []
            for c in text:
                if 'a' <= c <= 'z':
                    result.append(chr((ord(c) - ord('a') + 13) % 26 + ord('a')))
                elif 'A' <= c <= 'Z':
                    result.append(chr((ord(c) - ord('A') + 13) % 26 + ord('A')))
                else:
                    result.append(c)
            
            decoded = ''.join(result).encode('utf-8')
            
            return DecryptionResult(
                encryption_type=EncryptionType.ROT13,
                success=True,
                decrypted_data=decoded,
                key_used="ROT13",
                confidence=0.5,  # ROT13 always "works" but may not be correct
                message="ROT13 applied"
            )
        except:
            return None
    
    def detect_encryption_type(self, data: bytes) -> EncryptionType:
        """Detect the likely encryption type without decrypting"""
        # Check for patterns
        if isinstance(data, bytes):
            try:
                text = data.decode('ascii')
                
                # Base64 pattern
                import re
                if re.match(r'^[A-Za-z0-9+/=]+$', text.strip()):
                    return EncryptionType.BASE64
                
                # Hex pattern
                if re.match(r'^[A-Fa-f0-9]+$', text.replace(' ', '')):
                    return EncryptionType.HEX
            except:
                pass
        
        # Check byte distribution
        byte_freq = {}
        for b in data:
            byte_freq[b] = byte_freq.get(b, 0) + 1
        
        unique_bytes = len(byte_freq)
        
        # XOR typically preserves some patterns
        if unique_bytes < 100:
            return EncryptionType.XOR_SINGLE
        
        # High entropy suggests stronger encryption
        if unique_bytes > 200:
            return EncryptionType.AES
        
        return EncryptionType.UNKNOWN
    
    def get_best_result(self) -> Optional[DecryptionResult]:
        """Get the best decryption result"""
        if not self.results:
            return None
        return self.results[0] if self.results[0].success else None
    
    def hash_data(self, data: bytes) -> Dict[str, str]:
        """Calculate various hashes of data"""
        return {
            "md5": hashlib.md5(data).hexdigest(),
            "sha1": hashlib.sha1(data).hexdigest(),
            "sha256": hashlib.sha256(data).hexdigest(),
        }
