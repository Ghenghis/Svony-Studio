"""
Svony Studio - Protocol Codecs
Complete codec suite for reverse engineering and exploitation.

Codecs:
- SOL Codec: Flash SharedObject parser (credentials, state)
- ABC Codec: ActionScript ByteCode manipulation
- RTMP Codec: Real-Time Messaging Protocol
- SWF Codec: SWF file structure parser
"""

__all__ = [
    'SOLCodec', 'SOLObject', 'SOLValue',
    'ABCCodec', 'ABCFile', 'ABCMethod', 'ABCClass',
    'RTMPCodec', 'RTMPMessage', 'RTMPChunk',
    'SWFCodec', 'SWFTag', 'SWFHeader',
    'ProtocolExploiter', 'ExploitResult',
]

def __getattr__(name):
    """Lazy imports"""
    if name in ('SOLCodec', 'SOLObject', 'SOLValue'):
        from .sol_codec import SOLCodec, SOLObject, SOLValue
        return {'SOLCodec': SOLCodec, 'SOLObject': SOLObject, 'SOLValue': SOLValue}[name]
    elif name in ('ABCCodec', 'ABCFile', 'ABCMethod', 'ABCClass'):
        from .abc_codec import ABCCodec, ABCFile, ABCMethod, ABCClass
        return {'ABCCodec': ABCCodec, 'ABCFile': ABCFile, 'ABCMethod': ABCMethod, 'ABCClass': ABCClass}[name]
    elif name in ('RTMPCodec', 'RTMPMessage', 'RTMPChunk'):
        from .rtmp_codec import RTMPCodec, RTMPMessage, RTMPChunk
        return {'RTMPCodec': RTMPCodec, 'RTMPMessage': RTMPMessage, 'RTMPChunk': RTMPChunk}[name]
    elif name in ('SWFCodec', 'SWFTag', 'SWFHeader'):
        from .swf_codec import SWFCodec, SWFTag, SWFHeader
        return {'SWFCodec': SWFCodec, 'SWFTag': SWFTag, 'SWFHeader': SWFHeader}[name]
    elif name in ('ProtocolExploiter', 'ExploitResult'):
        from .protocol_exploiter import ProtocolExploiter, ExploitResult
        return {'ProtocolExploiter': ProtocolExploiter, 'ExploitResult': ExploitResult}[name]
    raise AttributeError(f"module 'codecs' has no attribute '{name}'")
