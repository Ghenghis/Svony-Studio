"""
Tests for the CodeSearchEngine module
"""
import pytest
from pathlib import Path
from src.core.search import (
    CodeSearchEngine, SearchQuery, SearchType, 
    EvonyCodeAnalyzer, get_search_engine
)


class TestCodeSearchEngine:
    """Tests for CodeSearchEngine"""
    
    def test_singleton(self):
        """Test singleton pattern"""
        engine1 = get_search_engine()
        engine2 = get_search_engine()
        assert engine1 is engine2
    
    def test_search_text(self, temp_dir):
        """Test basic text search"""
        # Create test file
        test_file = Path(temp_dir) / "test.as"
        test_file.write_text("function sendCommand(id) { return id; }")
        
        engine = CodeSearchEngine()
        results = engine.search_text("sendCommand", temp_dir)
        
        assert len(results) == 1
        assert results[0].match_text == "sendCommand"
        assert results[0].line_number == 1
    
    def test_search_regex(self, temp_dir):
        """Test regex search"""
        test_file = Path(temp_dir) / "test.as"
        test_file.write_text("var url = 'http://evony.com/api';\nvar url2 = 'https://test.com';")
        
        engine = CodeSearchEngine()
        results = engine.search_regex(r'https?://[^\s\']+', temp_dir)
        
        assert len(results) == 2
    
    def test_search_case_insensitive(self, temp_dir):
        """Test case-insensitive search"""
        test_file = Path(temp_dir) / "test.as"
        test_file.write_text("SharedObject.getLocal('config');\nsharedobject.getlocal('test');")
        
        engine = CodeSearchEngine()
        query = SearchQuery(pattern="sharedobject", case_sensitive=False)
        engine.search_dirs = [Path(temp_dir)]
        results = engine.search(query)
        
        assert len(results) == 2
    
    def test_search_with_context(self, temp_dir):
        """Test search with context lines"""
        test_file = Path(temp_dir) / "test.as"
        test_file.write_text("line1\nline2\nTARGET\nline4\nline5")
        
        engine = CodeSearchEngine()
        query = SearchQuery(pattern="TARGET", include_context=True, context_lines=2)
        engine.search_dirs = [Path(temp_dir)]
        results = engine.search(query)
        
        assert len(results) == 1
        assert len(results[0].context_before) == 2
        assert len(results[0].context_after) == 2
    
    def test_search_preset(self, temp_dir):
        """Test preset search patterns"""
        test_file = Path(temp_dir) / "test.as"
        test_file.write_text("var so = SharedObject.getLocal('config');")
        
        engine = CodeSearchEngine()
        results = engine.search_preset("sharedobject", temp_dir)
        
        assert len(results) >= 1
    
    def test_max_results(self, temp_dir):
        """Test max results limit"""
        test_file = Path(temp_dir) / "test.as"
        test_file.write_text("\n".join(["match"] * 100))
        
        engine = CodeSearchEngine()
        query = SearchQuery(pattern="match", max_results=10)
        engine.search_dirs = [Path(temp_dir)]
        results = engine.search(query)
        
        assert len(results) == 10


class TestEvonyCodeAnalyzer:
    """Tests for EvonyCodeAnalyzer"""
    
    def test_find_endpoints(self, temp_dir):
        """Test finding network endpoints"""
        test_file = Path(temp_dir) / "test.as"
        test_file.write_text("var api = 'http://api.evony.com/v1';\nvar ws = 'ws://socket.evony.com';")
        
        analyzer = EvonyCodeAnalyzer()
        endpoints = analyzer.find_all_endpoints(temp_dir)
        
        assert len(endpoints) >= 1
    
    def test_find_sharedobjects(self, temp_dir):
        """Test finding SharedObject usage"""
        test_file = Path(temp_dir) / "test.as"
        test_file.write_text("""
            var so = SharedObject.getLocal('config');
            so.data['username'] = 'test';
            so.flush();
        """)
        
        analyzer = EvonyCodeAnalyzer()
        results = analyzer.find_sharedobjects(temp_dir)
        
        assert len(results) >= 1
