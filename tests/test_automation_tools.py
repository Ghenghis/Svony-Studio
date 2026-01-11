"""
Tests for Automation Tools
Tests command executor, city manager, army automation, and related tools
"""
import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestCommandExecutor:
    """Tests for CommandExecutor"""
    
    def test_import(self):
        """Test that CommandExecutor can be imported"""
        from src.tools.automation.command_executor import CommandExecutor
        executor = CommandExecutor()
        assert executor is not None


class TestCityManager:
    """Tests for CityManager"""
    
    def test_import(self):
        """Test that CityManager can be imported"""
        from src.tools.automation.city_manager import CityManager
        manager = CityManager()
        assert manager is not None


class TestArmyAutomation:
    """Tests for ArmyAutomation"""
    
    def test_import(self):
        """Test that ArmyAutomation can be imported"""
        from src.tools.automation.army_automation import ArmyAutomation
        army = ArmyAutomation()
        assert army is not None
    
    def test_initial_state(self):
        """Test initial state has no active marches"""
        from src.tools.automation.army_automation import ArmyAutomation
        army = ArmyAutomation()
        count = army.get_march_count()
        assert count == 0
    
    def test_get_statistics(self):
        """Test getting army statistics"""
        from src.tools.automation.army_automation import ArmyAutomation
        army = ArmyAutomation()
        stats = army.get_statistics()
        assert isinstance(stats, dict)
        assert "active_marches" in stats


class TestNPCFarmer:
    """Tests for NPCFarmer"""
    
    def test_import(self):
        """Test that NPCFarmer can be imported"""
        from src.tools.automation.npc_farmer import NPCFarmer
        farmer = NPCFarmer()
        assert farmer is not None


class TestResourceManager:
    """Tests for ResourceManager"""
    
    def test_import(self):
        """Test that ResourceManager can be imported"""
        from src.tools.automation.resource_manager import ResourceManager
        manager = ResourceManager()
        assert manager is not None


class TestHeroManager:
    """Tests for HeroManager"""
    
    def test_import(self):
        """Test that HeroManager can be imported"""
        from src.tools.automation.hero_manager import HeroManager
        manager = HeroManager()
        assert manager is not None


class TestEventLogger:
    """Tests for EventLogger"""
    
    def test_import(self):
        """Test that EventLogger can be imported"""
        from src.tools.automation.event_logger import EventLogger
        logger = EventLogger()
        assert logger is not None


class TestSessionManager:
    """Tests for SessionManager"""
    
    def test_import(self):
        """Test that SessionManager can be imported"""
        from src.tools.automation.session_manager import SessionManager
        manager = SessionManager()
        assert manager is not None


class TestPresetManager:
    """Tests for PresetManager"""
    
    def test_import(self):
        """Test that PresetManager can be imported"""
        from src.tools.automation.preset_manager import PresetManager
        manager = PresetManager()
        assert manager is not None
