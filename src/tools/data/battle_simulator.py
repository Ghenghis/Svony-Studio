"""
Svony Studio - Battle Simulator
Simulate battles between armies to predict outcomes
"""
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
import random
import math


class BattleType(Enum):
    """Types of battles"""
    FIELD = "field"       # Open field battle
    SIEGE = "siege"       # Attacking city
    DEFENSE = "defense"   # Defending city
    NPC = "npc"          # NPC attack
    VALLEY = "valley"    # Valley capture


class TroopClass(Enum):
    """Troop class categories"""
    INFANTRY = "infantry"
    RANGED = "ranged"
    CAVALRY = "cavalry"
    SIEGE = "siege"
    TRANSPORT = "transport"


@dataclass
class TroopUnit:
    """Single troop type in battle"""
    name: str
    count: int
    attack: int
    defense: int
    life: int
    speed: int
    range: int
    troop_class: TroopClass
    
    @property
    def total_attack(self) -> int:
        return self.attack * self.count
    
    @property
    def total_defense(self) -> int:
        return self.defense * self.count
    
    @property
    def total_life(self) -> int:
        return self.life * self.count


@dataclass
class Army:
    """Army composition for battle"""
    name: str
    troops: List[TroopUnit] = field(default_factory=list)
    hero_attack: int = 0
    hero_defense: int = 0
    research_attack_bonus: float = 0.0
    research_defense_bonus: float = 0.0
    wall_defense: int = 0  # For defenders
    
    @property
    def total_attack(self) -> int:
        base = sum(t.total_attack for t in self.troops)
        hero_bonus = base * (self.hero_attack / 100)
        research_bonus = base * self.research_attack_bonus
        return int(base + hero_bonus + research_bonus)
    
    @property
    def total_defense(self) -> int:
        base = sum(t.total_defense for t in self.troops)
        hero_bonus = base * (self.hero_defense / 100)
        research_bonus = base * self.research_defense_bonus
        wall_bonus = self.wall_defense
        return int(base + hero_bonus + research_bonus + wall_bonus)
    
    @property
    def total_life(self) -> int:
        return sum(t.total_life for t in self.troops)
    
    @property
    def total_troops(self) -> int:
        return sum(t.count for t in self.troops)
    
    def to_dict(self) -> Dict:
        return {
            "name": self.name,
            "troops": self.total_troops,
            "attack": self.total_attack,
            "defense": self.total_defense,
            "life": self.total_life
        }


@dataclass
class BattleRound:
    """Single round of battle"""
    round_number: int
    attacker_damage: int
    defender_damage: int
    attacker_losses: Dict[str, int]
    defender_losses: Dict[str, int]


@dataclass
class BattleResult:
    """Battle simulation result"""
    winner: str  # "attacker" or "defender"
    attacker_army: str
    defender_army: str
    rounds: int
    attacker_losses: Dict[str, int]
    defender_losses: Dict[str, int]
    attacker_remaining: Dict[str, int]
    defender_remaining: Dict[str, int]
    loot: Dict[str, int]
    round_details: List[BattleRound] = field(default_factory=list)
    
    @property
    def attacker_loss_percent(self) -> float:
        total_lost = sum(self.attacker_losses.values())
        total_remain = sum(self.attacker_remaining.values())
        if total_lost + total_remain == 0:
            return 0
        return total_lost / (total_lost + total_remain) * 100
    
    @property
    def defender_loss_percent(self) -> float:
        total_lost = sum(self.defender_losses.values())
        total_remain = sum(self.defender_remaining.values())
        if total_lost + total_remain == 0:
            return 0
        return total_lost / (total_lost + total_remain) * 100
    
    def to_dict(self) -> Dict:
        return {
            "winner": self.winner,
            "rounds": self.rounds,
            "attacker": {
                "army": self.attacker_army,
                "losses": self.attacker_losses,
                "loss_percent": f"{self.attacker_loss_percent:.1f}%",
                "remaining": self.attacker_remaining
            },
            "defender": {
                "army": self.defender_army,
                "losses": self.defender_losses,
                "loss_percent": f"{self.defender_loss_percent:.1f}%",
                "remaining": self.defender_remaining
            },
            "loot": self.loot
        }


