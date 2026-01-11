"""
Tests for Project module
"""
import pytest
import json
import os
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))
from src.core.project import SvonyProject


class TestSvonyProject:
    """Test SvonyProject class"""
    
    def test_instantiation(self):
        """Test SvonyProject can be instantiated"""
        project = SvonyProject()
        assert project is not None
    
    def test_attributes_exist(self):
        """Test required attributes exist"""
        project = SvonyProject()
        assert hasattr(project, 'path')
        assert hasattr(project, 'name')
        assert hasattr(project, 'description')
        assert hasattr(project, 'swf_files')
    
    def test_create_project(self, temp_dir):
        """Test creating a new project"""
        project = SvonyProject()
        result = project.create(temp_dir, "TestProject")
        
        assert result is not None
        assert project.name == "TestProject"
        assert project.path == temp_dir
    
    def test_project_file_created(self, temp_dir):
        """Test project file is created on disk"""
        project = SvonyProject()
        project.create(temp_dir, "TestProject")
        
        project_file = Path(temp_dir) / "project.svony"
        assert project_file.exists()
    
    def test_get_project_tree(self, temp_dir):
        """Test get_project_tree returns dict"""
        project = SvonyProject()
        project.create(temp_dir, "TreeTest")
        
        tree = project.get_project_tree()
        assert isinstance(tree, dict)
        assert 'name' in tree
    
    def test_add_bot_script(self, temp_dir):
        """Test adding bot script"""
        project = SvonyProject()
        project.create(temp_dir, "BotTest")
        
        result = project.add_bot_script("# test script", "test_bot")
        assert isinstance(result, str)


class TestProjectConstants:
    """Test project constants"""
    
    def test_project_version(self):
        """Test PROJECT_VERSION constant exists"""
        assert hasattr(SvonyProject, 'PROJECT_VERSION')
        assert SvonyProject.PROJECT_VERSION is not None
