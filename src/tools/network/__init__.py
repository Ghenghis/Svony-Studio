"""
Svony Studio - Network Tools
AMF decoder, traffic sniffer, packet replayer, and protocol analysis

Lazy imports to prevent startup delays.
"""

__all__ = [
    'AMFDecoder', 'AMFEncoder', 'TrafficSniffer', 'PacketReplayer',
    'ServerSimulator', 'ConnectionLogger'
]

def __getattr__(name):
    """Lazy import classes"""
    if name in ('AMFDecoder', 'AMFEncoder'):
        from .amf_decoder import AMFDecoder, AMFEncoder
        return AMFDecoder if name == 'AMFDecoder' else AMFEncoder
    elif name == 'TrafficSniffer':
        from .traffic_sniffer import TrafficSniffer
        return TrafficSniffer
    elif name == 'PacketReplayer':
        from .packet_replayer import PacketReplayer
        return PacketReplayer
    elif name == 'ServerSimulator':
        from .server_simulator import ServerSimulator
        return ServerSimulator
    elif name == 'ConnectionLogger':
        from .connection_logger import ConnectionLogger
        return ConnectionLogger
    raise AttributeError(f"module 'network' has no attribute '{name}'")
