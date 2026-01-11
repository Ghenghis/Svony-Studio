"""
Integration tests for Evony-specific modules - tests real implementations
"""
import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from src.evony.class_browser import EvonyClassBrowser, ASClass, get_class_browser
from src.evony.protocol import EvonyProtocol, ProtocolMessage, MessageDirection
from src.evony.bot_scripts import BotScriptEditor, BotScript, ScriptType, get_script_editor


class TestClassBrowserIntegration:
    """Integration tests for Class Browser"""
    
    def test_singleton_pattern(self):
        """Test class browser singleton"""
        cb1 = get_class_browser()
        cb2 = get_class_browser()
        assert cb1 is cb2
    
    def test_browser_instantiation(self):
        """Test browser can be instantiated"""
        browser = EvonyClassBrowser()
        assert browser is not None
    
    def test_classes_attribute(self):
        """Test classes attribute exists"""
        browser = EvonyClassBrowser()
        assert hasattr(browser, 'classes')


class TestProtocolIntegration:
    """Integration tests for Protocol module"""
    
    def test_singleton_pattern(self):
        """Test protocol singleton"""
        from src.evony.protocol import get_protocol
        p1 = get_protocol()
        p2 = get_protocol()
        assert p1 is p2
    
    def test_protocol_instantiation(self):
        """Test protocol can be instantiated"""
        protocol = EvonyProtocol()
        assert protocol is not None
    
    def test_message_direction_enum(self):
        """Test MessageDirection enum values"""
        assert MessageDirection.CLIENT_TO_SERVER is not None
        assert MessageDirection.SERVER_TO_CLIENT is not None


class TestBotScriptEditorIntegration:
    """Integration tests for Bot Script Editor"""
    
    def test_singleton_pattern(self):
        """Test script editor singleton"""
        se1 = get_script_editor()
        se2 = get_script_editor()
        assert se1 is se2
    
    def test_editor_instantiation(self):
        """Test editor can be instantiated"""
        editor = BotScriptEditor()
        assert editor is not None
    
    def test_script_type_enum(self):
        """Test ScriptType enum values"""
        assert ScriptType.ROBOEVONY is not None