# Troop base stats
TROOP_STATS = {
    "worker": {"attack": 5, "defense": 5, "life": 20, "speed": 180, "range": 20, "class": TroopClass.TRANSPORT},
    "warrior": {"attack": 50, "defense": 50, "life": 100, "speed": 200, "range": 20, "class": TroopClass.INFANTRY},
    "scout": {"attack": 20, "defense": 20, "life": 50, "speed": 3000, "range": 20, "class": TroopClass.CAVALRY},
    "pikeman": {"attack": 150, "defense": 150, "life": 200, "speed": 300, "range": 20, "class": TroopClass.INFANTRY},
    "swordsman": {"attack": 200, "defense": 180, "life": 250, "speed": 275, "range": 20, "class": TroopClass.INFANTRY},
    "archer": {"attack": 120, "defense": 50, "life": 100, "speed": 250, "range": 1200, "class": TroopClass.RANGED},
    "cavalry": {"attack": 250, "defense": 180, "life": 300, "speed": 1000, "range": 20, "class": TroopClass.CAVALRY},
    "cataphract": {"attack": 350, "defense": 350, "life": 500, "speed": 750, "range": 20, "class": TroopClass.CAVALRY},
    "transporter": {"attack": 10, "defense": 10, "life": 100, "speed": 150, "range": 20, "class": TroopClass.TRANSPORT},
    "ballista": {"attack": 450, "defense": 160, "life": 320, "speed": 100, "range": 1400, "class": TroopClass.SIEGE},
    "ram": {"attack": 200, "defense": 300, "life": 600, "speed": 120, "range": 20, "class": TroopClass.SIEGE},
    "catapult": {"attack": 600, "defense": 200, "life": 480, "speed": 80, "range": 1500, "class": TroopClass.SIEGE},
}


