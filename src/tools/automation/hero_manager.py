"""
Svony Studio - Hero Manager
Automated hero recruitment, assignment, and leveling
"""
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import threading
import time


class HeroRarity(Enum):
    """Hero rarity levels"""
    COMMON = "common"
    UNCOMMON = "uncommon"
    RARE = "rare"
    EPIC = "epic"
    LEGENDARY = "legendary"
    HISTORIC = "historic"


class HeroRole(Enum):
    """Hero roles"""
    ATTACK = "attack"
    DEFENSE = "defense"
    POLITICS = "politics"
    INTELLIGENCE = "intelligence"
    MAYOR = "mayor"
    IDLE = "idle"


@dataclass
class HeroStats:
    """Hero statistics"""
    attack: int = 0
    defense: int = 0
    politics: int = 0
    intelligence: int = 0
    
    @property
    def total(self) -> int:
        return self.attack + self.defense + self.politics + self.intelligence
    
    @property
    def best_stat(self) -> str:
        stats = {
            "attack": self.attack,
            "defense": self.defense,
            "politics": self.politics,
            "intelligence": self.intelligence
        }
        return max(stats, key=stats.get)
    
    def to_dict(self) -> Dict:
        return {
            "attack": self.attack,
            "defense": self.defense,
            "politics": self.politics,
            "intelligence": self.intelligence,
            "total": self.total
        }


@dataclass
class Hero:
    """Hero data"""
    id: str
    name: str
    level: int
    rarity: HeroRarity
    stats: HeroStats
    role: HeroRole = HeroRole.IDLE
    city_id: Optional[str] = None
    experience: int = 0
    loyalty: int = 100
    is_mayor: bool = False
    equipment: Dict[str, str] = field(default_factory=dict)
    skills: List[str] = field(default_factory=list)
    
    @property
    def power(self) -> int:
        """Calculate hero power rating"""
        base = self.stats.total * self.level
        rarity_mult = {
            HeroRarity.COMMON: 1.0,
            HeroRarity.UNCOMMON: 1.2,
            HeroRarity.RARE: 1.5,
            HeroRarity.EPIC: 2.0,
            HeroRarity.LEGENDARY: 3.0,
            HeroRarity.HISTORIC: 5.0
        }
        return int(base * rarity_mult.get(self.rarity, 1.0))
    
    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "name": self.name,
            "level": self.level,
            "rarity": self.rarity.value,
            "stats": self.stats.to_dict(),
            "role": self.role.value,
            "city": self.city_id,
            "power": self.power,
            "loyalty": self.loyalty,
            "is_mayor": self.is_mayor
        }


@dataclass
class RecruitmentSettings:
    """Hero recruitment settings"""
    min_rarity: HeroRarity = HeroRarity.RARE
    min_attack: int = 0
    min_politics: int = 0
    auto_recruit: bool = False
    gold_limit: int = 100000


