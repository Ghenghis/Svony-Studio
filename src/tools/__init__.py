"""
Svony Studio - Tools Package
Reverse engineering, network, automation, crypto, and data tools

Use lazy imports to avoid circular dependencies and startup delays.
Import specific tools directly when needed:
    from src.tools.network.amf_decoder import AMFDecoder
"""

__all__ = ['network', 'automation', 'reverse_engineering', 'crypto', 'data']

def __getattr__(name):
    """Lazy import submodules"""
    if name == 'network':
        from . import network
        return network
    elif name == 'automation':
        from . import automation
        return automation
    elif name == 'reverse_engineering':
        from . import reverse_engineering
        return reverse_engineering
    elif name == 'crypto':
        from . import crypto
        return crypto
    elif name == 'data':
        from . import data
        return data
    raise AttributeError(f"module 'tools' has no attribute '{name}'")
