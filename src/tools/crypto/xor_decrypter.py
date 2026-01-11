"""
Svony Studio - XOR Decrypter
XOR encryption/decryption with auto-detection
"""
from typing import List, Tuple, Optional, Dict
from dataclasses import dataclass


@dataclass
class XORResult:
    """XOR operation result"""
    key: int
    data: bytes
    printable_ratio: float
    likely_text: bool
    
    def to_dict(self) -> Dict:
        return {
            "key": f"0x{self.key:02X}",
            "size": len(self.data),
            "printable_ratio": round(self.printable_ratio, 3),
            "likely_text": self.likely_text,
            "preview": self.data[:50].decode('utf-8', errors='replace')
        }


class XORDecrypter:
    """
    XOR encryption/decryption tool.
    Supports single-byte and multi-byte keys with auto-detection.
    """
    
    # Common XOR keys found in Evony
    KNOWN_KEYS = [
        0xAA,  # AMF obfuscation
        0x5A,  # Config encryption
        0xFF,  # Simple inversion
        0x55,  # Alternating pattern
        0x00,  # No-op (passthrough)
    ]
    
    def __init__(self):
        self.last_results: List[XORResult] = []
    
    def encrypt(self, data: bytes, key: int) -> bytes:
        """Encrypt/decrypt data with single-byte XOR key"""
        return bytes(b ^ key for b in data)
    
    def decrypt(self, data: bytes, key: int) -> bytes:
        """Decrypt data with single-byte XOR (same as encrypt for XOR)"""
        return self.encrypt(data, key)
    
    def encrypt_multi(self, data: bytes, key: bytes) -> bytes:
        """Encrypt/decrypt with multi-byte key"""
        key_len = len(key)
        return bytes(data[i] ^ key[i % key_len] for i in range(len(data)))
    
    def decrypt_multi(self, data: bytes, key: bytes) -> bytes:
        """Decrypt with multi-byte key (same as encrypt for XOR)"""
        return self.encrypt_multi(data, key)
    
    def auto_detect_key(self, data: bytes, sample_size: int = 1000) -> List[XORResult]:
        """
        Auto-detect XOR key by trying all single-byte keys.
        Returns results sorted by likelihood of being correct.
        """
        sample = data[:sample_size]
        results = []
        
        for key in range(256):
            decrypted = self.decrypt(sample, key)
            printable = sum(1 for b in decrypted if 32 <= b <= 126 or b in [9, 10, 13])
            ratio = printable / len(decrypted)
            
            result = XORResult(
                key=key,
                data=decrypted,
                printable_ratio=ratio,
                likely_text=ratio > 0.7
            )
            results.append(result)
        
        # Sort by printable ratio
        results.sort(key=lambda r: r.printable_ratio, reverse=True)
        self.last_results = results[:10]  # Keep top 10
        
        return self.last_results
    
    def try_known_keys(self, data: bytes) -> List[XORResult]:
        """Try known Evony XOR keys"""
        results = []
        
        for key in self.KNOWN_KEYS:
            decrypted = self.decrypt(data, key)
            printable = sum(1 for b in decrypted if 32 <= b <= 126 or b in [9, 10, 13])
            ratio = printable / len(decrypted) if decrypted else 0
            
            results.append(XORResult(
                key=key,
                data=decrypted,
                printable_ratio=ratio,
                likely_text=ratio > 0.7
            ))
        
        return results
    
    def frequency_analysis(self, data: bytes) -> Tuple[int, float]:
        """
        Use frequency analysis to detect likely XOR key.
        Assumes plaintext is English-like text.
        """
        # Most common byte in English text is space (0x20)
        # XOR with space gives us the key
        
        # Count byte frequencies
        freq = {}
        for b in data:
            freq[b] = freq.get(b, 0) + 1
        
        # Most frequent byte
        most_frequent = max(freq.keys(), key=lambda k: freq[k])
        
        # Assume most frequent is XOR of space
        likely_key = most_frequent ^ 0x20
        
        # Calculate confidence
        confidence = freq[most_frequent] / len(data)
        
        return likely_key, confidence
    
    def find_repeating_key(self, data: bytes, max_key_length: int = 16) -> Optional[bytes]:
        """
        Try to find repeating XOR key using Kasiski examination.
        """
        # Simplified approach: try different key lengths
        best_key = None
        best_score = 0
        
        for key_len in range(1, min(max_key_length + 1, len(data) // 3)):
            # Extract bytes at each key position
            key = []
            for pos in range(key_len):
                # Get all bytes encrypted with this key byte
                key_bytes = bytes(data[i] for i in range(pos, len(data), key_len))
                
                # Use frequency analysis on each position
                likely_byte, _ = self.frequency_analysis(key_bytes)
                key.append(likely_byte)
            
            # Test this key
            decrypted = self.decrypt_multi(data[:100], bytes(key))
            printable = sum(1 for b in decrypted if 32 <= b <= 126)
            score = printable / len(decrypted)
            
            if score > best_score:
                best_score = score
                best_key = bytes(key)
        
        return best_key if best_score > 0.7 else None
    
    def batch_decrypt(self, data_list: List[bytes], key: int) -> List[bytes]:
        """Decrypt multiple data blocks with same key"""
        return [self.decrypt(d, key) for d in data_list]
    
    @staticmethod
    def is_printable_text(data: bytes, threshold: float = 0.8) -> bool:
        """Check if data looks like printable text"""
        if not data:
            return False
        printable = sum(1 for b in data if 32 <= b <= 126 or b in [9, 10, 13])
        return (printable / len(data)) >= threshold
