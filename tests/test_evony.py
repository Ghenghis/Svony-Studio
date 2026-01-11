"""
Tests for the Evony-specific modules
"""
import pytest
from pathlib import Path
from src.evony.class_browser import EvonyClassBrowser, ASClass, get_class_browser
from src.evony.protocol import EvonyProtocol, MessageDirection, get_protocol
from src.evony.bot_scripts import BotScriptEditor, ScriptType, get_script_editor


class TestEvonyClassBrowser:
    """Tests for EvonyClassBrowser"""
    
    def test_singleton(self):
        """Test singleton pattern"""
        browser1 = get_class_browser()
        browser2 = get_class_browser()
        assert browser1 is browser2
    
    def test_parse_class(self, sample_script_file):
        """Test parsing ActionScript class"""
        browser = EvonyClassBrowser()
        browser.load_scripts(str(Path(sample_script_file).parent))
        
        assert len(browser.classes) >= 1
        
        # Find our test class
        test_class = None
        for cls in browser.classes.values():
            if cls.name == "TestClass":
                test_class = cls
                break
        
        assert test_class is not None
        assert test_class.package == "com.evony.test"
        assert test_class.extends == "Sprite"
    
    def test_extract_methods(self, sample_script_file):
        """Test extracting methods from class"""
        browser = EvonyClassBrowser()
        browser.load_scripts(str(Path(sample_script_file).parent))
        
        test_class = None
        for cls in browser.classes.values():
            if cls.name == "TestClass":
                test_class = cls
                break
        
        assert test_class is not None
        method_names = [m.name for m in test_class.methods]
        assert "init" in method_names
        assert "getName" in method_names
    
    def test_extract_properties(self, sample_script_file):
        """Test extracting properties from class"""
        browser = EvonyClassBrowser()
        browser.load_scripts(str(Path(sample_script_file).parent))
        
        test_class = None
        for cls in browser.classes.values():
            if cls.name == "TestClass":
                test_class = cls
                break
        
        assert test_class is not None
        prop_names = [p.name for p in test_class.properties]
        assert "_name" in prop_names
        assert "VERSION" in prop_names
    
    def test_search_classes(self, sample_script_file):
        """Test searching for classes"""
        browser = EvonyClassBrowser()
        browser.load_scripts(str(Path(sample_script_file).parent))
        
        results = browser.search_classes("Test")
        assert len(results) >= 1
    
    def test_get_statistics(self, sample_script_file):
        """Test getting statistics"""
        browser = EvonyClassBrowser()
        browser.load_scripts(str(Path(sample_script_file).parent))
        
        stats = browser.get_statistics()
        assert "total_classes" in stats
        assert "total_methods" in stats
        assert stats["total_classes"] >= 1


class TestEvonyProtocol:
    """Tests for EvonyProtocol"""
    
    def test_singleton(self):
        """Test singleton pattern"""
        proto1 = get_protocol()
        proto2 = get_protocol()
        assert proto1 is proto2
    
    def test_get_command(self):
        """Test getting known command"""
        protocol = EvonyProtocol()
        cmd = protocol.get_command(10001)
        
        assert cmd is not None
        assert cmd.name == "login"
        assert cmd.direction == MessageDirection.CLIENT_TO_SERVER
    
    def test_get_commands_by_category(self):
        """Test getting commands by category"""
        protocol = EvonyProtocol()
        login_cmds = protocol.get_commands_by_category("login")
        
        assert len(login_cmds) >= 1
    
    def test_discover_commands(self, temp_dir):
        """Test discovering commands from scripts"""
        test_file = Path(temp_dir) / "test.as"
        test_file.write_text("sendCommand(99999, data);")
        
        protocol = EvonyProtocol()
        discovered = protocol.discover_commands_from_scripts(temp_dir)
        
        assert len(discovered) >= 1
        assert 99999 in protocol.discovered_commands
    
    def test_get_statistics(self):
        """Test getting protocol statistics"""
        protocol = EvonyProtocol()
        stats = protocol.get_statistics()
        
        assert "known_commands" in stats
        assert "total_commands" in stats
        assert stats["known_commands"] > 0


class TestBotScriptEditor:
    """Tests for BotScriptEditor"""
    
    def test_singleton(self):
        """Test singleton pattern"""
        editor1 = get_script_editor()
        editor2 = get_script_editor()
        assert editor1 is editor2
    
    def test_new_script(self):
        """Test creating new script"""
        editor = BotScriptEditor()
        script = editor.new_script("test_script")
        
        assert script.name == "test_script"
        assert script.script_type == ScriptType.ROBOEVONY
        assert len(script.content) > 0
    
    def test_load_script(self, sample_bot_script):
        """Test loading script from file"""
        editor = BotScriptEditor()
        script = editor.load_script(sample_bot_script)
        
        assert script is not None
        assert script.script_type == ScriptType.ROBOEVONY
    
    def test_validate_script(self, sample_bot_script):
        """Test script validation"""
        editor = BotScriptEditor()
        script = editor.load_script(sample_bot_script)
        
        assert script.is_valid
        assert len(script.errors) == 0
    
    def test_validate_unbalanced_loop(self):
        """Test detecting unbalanced loop"""
        editor = BotScriptEditor()
        script = editor.new_script("test")
        script.content = "loop 5\n  log test\n# missing endloop"
        
        errors = editor.validate(script)
        
        assert len(errors) > 0
        assert any("loop" in e.message.lower() for e in errors)
    
    def test_get_completions(self):
        """Test command completions"""
        editor = BotScriptEditor()
        completions = editor.get_completions("att")
        
        assert "attack" in completions
    
    def test_get_command_help(self):
        """Test getting command help"""
        editor = BotScriptEditor()
        help_info = editor.get_command_help("attack")
        
        assert help_info is not None
        assert help_info.name == "attack"
        assert len(help_info.description) > 0
    
    def test_format_script(self):
        """Test script formatting"""
        editor = BotScriptEditor()
        script = editor.new_script("test")
        script.content = "loop 5\nlog test\nendloop"
        
        formatted = editor.format_script(script)
        
        assert "    log test" in formatted  # Should be indented
