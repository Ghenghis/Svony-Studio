"""
Svony Studio - Crypto Tools
Encryption, decryption, and hashing utilities

Lazy imports to prevent startup delays.
"""

__all__ = [
    'XORDecrypter', 'UniversalDecryptor',
    'AESDecrypter', 'HashCalculator', 'Base64Tool'
]

def __getattr__(name):
    """Lazy import classes"""
    if name == 'XORDecrypter':
        from .xor_decrypter import XORDecrypter
        return XORDecrypter
    elif name == 'UniversalDecryptor':
        from .universal_decryptor import UniversalDecryptor
        return UniversalDecryptor
    elif name == 'AESDecrypter':
        from .aes_decrypter import AESDecrypter
        return AESDecrypter
    elif name == 'HashCalculator':
        from .hash_calculator import HashCalculator
        return HashCalculator
    elif name == 'Base64Tool':
        from .base64_tool import Base64Tool
        return Base64Tool
    raise AttributeError(f"module 'crypto' has no attribute '{name}'")