class BattleSimulator:
    """
    Simulate battles between armies.
    Uses simplified combat mechanics based on Evony formula.
    """
    
    MAX_ROUNDS = 100
    RANGED_ADVANTAGE = 1.2  # Ranged bonus in first rounds
    CAVALRY_VS_RANGED = 1.3  # Cavalry bonus vs ranged
    INFANTRY_VS_CAVALRY = 1.2  # Infantry bonus vs cavalry
    SIEGE_VS_WALLS = 2.0  # Siege bonus vs walls
    
    def __init__(self):
        self.last_result: Optional[BattleResult] = None
    
    def create_army(self, name: str, troops: Dict[str, int],
                   hero_attack: int = 0, hero_defense: int = 0,
                   research_attack: float = 0.0, research_defense: float = 0.0,
                   wall_defense: int = 0) -> Army:
        """Create an army from troop counts"""
        army = Army(
            name=name,
            hero_attack=hero_attack,
            hero_defense=hero_defense,
            research_attack_bonus=research_attack,
            research_defense_bonus=research_defense,
            wall_defense=wall_defense
        )
        
        for troop_name, count in troops.items():
            if count <= 0:
                continue
            
            stats = TROOP_STATS.get(troop_name)
            if not stats:
                continue
            
            unit = TroopUnit(
                name=troop_name,
                count=count,
                attack=stats["attack"],
                defense=stats["defense"],
                life=stats["life"],
                speed=stats["speed"],
                range=stats["range"],
                troop_class=stats["class"]
            )
            army.troops.append(unit)
        
        return army
    
    def simulate(self, attacker: Army, defender: Army,
                battle_type: BattleType = BattleType.FIELD) -> BattleResult:
        """
        Simulate a battle between two armies.
        
        Args:
            attacker: Attacking army
            defender: Defending army
            battle_type: Type of battle
        
        Returns:
            BattleResult with outcome details
        """
        # Copy troop counts (so we don't modify originals)
        atk_counts = {t.name: t.count for t in attacker.troops}
        def_counts = {t.name: t.count for t in defender.troops}
        
        atk_initial = atk_counts.copy()
        def_initial = def_counts.copy()
        
        rounds = []
        round_num = 0
        
        while round_num < self.MAX_ROUNDS:
            round_num += 1
            
            # Check if either side has no troops
            atk_total = sum(atk_counts.values())
            def_total = sum(def_counts.values())
            
            if atk_total <= 0 or def_total <= 0:
                break
            
            # Calculate damage
            atk_damage = self._calculate_damage(
                attacker, defender, atk_counts, def_counts,
                battle_type, round_num, is_attacker=True
            )
            def_damage = self._calculate_damage(
                defender, attacker, def_counts, atk_counts,
                battle_type, round_num, is_attacker=False
            )
            
            # Apply damage
            atk_losses = self._apply_damage(def_damage, attacker.troops, atk_counts)
            def_losses = self._apply_damage(atk_damage, defender.troops, def_counts)
            
            rounds.append(BattleRound(
                round_number=round_num,
                attacker_damage=atk_damage,
                defender_damage=def_damage,
                attacker_losses=atk_losses,
                defender_losses=def_losses
            ))
        
        # Determine winner
        atk_remaining = sum(atk_counts.values())
        def_remaining = sum(def_counts.values())
        
        if atk_remaining > def_remaining:
            winner = "attacker"
        elif def_remaining > atk_remaining:
            winner = "defender"
        else:
            winner = "draw"
        
        # Calculate losses
        atk_losses = {k: atk_initial.get(k, 0) - atk_counts.get(k, 0) 
                     for k in atk_initial}
        def_losses = {k: def_initial.get(k, 0) - def_counts.get(k, 0) 
                     for k in def_initial}
        
        # Calculate loot (simplified)
        loot = {}
        if winner == "attacker":
            loot = {
                "food": random.randint(10000, 100000),
                "lumber": random.randint(10000, 100000),
                "stone": random.randint(5000, 50000),
                "iron": random.randint(5000, 50000)
            }
        
        result = BattleResult(
            winner=winner,
            attacker_army=attacker.name,
            defender_army=defender.name,
            rounds=round_num,
            attacker_losses=atk_losses,
            defender_losses=def_losses,
            attacker_remaining=atk_counts,
            defender_remaining=def_counts,
            loot=loot,
            round_details=rounds
        )
        
        self.last_result = result
        return result
    
    def _calculate_damage(self, army: Army, enemy: Army,
                          army_counts: Dict[str, int], enemy_counts: Dict[str, int],
                          battle_type: BattleType, round_num: int,
                          is_attacker: bool) -> int:
        """Calculate damage dealt by army"""
        total_damage = 0
        
        for troop in army.troops:
            count = army_counts.get(troop.name, 0)
            if count <= 0:
                continue
            
            base_damage = troop.attack * count
            
            # Apply bonuses
            multiplier = 1.0
            
            # Hero bonus
            multiplier += army.hero_attack / 100
            
            # Research bonus
            multiplier += army.research_attack_bonus
            
            # Ranged advantage in early rounds
            if troop.troop_class == TroopClass.RANGED and round_num <= 3:
                multiplier *= self.RANGED_ADVANTAGE
            
            # Class advantages
            enemy_classes = self._get_enemy_classes(enemy, enemy_counts)
            
            if troop.troop_class == TroopClass.CAVALRY and TroopClass.RANGED in enemy_classes:
                multiplier *= self.CAVALRY_VS_RANGED
            elif troop.troop_class == TroopClass.INFANTRY and TroopClass.CAVALRY in enemy_classes:
                multiplier *= self.INFANTRY_VS_CAVALRY
            
            # Siege vs walls
            if troop.troop_class == TroopClass.SIEGE and battle_type == BattleType.SIEGE:
                multiplier *= self.SIEGE_VS_WALLS
            
            total_damage += int(base_damage * multiplier)
        
        return total_damage
    
    def _get_enemy_classes(self, enemy: Army, 
                          enemy_counts: Dict[str, int]) -> List[TroopClass]:
        """Get troop classes present in enemy army"""
        classes = []
        for troop in enemy.troops:
            if enemy_counts.get(troop.name, 0) > 0:
                classes.append(troop.troop_class)
        return classes
    
    def _apply_damage(self, damage: int, troops: List[TroopUnit],
                     counts: Dict[str, int]) -> Dict[str, int]:
        """Apply damage to troops, return losses"""
        losses = {}
        remaining_damage = damage
        
        # Sort troops by defense (weakest first)
        sorted_troops = sorted(troops, key=lambda t: t.defense)
        
        for troop in sorted_troops:
            if remaining_damage <= 0:
                break
            
            count = counts.get(troop.name, 0)
            if count <= 0:
                continue
            
            # Calculate how many troops die
            effective_life = troop.life + troop.defense
            kills = min(count, remaining_damage // effective_life)
            
            if kills > 0:
                counts[troop.name] = count - kills
                losses[troop.name] = kills
                remaining_damage -= kills * effective_life
        
        return losses
    
    def simulate_npc(self, attacker_troops: Dict[str, int],
                    npc_level: int, hero_attack: int = 0) -> BattleResult:
        """Simulate attack on NPC city"""
        attacker = self.create_army("Player", attacker_troops, hero_attack=hero_attack)
        
        # NPC army based on level
        npc_troops = {
            "warrior": npc_level * 200,
            "archer": npc_level * 150,
            "pikeman": npc_level * 100,
            "cavalry": npc_level * 50,
        }
        defender = self.create_army(f"NPC Level {npc_level}", npc_troops)
        
        return self.simulate(attacker, defender, BattleType.NPC)
    
    def predict_losses(self, attacker_troops: Dict[str, int],
                       defender_troops: Dict[str, int]) -> Dict:
        """Quick loss prediction without full simulation"""
        attacker = self.create_army("Attacker", attacker_troops)
        defender = self.create_army("Defender", defender_troops)
        
        # Simple ratio-based prediction
        atk_power = attacker.total_attack + attacker.total_defense
        def_power = defender.total_attack + defender.total_defense
        
        ratio = atk_power / max(def_power, 1)
        
        if ratio > 2:
            atk_loss_pct = 5
            def_loss_pct = 100
            winner = "attacker"
        elif ratio > 1.5:
            atk_loss_pct = 20
            def_loss_pct = 100
            winner = "attacker"
        elif ratio > 1:
            atk_loss_pct = 40
            def_loss_pct = 80
            winner = "attacker"
        elif ratio > 0.8:
            atk_loss_pct = 60
            def_loss_pct = 60
            winner = "uncertain"
        else:
            atk_loss_pct = 80
            def_loss_pct = 40
            winner = "defender"
        
        return {
            "predicted_winner": winner,
            "attacker_loss_estimate": f"{atk_loss_pct}%",
            "defender_loss_estimate": f"{def_loss_pct}%",
            "power_ratio": round(ratio, 2),
            "recommendation": "Attack" if ratio > 1.5 else "Consider reinforcing" if ratio > 1 else "Do not attack"
        }
