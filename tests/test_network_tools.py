"""
Tests for Network Tools
Tests AMF decoder, traffic sniffer, packet replayer, and server simulator
"""
import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestAMFDecoder:
    """Tests for AMF encoding/decoding"""
    
    def test_import(self):
        """Test that AMFDecoder can be imported"""
        from src.tools.network.amf_decoder import AMFDecoder
        decoder = AMFDecoder()
        assert decoder is not None


class TestTrafficSniffer:
    """Tests for TrafficSniffer"""
    
    def test_import(self):
        """Test that TrafficSniffer can be imported"""
        from src.tools.network.traffic_sniffer import TrafficSniffer
        sniffer = TrafficSniffer()
        assert sniffer is not None


class TestPacketReplayer:
    """Tests for PacketReplayer"""
    
    def test_import(self):
        """Test that PacketReplayer can be imported"""
        from src.tools.network.packet_replayer import PacketReplayer
        replayer = PacketReplayer()
        assert replayer is not None


class TestServerSimulator:
    """Tests for ServerSimulator"""
    
    def test_import(self):
        """Test that ServerSimulator can be imported"""
        from src.tools.network.server_simulator import ServerSimulator
        sim = ServerSimulator()
        assert sim is not None


class TestConnectionLogger:
    """Tests for ConnectionLogger"""
    
    def test_import(self):
        """Test that ConnectionLogger can be imported"""
        from src.tools.network.connection_logger import ConnectionLogger
        logger = ConnectionLogger()
        assert logger is not None
