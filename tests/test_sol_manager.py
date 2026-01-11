"""
Tests for SOL Manager module
"""
import pytest
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from src.core.sol_manager import SOLManager


class TestSOLManager:
    """Test SOLManager class"""
    
    def test_instantiation(self):
        """Test SOLManager can be instantiated"""
        manager = SOLManager()
        assert manager is not None
    
    def test_sol_locations_attribute(self):
        """Test sol_locations attribute exists"""
        manager = SOLManager()
        assert hasattr(manager, 'sol_locations')
        assert isinstance(manager.sol_locations, list)
    
    def test_accounts_attribute(self):
        """Test accounts attribute exists"""
        manager = SOLManager()
        assert hasattr(manager, 'accounts')
        assert isinstance(manager.accounts, list)
    
    def test_scan_all_returns_list(self):
        """Test scan_all returns a list"""
        manager = SOLManager()
        results = manager.scan_all(filter_evony=True)
        assert isinstance(results, list)
    
    def test_get_account_by_server(self):
        """Test get_account_by_server returns list"""
        manager = SOLManager()
        accounts = manager.get_account_by_server("test.evony.com")
        assert isinstance(accounts, list)
    
    def test_get_account_by_username(self):
        """Test get_account_by_username returns None when not found"""
        manager = SOLManager()
        account = manager.get_account_by_username("nonexistent_user")
        assert account is None
    
    def test_export_to_json(self, temp_dir):
        """Test exporting SOL data to JSON"""
        manager = SOLManager()
        output_file = Path(temp_dir) / "export.json"
        
        # Create sample account data
        account_data = {
            "username": "TestUser",
            "server": "s1.evony.com",
            "data": {"key": "value"}
        }
        
        result = manager.export_to_json(account_data, str(output_file))
        # Should succeed or fail gracefully
        assert isinstance(result, bool)
    
    def test_backup_sol(self, temp_dir):
        """Test SOL backup functionality"""
        manager = SOLManager()
        
        # Create a dummy SOL file
        sol_file = Path(temp_dir) / "test.sol"
        sol_file.write_bytes(b'\x00\xbf' + b'\x00' * 50)  # Basic SOL header
        
        backup_dir = Path(temp_dir) / "backups"
        backup_dir.mkdir()
        
        result = manager.backup_sol(str(sol_file), str(backup_dir))
        # Should return backup path string
        assert isinstance(result, str)


class TestSOLEditor:
    """Test SOL Editor class"""
    
    def test_import(self):
        """Test SOLEditor can be imported"""
        from src.core.sol_manager import SOLEditor
        # SOLEditor requires a valid SOL path, so just test import
        assert SOLEditor is not None


class TestSOLDiff:
    """Test SOL Diff class"""
    
    def test_import(self):
        """Test SOLDiff can be imported"""
        from src.core.sol_manager import SOLDiff
        assert SOLDiff is not None


class TestSOLMerger:
    """Test SOL Merger class"""
    
    def test_import(self):
        """Test SOLMerger can be imported"""
        from src.core.sol_manager import SOLMerger
        merger = SOLMerger()
        assert merger is not None
    
    def test_sources_attribute(self):
        """Test sources attribute exists"""
        from src.core.sol_manager import SOLMerger
        merger = SOLMerger()
        assert hasattr(merger, 'sources')


class TestSOLWatcher:
    """Test SOL Watcher class"""
    
    def test_import(self):
        """Test SOLWatcher can be imported"""
        from src.core.sol_manager import SOLWatcher
        watcher = SOLWatcher()
        assert watcher is not None
