"""
Svony Studio - Base64 Tool
Encode/decode Base64 with variants
"""
import base64
from typing import Optional, Tuple
from dataclasses import dataclass


@dataclass
class Base64Result:
    """Base64 operation result"""
    success: bool
    data: bytes
    encoding: str
    error: Optional[str] = None
    
    @property
    def text(self) -> str:
        """Get result as text"""
        try:
            return self.data.decode('utf-8')
        except:
            return self.data.decode('latin-1')
    
    def to_dict(self) -> dict:
        return {
            "success": self.success,
            "encoding": self.encoding,
            "size": len(self.data),
            "preview": self.text[:100] if self.success else "",
            "error": self.error
        }


class Base64Tool:
    """
    Base64 encoding/decoding with support for variants.
    Handles standard, URL-safe, and custom alphabets.
    """
    
    # Standard Base64 alphabet
    STANDARD = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
    
    # URL-safe alphabet
    URL_SAFE = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"
    
    def __init__(self):
        self.last_result: Optional[Base64Result] = None
    
    def encode(self, data: bytes, url_safe: bool = False) -> Base64Result:
        """
        Encode data to Base64.
        
        Args:
            data: Data to encode
            url_safe: Use URL-safe alphabet
        
        Returns:
            Base64Result
        """
        try:
            if url_safe:
                encoded = base64.urlsafe_b64encode(data)
                encoding = "base64-urlsafe"
            else:
                encoded = base64.b64encode(data)
                encoding = "base64-standard"
            
            result = Base64Result(True, encoded, encoding)
            self.last_result = result
            return result
        
        except Exception as e:
            return Base64Result(False, b"", "error", str(e))
    
    def decode(self, data: bytes, url_safe: bool = False) -> Base64Result:
        """
        Decode Base64 data.
        
        Args:
            data: Base64 encoded data
            url_safe: Use URL-safe alphabet
        
        Returns:
            Base64Result
        """
        try:
            # Handle string input
            if isinstance(data, str):
                data = data.encode('ascii')
            
            # Add padding if needed
            padding = 4 - (len(data) % 4)
            if padding != 4:
                data = data + b'=' * padding
            
            if url_safe:
                decoded = base64.urlsafe_b64decode(data)
                encoding = "base64-urlsafe"
            else:
                decoded = base64.b64decode(data)
                encoding = "base64-standard"
            
            result = Base64Result(True, decoded, encoding)
            self.last_result = result
            return result
        
        except Exception as e:
            return Base64Result(False, b"", "error", str(e))
    
    def encode_string(self, text: str, url_safe: bool = False) -> str:
        """Encode string to Base64"""
        result = self.encode(text.encode('utf-8'), url_safe)
        return result.text if result.success else ""
    
    def decode_string(self, b64_text: str, url_safe: bool = False) -> str:
        """Decode Base64 to string"""
        result = self.decode(b64_text.encode('ascii'), url_safe)
        return result.text if result.success else ""
    
    def auto_decode(self, data: bytes) -> Base64Result:
        """Auto-detect and decode Base64"""
        if isinstance(data, str):
            data = data.encode('ascii')
        
        # Try standard first
        result = self.decode(data, url_safe=False)
        if result.success:
            return result
        
        # Try URL-safe
        result = self.decode(data, url_safe=True)
        if result.success:
            return result
        
        return Base64Result(False, b"", "error", "Could not decode as Base64")
    
    def is_base64(self, data: bytes) -> Tuple[bool, str]:
        """Check if data is valid Base64"""
        if isinstance(data, str):
            data = data.encode('ascii')
        
        # Check characters
        valid_standard = all(chr(b) in self.STANDARD + "=" for b in data)
        valid_urlsafe = all(chr(b) in self.URL_SAFE + "=" for b in data)
        
        if not (valid_standard or valid_urlsafe):
            return False, "invalid_chars"
        
        # Try to decode
        try:
            if valid_urlsafe and not valid_standard:
                base64.urlsafe_b64decode(data + b'==')
                return True, "urlsafe"
            else:
                base64.b64decode(data + b'==')
                return True, "standard"
        except:
            return False, "decode_failed"
    
    def encode_chunks(self, data: bytes, chunk_size: int = 76) -> str:
        """Encode with line breaks (MIME style)"""
        encoded = base64.b64encode(data).decode('ascii')
        lines = [encoded[i:i+chunk_size] for i in range(0, len(encoded), chunk_size)]
        return '\n'.join(lines)
    
    def decode_chunks(self, text: str) -> Base64Result:
        """Decode Base64 with line breaks"""
        # Remove all whitespace
        clean = ''.join(text.split())
        return self.decode(clean.encode('ascii'))
    
    def encode_file(self, filepath: str) -> str:
        """Encode file to Base64"""
        with open(filepath, 'rb') as f:
            data = f.read()
        return self.encode(data).text
    
    def decode_to_file(self, b64_data: str, filepath: str):
        """Decode Base64 and save to file"""
        result = self.decode(b64_data.encode('ascii'))
        if result.success:
            with open(filepath, 'wb') as f:
                f.write(result.data)
