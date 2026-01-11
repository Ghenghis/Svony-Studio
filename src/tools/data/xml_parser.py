"""
Svony Studio - XML Parser
Parse and analyze game XML data files
"""
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass
import xml.etree.ElementTree as ET
from pathlib import Path


@dataclass
class XMLNode:
    """Parsed XML node"""
    tag: str
    attribs: Dict[str, str]
    text: str
    children: List['XMLNode']
    
    def to_dict(self) -> Dict:
        result = {"tag": self.tag}
        if self.attribs:
            result["attribs"] = self.attribs
        if self.text and self.text.strip():
            result["text"] = self.text.strip()
        if self.children:
            result["children"] = [c.to_dict() for c in self.children]
        return result
    
    def find(self, tag: str) -> Optional['XMLNode']:
        """Find first child with tag"""
        for child in self.children:
            if child.tag == tag:
                return child
        return None
    
    def find_all(self, tag: str) -> List['XMLNode']:
        """Find all children with tag"""
        return [c for c in self.children if c.tag == tag]
    
    def get(self, attr: str, default: str = "") -> str:
        """Get attribute value"""
        return self.attribs.get(attr, default)


class XMLParser:
    """
    Parse and analyze game XML configuration files.
    Handles troop data, building data, technology trees, etc.
    """
    
    def __init__(self):
        self.parsed_files: Dict[str, XMLNode] = {}
        self.data_cache: Dict[str, Any] = {}
    
    def parse_string(self, xml_string: str, name: str = "data") -> XMLNode:
        """Parse XML from string"""
        root = ET.fromstring(xml_string)
        node = self._element_to_node(root)
        self.parsed_files[name] = node
        return node
    
    def parse_file(self, filepath: str) -> Optional[XMLNode]:
        """Parse XML from file"""
        path = Path(filepath)
        if not path.exists():
            return None
        
        tree = ET.parse(filepath)
        root = tree.getroot()
        node = self._element_to_node(root)
        self.parsed_files[path.stem] = node
        return node
    
    def _element_to_node(self, element: ET.Element) -> XMLNode:
        """Convert ElementTree element to XMLNode"""
        children = [self._element_to_node(child) for child in element]
        return XMLNode(
            tag=element.tag,
            attribs=dict(element.attrib),
            text=element.text or "",
            children=children
        )
    
    def get_parsed(self, name: str) -> Optional[XMLNode]:
        """Get previously parsed XML"""
        return self.parsed_files.get(name)
    
    def xpath_simple(self, node: XMLNode, path: str) -> List[XMLNode]:
        """Simple XPath-like query (tag/tag/tag)"""
        parts = path.strip('/').split('/')
        results = [node]
        
        for part in parts:
            new_results = []
            for n in results:
                new_results.extend(n.find_all(part))
            results = new_results
        
        return results
    
    def to_dict(self, node: XMLNode) -> Dict:
        """Convert node tree to dictionary"""
        return node.to_dict()
    
    def parse_troop_data(self, node: XMLNode) -> List[Dict]:
        """Parse troop data XML format"""
        troops = []
        
        for troop_node in node.find_all("troop"):
            troop = {
                "id": troop_node.get("id"),
                "name": troop_node.get("name"),
                "type": troop_node.get("type"),
            }
            
            # Parse stats
            stats_node = troop_node.find("stats")
            if stats_node:
                troop["attack"] = int(stats_node.get("attack", "0"))
                troop["defense"] = int(stats_node.get("defense", "0"))
                troop["life"] = int(stats_node.get("life", "0"))
                troop["speed"] = int(stats_node.get("speed", "0"))
                troop["range"] = int(stats_node.get("range", "0"))
                troop["load"] = int(stats_node.get("load", "0"))
            
            # Parse cost
            cost_node = troop_node.find("cost")
            if cost_node:
                troop["cost"] = {
                    "food": int(cost_node.get("food", "0")),
                    "lumber": int(cost_node.get("lumber", "0")),
                    "stone": int(cost_node.get("stone", "0")),
                    "iron": int(cost_node.get("iron", "0")),
                }
            
            troops.append(troop)
        
        self.data_cache["troops"] = troops
        return troops
    
    def parse_building_data(self, node: XMLNode) -> List[Dict]:
        """Parse building data XML format"""
        buildings = []
        
        for bldg_node in node.find_all("building"):
            building = {
                "id": bldg_node.get("id"),
                "name": bldg_node.get("name"),
                "category": bldg_node.get("category"),
                "max_level": int(bldg_node.get("maxLevel", "10")),
            }
            
            # Parse levels
            levels = []
            for level_node in bldg_node.find_all("level"):
                level = {
                    "level": int(level_node.get("value", "1")),
                    "food": int(level_node.get("food", "0")),
                    "lumber": int(level_node.get("lumber", "0")),
                    "stone": int(level_node.get("stone", "0")),
                    "iron": int(level_node.get("iron", "0")),
                    "time": int(level_node.get("time", "0")),
                }
                levels.append(level)
            
            building["levels"] = levels
            buildings.append(building)
        
        self.data_cache["buildings"] = buildings
        return buildings
    
    def parse_tech_data(self, node: XMLNode) -> List[Dict]:
        """Parse technology data XML format"""
        techs = []
        
        for tech_node in node.find_all("technology"):
            tech = {
                "id": tech_node.get("id"),
                "name": tech_node.get("name"),
                "category": tech_node.get("category"),
                "max_level": int(tech_node.get("maxLevel", "10")),
            }
            
            # Parse requirements
            req_node = tech_node.find("requirements")
            if req_node:
                tech["requirements"] = {
                    "academy": int(req_node.get("academy", "1")),
                    "prerequisite": req_node.get("prerequisite", ""),
                }
            
            # Parse effects
            effects = []
            for effect_node in tech_node.find_all("effect"):
                effects.append({
                    "type": effect_node.get("type"),
                    "value": effect_node.get("value"),
                    "per_level": effect_node.get("perLevel", "false") == "true"
                })
            tech["effects"] = effects
            
            techs.append(tech)
        
        self.data_cache["technologies"] = techs
        return techs
    
    def search(self, node: XMLNode, attr: str, value: str) -> List[XMLNode]:
        """Search nodes by attribute value"""
        results = []
        
        if node.attribs.get(attr) == value:
            results.append(node)
        
        for child in node.children:
            results.extend(self.search(child, attr, value))
        
        return results
    
    def get_statistics(self) -> Dict:
        """Get parser statistics"""
        return {
            "parsed_files": len(self.parsed_files),
            "cached_data": list(self.data_cache.keys()),
            "files": list(self.parsed_files.keys())
        }
