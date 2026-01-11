"""
Tests for Data Tools
Tests calculators, parsers, and data analysis tools
"""
import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestTroopCalculator:
    """Tests for TroopCalculator"""
    
    def test_import(self):
        """Test that TroopCalculator can be imported"""
        from src.tools.data.troop_calculator import TroopCalculator
        calc = TroopCalculator()
        assert calc is not None


class TestBuildingCalculator:
    """Tests for BuildingCalculator"""
    
    def test_import(self):
        """Test that BuildingCalculator can be imported"""
        from src.tools.data.building_calculator import BuildingCalculator
        calc = BuildingCalculator()
        assert calc is not None


class TestBattleSimulator:
    """Tests for BattleSimulator"""
    
    def test_import(self):
        """Test that BattleSimulator can be imported"""
        from src.tools.data.battle_simulator import BattleSimulator
        sim = BattleSimulator()
        assert sim is not None


class TestMarchCalculator:
    """Tests for MarchCalculator"""
    
    def test_import(self):
        """Test that MarchCalculator can be imported"""
        from src.tools.data.march_calculator import MarchCalculator
        calc = MarchCalculator()
        assert calc is not None


class TestXMLParser:
    """Tests for XMLParser"""
    
    def test_import(self):
        """Test that XMLParser can be imported"""
        from src.tools.data.xml_parser import XMLParser
        parser = XMLParser()
        assert parser is not None
