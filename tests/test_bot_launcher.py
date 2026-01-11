"""
Tests for the Bot Launcher module
"""
import pytest
from pathlib import Path
from src.core.bot_launcher import BotLauncher, TorNode, get_bot_launcher


class TestTorNode:
    """Tests for TorNode"""
    
    def test_default_values(self):
        """Test default node values"""
        node = TorNode(port=9000)
        
        assert node.port == 9000
        assert node.max_accounts == 10
        assert len(node.assigned_accounts) == 0
    
    def test_available_slots(self):
        """Test available slots calculation"""
        node = TorNode(port=9000)
        node.assigned_accounts = ["acc1", "acc2", "acc3"]
        
        assert node.available_slots == 7
    
    def test_is_full(self):
        """Test full node detection"""
        node = TorNode(port=9000, max_accounts=3)
        node.assigned_accounts = ["acc1", "acc2", "acc3"]
        
        assert node.is_full


class TestBotLauncher:
    """Tests for BotLauncher"""
    
    def test_singleton(self):
        """Test singleton pattern"""
        bl1 = get_bot_launcher()
        bl2 = get_bot_launcher()
        assert bl1 is bl2
    
    def test_assign_port(self, temp_dir):
        """Test port assignment"""
        # Create launcher with temp config
        from src.core.path_manager import PathManager
        config_file = Path(temp_dir) / "path_config.json"
        pm = PathManager(config_file=config_file)
        
        launcher = BotLauncher(path_manager=pm)
        launcher._get_assignments_file = lambda: Path(temp_dir) / "assignments.json"
        
        port1 = launcher.assign_port("account1")
        port2 = launcher.assign_port("account2")
        
        assert launcher.PORT_START <= port1 <= launcher.PORT_END
        assert port1 == port2  # Same node until full
    
    def test_assign_port_existing(self, temp_dir):
        """Test assigning port to existing account"""
        from src.core.path_manager import PathManager
        config_file = Path(temp_dir) / "path_config.json"
        pm = PathManager(config_file=config_file)
        
        launcher = BotLauncher(path_manager=pm)
        launcher._get_assignments_file = lambda: Path(temp_dir) / "assignments.json"
        
        port1 = launcher.assign_port("test_account")
        port2 = launcher.assign_port("test_account")
        
        assert port1 == port2  # Same account should get same port
    
    def test_get_node_for_account(self, temp_dir):
        """Test getting node number for account"""
        from src.core.path_manager import PathManager
        config_file = Path(temp_dir) / "path_config.json"
        pm = PathManager(config_file=config_file)
        
        launcher = BotLauncher(path_manager=pm)
        launcher._get_assignments_file = lambda: Path(temp_dir) / "assignments.json"
        
        node_num, port = launcher.get_node_for_account("test_account")
        
        assert node_num >= 1
        assert launcher.PORT_START <= port <= launcher.PORT_END
    
    def test_get_status(self, temp_dir):
        """Test getting launcher status"""
        from src.core.path_manager import PathManager
        config_file = Path(temp_dir) / "path_config.json"
        pm = PathManager(config_file=config_file)
        
        launcher = BotLauncher(path_manager=pm)
        launcher._get_assignments_file = lambda: Path(temp_dir) / "assignments.json"
        
        status = launcher.get_status()
        
        assert "total_accounts" in status
        assert "accounts_assigned" in status
        assert "nodes_in_use" in status
        assert "port_range" in status
    
    def test_reset_assignments(self, temp_dir):
        """Test resetting assignments"""
        from src.core.path_manager import PathManager
        config_file = Path(temp_dir) / "path_config.json"
        pm = PathManager(config_file=config_file)
        
        launcher = BotLauncher(path_manager=pm)
        launcher._get_assignments_file = lambda: Path(temp_dir) / "assignments.json"
        
        launcher.assign_port("account1")
        launcher.assign_port("account2")
        
        launcher.reset_assignments()
        
        assert len(launcher.account_assignments) == 0
        assert len(launcher.nodes) == 0