class HeroManager:
    """
    Automated hero management system.
    Handles recruitment, assignment, leveling, and optimization.
    """
    
    # Stat thresholds for auto-assignment
    ATTACK_THRESHOLD = 70
    POLITICS_THRESHOLD = 70
    DEFENSE_THRESHOLD = 70
    
    def __init__(self,
                 command_executor=None,
                 on_hero_recruited: Optional[Callable[[Hero], None]] = None,
                 on_hero_assigned: Optional[Callable[[Hero, str], None]] = None):
        self.command_executor = command_executor
        self.on_hero_recruited = on_hero_recruited
        self.on_hero_assigned = on_hero_assigned
        
        self.heroes: Dict[str, Hero] = {}
        self.recruitment_settings = RecruitmentSettings()
        self.city_mayors: Dict[str, str] = {}  # city_id -> hero_id
        
        # Settings
        self.enabled = False
        self.auto_assign = False
        self.auto_level = False
        
        # Thread
        self._manager_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
    
    def start(self):
        """Start hero manager"""
        if self._manager_thread and self._manager_thread.is_alive():
            return
        
        self.enabled = True
        self._stop_event.clear()
        
        self._manager_thread = threading.Thread(
            target=self._manager_loop,
            daemon=True
        )
        self._manager_thread.start()
    
    def stop(self):
        """Stop hero manager"""
        self.enabled = False
        self._stop_event.set()
        
        if self._manager_thread:
            self._manager_thread.join(timeout=5.0)
    
    def _manager_loop(self):
        """Main management loop"""
        while not self._stop_event.is_set():
            # Auto recruitment
            if self.recruitment_settings.auto_recruit:
                self._check_inn_recruitment()
            
            # Auto assignment
            if self.auto_assign:
                self._auto_assign_heroes()
            
            # Auto leveling
            if self.auto_level:
                self._auto_level_heroes()
            
            # Wait before next check
            self._stop_event.wait(30.0)
    
    def _check_inn_recruitment(self):
        """Check inn for good heroes to recruit"""
        # Would query inn and recruit based on settings
        pass
    
    def _auto_assign_heroes(self):
        """Auto-assign idle heroes to optimal roles"""
        idle_heroes = [h for h in self.heroes.values() if h.role == HeroRole.IDLE]
        
        for hero in idle_heroes:
            best_stat = hero.stats.best_stat
            
            if best_stat == "attack" and hero.stats.attack >= self.ATTACK_THRESHOLD:
                self._assign_hero(hero, HeroRole.ATTACK)
            elif best_stat == "politics" and hero.stats.politics >= self.POLITICS_THRESHOLD:
                self._assign_hero(hero, HeroRole.POLITICS)
            elif best_stat == "defense" and hero.stats.defense >= self.DEFENSE_THRESHOLD:
                self._assign_hero(hero, HeroRole.DEFENSE)
    
    def _auto_level_heroes(self):
        """Auto-level heroes that can be upgraded"""
        for hero in self.heroes.values():
            if hero.role != HeroRole.IDLE:
                continue
            
            # Check if can level up
            exp_needed = self._exp_for_level(hero.level + 1)
            if hero.experience >= exp_needed:
                self._level_up_hero(hero)
    
    def _assign_hero(self, hero: Hero, role: HeroRole):
        """Assign hero to role"""
        hero.role = role
        
        if self.on_hero_assigned:
            self.on_hero_assigned(hero, role.value)
    
    def _level_up_hero(self, hero: Hero):
        """Level up a hero"""
        exp_needed = self._exp_for_level(hero.level + 1)
        if hero.experience >= exp_needed:
            hero.level += 1
            hero.experience -= exp_needed
            
            # Boost stats
            hero.stats.attack += 1
            hero.stats.defense += 1
            hero.stats.politics += 1
            hero.stats.intelligence += 1
    
    def _exp_for_level(self, level: int) -> int:
        """Calculate experience needed for level"""
        return level * level * 100
    
    # Public API
    def add_hero(self, hero: Hero):
        """Add a hero to management"""
        self.heroes[hero.id] = hero
    
    def remove_hero(self, hero_id: str):
        """Remove a hero"""
        if hero_id in self.heroes:
            del self.heroes[hero_id]
    
    def get_hero(self, hero_id: str) -> Optional[Hero]:
        """Get hero by ID"""
        return self.heroes.get(hero_id)
    
    def get_heroes_by_role(self, role: HeroRole) -> List[Hero]:
        """Get heroes by role"""
        return [h for h in self.heroes.values() if h.role == role]
    
    def get_best_attack_hero(self) -> Optional[Hero]:
        """Get best attack hero"""
        attack_heroes = sorted(
            self.heroes.values(),
            key=lambda h: h.stats.attack,
            reverse=True
        )
        return attack_heroes[0] if attack_heroes else None
    
    def get_best_politics_hero(self) -> Optional[Hero]:
        """Get best politics hero"""
        politics_heroes = sorted(
            self.heroes.values(),
            key=lambda h: h.stats.politics,
            reverse=True
        )
        return politics_heroes[0] if politics_heroes else None
    
    def assign_mayor(self, city_id: str, hero_id: str) -> bool:
        """Assign hero as city mayor"""
        hero = self.heroes.get(hero_id)
        if not hero:
            return False
        
        # Remove previous mayor
        if city_id in self.city_mayors:
            old_mayor_id = self.city_mayors[city_id]
            old_mayor = self.heroes.get(old_mayor_id)
            if old_mayor:
                old_mayor.is_mayor = False
                old_mayor.city_id = None
                old_mayor.role = HeroRole.IDLE
        
        # Assign new mayor
        hero.is_mayor = True
        hero.city_id = city_id
        hero.role = HeroRole.MAYOR
        self.city_mayors[city_id] = hero_id
        
        if self.command_executor:
            self.command_executor.queue_command(
                "hero.assign",
                target=city_id,
                parameters={"hero_id": hero_id, "role": "mayor"}
            )
        
        return True
    
    def recruit_hero(self, hero_data: Dict) -> Hero:
        """Recruit a new hero"""
        hero_id = f"hero_{int(time.time())}_{len(self.heroes)}"
        
        hero = Hero(
            id=hero_id,
            name=hero_data.get("name", "Unknown"),
            level=hero_data.get("level", 1),
            rarity=HeroRarity(hero_data.get("rarity", "common")),
            stats=HeroStats(
                attack=hero_data.get("attack", 50),
                defense=hero_data.get("defense", 50),
                politics=hero_data.get("politics", 50),
                intelligence=hero_data.get("intelligence", 50)
            )
        )
        
        self.heroes[hero_id] = hero
        
        if self.on_hero_recruited:
            self.on_hero_recruited(hero)
        
        return hero
    
    def fire_hero(self, hero_id: str) -> bool:
        """Fire (dismiss) a hero"""
        hero = self.heroes.get(hero_id)
        if not hero:
            return False
        
        # Remove as mayor if applicable
        if hero.is_mayor and hero.city_id:
            if hero.city_id in self.city_mayors:
                del self.city_mayors[hero.city_id]
        
        del self.heroes[hero_id]
        
        if self.command_executor:
            self.command_executor.queue_command(
                "hero.fire",
                parameters={"hero_id": hero_id}
            )
        
        return True
    
    def get_all_heroes(self) -> List[Dict]:
        """Get all heroes"""
        return [h.to_dict() for h in self.heroes.values()]
    
    def get_stats(self) -> Dict:
        """Get hero manager statistics"""
        heroes = list(self.heroes.values())
        
        return {
            "enabled": self.enabled,
            "total_heroes": len(heroes),
            "by_role": {
                role.value: len([h for h in heroes if h.role == role])
                for role in HeroRole
            },
            "by_rarity": {
                rarity.value: len([h for h in heroes if h.rarity == rarity])
                for rarity in HeroRarity
            },
            "total_power": sum(h.power for h in heroes),
            "avg_level": sum(h.level for h in heroes) / len(heroes) if heroes else 0,
            "mayors_assigned": len(self.city_mayors),
            "auto_assign": self.auto_assign,
            "auto_level": self.auto_level
        }
    
    def get_recommendations(self) -> List[Dict]:
        """Get hero management recommendations"""
        recommendations = []
        
        # Check for idle high-stat heroes
        for hero in self.heroes.values():
            if hero.role == HeroRole.IDLE:
                if hero.stats.attack >= 80:
                    recommendations.append({
                        "hero": hero.name,
                        "action": "Assign to army",
                        "reason": f"High attack ({hero.stats.attack})"
                    })
                elif hero.stats.politics >= 80:
                    recommendations.append({
                        "hero": hero.name,
                        "action": "Assign as mayor",
                        "reason": f"High politics ({hero.stats.politics})"
                    })
        
        # Check for low loyalty
        for hero in self.heroes.values():
            if hero.loyalty < 50:
                recommendations.append({
                    "hero": hero.name,
                    "action": "Increase loyalty",
                    "reason": f"Low loyalty ({hero.loyalty})"
                })
        
        return recommendations
