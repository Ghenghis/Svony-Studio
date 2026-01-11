"""
Svony Studio - Hash Calculator
Calculate various hashes for data verification and analysis
"""
import hashlib
import hmac
from typing import Dict, List, Optional
from dataclasses import dataclass


@dataclass
class HashResult:
    """Hash calculation result"""
    algorithm: str
    hash_value: str
    input_size: int
    
    def to_dict(self) -> Dict:
        return {
            "algorithm": self.algorithm,
            "hash": self.hash_value,
            "input_size": self.input_size
        }


class HashCalculator:
    """
    Calculate various hash values for data.
    Supports MD5, SHA-1, SHA-256, SHA-512, and HMAC variants.
    """
    
    ALGORITHMS = ["md5", "sha1", "sha256", "sha384", "sha512"]
    
    def __init__(self):
        self.results: Dict[str, HashResult] = {}
    
    def hash(self, data: bytes, algorithm: str = "sha256") -> HashResult:
        """
        Calculate hash of data.
        
        Args:
            data: Data to hash
            algorithm: Hash algorithm (md5, sha1, sha256, sha384, sha512)
        
        Returns:
            HashResult
        """
        algorithm = algorithm.lower()
        
        if algorithm not in self.ALGORITHMS:
            raise ValueError(f"Unknown algorithm: {algorithm}")
        
        h = hashlib.new(algorithm)
        h.update(data)
        hash_value = h.hexdigest()
        
        result = HashResult(
            algorithm=algorithm,
            hash_value=hash_value,
            input_size=len(data)
        )
        
        self.results[algorithm] = result
        return result
    
    def hash_all(self, data: bytes) -> Dict[str, HashResult]:
        """Calculate all supported hashes"""
        results = {}
        for algo in self.ALGORITHMS:
            results[algo] = self.hash(data, algo)
        return results
    
    def hash_file(self, filepath: str, algorithm: str = "sha256") -> HashResult:
        """Calculate hash of file"""
        h = hashlib.new(algorithm.lower())
        size = 0
        
        with open(filepath, 'rb') as f:
            while chunk := f.read(8192):
                h.update(chunk)
                size += len(chunk)
        
        return HashResult(
            algorithm=algorithm.lower(),
            hash_value=h.hexdigest(),
            input_size=size
        )
    
    def hmac_hash(self, data: bytes, key: bytes, 
                  algorithm: str = "sha256") -> HashResult:
        """
        Calculate HMAC hash.
        
        Args:
            data: Data to hash
            key: HMAC key
            algorithm: Hash algorithm
        
        Returns:
            HashResult
        """
        h = hmac.new(key, data, algorithm.lower())
        
        return HashResult(
            algorithm=f"hmac-{algorithm.lower()}",
            hash_value=h.hexdigest(),
            input_size=len(data)
        )
    
    def verify(self, data: bytes, expected_hash: str,
               algorithm: str = "sha256") -> bool:
        """Verify data matches expected hash"""
        result = self.hash(data, algorithm)
        return result.hash_value.lower() == expected_hash.lower()
    
    def verify_file(self, filepath: str, expected_hash: str,
                    algorithm: str = "sha256") -> bool:
        """Verify file matches expected hash"""
        result = self.hash_file(filepath, algorithm)
        return result.hash_value.lower() == expected_hash.lower()
    
    def compare(self, data1: bytes, data2: bytes) -> Dict:
        """Compare hashes of two data blocks"""
        results = {}
        
        for algo in self.ALGORITHMS:
            h1 = self.hash(data1, algo)
            h2 = self.hash(data2, algo)
            results[algo] = {
                "hash1": h1.hash_value,
                "hash2": h2.hash_value,
                "match": h1.hash_value == h2.hash_value
            }
        
        return results
    
    @staticmethod
    def md5(data: bytes) -> str:
        """Quick MD5 hash"""
        return hashlib.md5(data).hexdigest()
    
    @staticmethod
    def sha1(data: bytes) -> str:
        """Quick SHA-1 hash"""
        return hashlib.sha1(data).hexdigest()
    
    @staticmethod
    def sha256(data: bytes) -> str:
        """Quick SHA-256 hash"""
        return hashlib.sha256(data).hexdigest()
    
    @staticmethod
    def sha512(data: bytes) -> str:
        """Quick SHA-512 hash"""
        return hashlib.sha512(data).hexdigest()
    
    def crc32(self, data: bytes) -> int:
        """Calculate CRC32 checksum"""
        import zlib
        return zlib.crc32(data) & 0xffffffff
    
    def adler32(self, data: bytes) -> int:
        """Calculate Adler-32 checksum"""
        import zlib
        return zlib.adler32(data) & 0xffffffff
    
    def password_hash(self, password: str, salt: str = "") -> str:
        """
        Hash password with salt (for testing/analysis, not production).
        """
        salted = f"{salt}{password}".encode('utf-8')
        return hashlib.sha256(salted).hexdigest()
    
    def detect_hash_type(self, hash_string: str) -> List[str]:
        """Detect possible hash types based on length"""
        length = len(hash_string)
        
        possibilities = []
        
        if length == 32:
            possibilities.append("MD5")
        if length == 40:
            possibilities.append("SHA-1")
        if length == 56:
            possibilities.append("SHA-224")
        if length == 64:
            possibilities.append("SHA-256")
        if length == 96:
            possibilities.append("SHA-384")
        if length == 128:
            possibilities.append("SHA-512")
        
        # Check if it's hex
        try:
            int(hash_string, 16)
        except ValueError:
            possibilities = [f"{p} (not valid hex)" for p in possibilities]
        
        return possibilities if possibilities else ["Unknown hash type"]
    
    def batch_hash(self, data_list: List[bytes], 
                   algorithm: str = "sha256") -> List[HashResult]:
        """Hash multiple data blocks"""
        return [self.hash(data, algorithm) for data in data_list]
