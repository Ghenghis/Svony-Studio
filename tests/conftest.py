"""
Pytest configuration and fixtures for Svony Studio tests
"""
import pytest
import sys
import os
import tempfile
import shutil
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

# Global timeout for all tests - 5 seconds max
def pytest_collection_modifyitems(items):
    for item in items:
        item.add_marker(pytest.mark.timeout(5))


@pytest.fixture
def temp_dir():
    """Create a temporary directory for tests"""
    tmp = tempfile.mkdtemp(prefix="svony_test_")
    yield tmp
    shutil.rmtree(tmp, ignore_errors=True)


@pytest.fixture
def sample_project(temp_dir):
    """Create a sample project structure"""
    project_dir = Path(temp_dir) / "test_project"
    project_dir.mkdir()
    
    # Create subdirectories
    (project_dir / "swf").mkdir()
    (project_dir / "scripts").mkdir()
    (project_dir / "assets").mkdir()
    (project_dir / "patches").mkdir()
    
    # Create project file
    project_file = project_dir / "test_project.svony"
    project_file.write_text('{"name": "test_project", "version": "1.0"}')
    
    return str(project_dir)


@pytest.fixture
def sample_script_file(temp_dir):
    """Create a sample ActionScript file"""
    script = Path(temp_dir) / "TestClass.as"
    script.write_text('''
package com.evony.test {
    import flash.display.Sprite;
    
    public class TestClass extends Sprite {
        private var _name:String = "test";
        public static const VERSION:int = 1;
        
        public function TestClass() {
            init();
        }
        
        private function init():void {
            trace("Initialized");
        }
        
        public function getName():String {
            return _name;
        }
    }
}
''')
    return str(script)


@pytest.fixture
def sample_bot_script(temp_dir):
    """Create a sample bot script"""
    script = Path(temp_dir) / "test.bot"
    script.write_text('''# Test Bot Script
set target = 100,200
set troops = warrior:1000

label main
    log Starting attack
    scout $target
    wait 10
    attack $target $troops
    wait 300
    goto main
''')
    return str(script)


@pytest.fixture
def mock_sol_data():
    """Sample SOL account data"""
    return {
        "username": "TestUser",
        "password_hash": "abc123",
        "server": "s1.evony.com",
        "player_id": 12345,
        "cc2": "verification_token",
        "last_login": "2025-01-01T00:00:00"
    }
