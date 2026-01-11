"""
Svony Studio - Bot Script Editor
Editor for AutoEvony and RoboEvony automation scripts
"""
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum


class ScriptType(Enum):
    """Types of bot scripts"""
    AUTOEVONY = "autoevony"
    ROBOEVONY = "roboevony"
    CUSTOM = "custom"


@dataclass
class ScriptCommand:
    """A single script command"""
    name: str
    category: str
    syntax: str
    description: str
    parameters: List[str] = field(default_factory=list)
    examples: List[str] = field(default_factory=list)


@dataclass
class ScriptError:
    """Script validation error"""
    line_number: int
    column: int
    message: str
    severity: str = "error"  # error, warning, info


@dataclass
class BotScript:
    """A bot script file"""
    name: str
    script_type: ScriptType
    content: str
    file_path: Optional[str] = None
    errors: List[ScriptError] = field(default_factory=list)
    
    @property
    def is_valid(self) -> bool:
        return not any(e.severity == "error" for e in self.errors)


class BotScriptEditor:
    """
    Editor and validator for Evony bot scripts
    """
    
    # Command definitions based on BOT_SCRIPTING.md
    COMMANDS: Dict[str, ScriptCommand] = {
        # Attack commands
        "attack": ScriptCommand(
            "attack", "combat", "attack <target> [troops]",
            "Attack a target with specified troops",
            ["target: coordinates or player name", "troops: army composition"],
            ["attack 100,200", "attack 100,200 warrior:1000,archer:500"]
        ),
        "scout": ScriptCommand(
            "scout", "combat", "scout <target>",
            "Scout a target location",
            ["target: coordinates"],
            ["scout 100,200"]
        ),
        "recall": ScriptCommand(
            "recall", "combat", "recall [army_id]",
            "Recall army from march",
            ["army_id: optional specific army"],
            ["recall", "recall 1"]
        ),
        
        # Army commands
        "train": ScriptCommand(
            "train", "army", "train <troop_type> <amount>",
            "Train troops in barracks",
            ["troop_type: warrior, archer, etc", "amount: number to train"],
            ["train warrior 1000", "train archer 500"]
        ),
        "dismiss": ScriptCommand(
            "dismiss", "army", "dismiss <troop_type> <amount>",
            "Dismiss troops",
            ["troop_type: troop type", "amount: number to dismiss"],
            ["dismiss worker 100"]
        ),
        
        # Building commands
        "build": ScriptCommand(
            "build", "building", "build <building_type> [slot]",
            "Build or upgrade a building",
            ["building_type: building name", "slot: optional build slot"],
            ["build barracks", "build wall 1"]
        ),
        "demolish": ScriptCommand(
            "demolish", "building", "demolish <slot>",
            "Demolish a building",
            ["slot: building slot number"],
            ["demolish 5"]
        ),
        
        # Resource commands
        "collect": ScriptCommand(
            "collect", "resource", "collect [resource_type]",
            "Collect resources from fields",
            ["resource_type: optional specific resource"],
            ["collect", "collect gold"]
        ),
        "transport": ScriptCommand(
            "transport", "resource", "transport <target> <resources>",
            "Send resources to target",
            ["target: destination", "resources: resource amounts"],
            ["transport 100,200 gold:10000,food:5000"]
        ),
        
        # Control flow
        "loop": ScriptCommand(
            "loop", "control", "loop <count>",
            "Start a loop block",
            ["count: number of iterations, or 'forever'"],
            ["loop 10", "loop forever"]
        ),
        "endloop": ScriptCommand(
            "endloop", "control", "endloop",
            "End a loop block",
            [],
            ["endloop"]
        ),
        "if": ScriptCommand(
            "if", "control", "if <condition>",
            "Conditional execution",
            ["condition: comparison expression"],
            ["if gold > 10000", "if troops.warrior < 1000"]
        ),
        "endif": ScriptCommand(
            "endif", "control", "endif",
            "End conditional block",
            [],
            ["endif"]
        ),
        "wait": ScriptCommand(
            "wait", "control", "wait <duration>",
            "Wait for specified time",
            ["duration: time in seconds or format like 1h30m"],
            ["wait 60", "wait 1h", "wait 30m"]
        ),
        "goto": ScriptCommand(
            "goto", "control", "goto <label>",
            "Jump to label",
            ["label: target label name"],
            ["goto start"]
        ),
        "label": ScriptCommand(
            "label", "control", "label <name>",
            "Define a jump label",
            ["name: label identifier"],
            ["label start"]
        ),
        
        # Variables
        "set": ScriptCommand(
            "set", "variable", "set <var> = <value>",
            "Set a variable",
            ["var: variable name", "value: value to assign"],
            ["set target = 100,200", "set count = 10"]
        ),
        
        # Utility
        "log": ScriptCommand(
            "log", "utility", "log <message>",
            "Log a message",
            ["message: text to log"],
            ["log Starting attack sequence"]
        ),
        "notify": ScriptCommand(
            "notify", "utility", "notify <message>",
            "Send notification",
            ["message: notification text"],
            ["notify Attack complete!"]
        ),
    }
    
    def __init__(self):
        self.scripts: Dict[str, BotScript] = {}
        self._current_script: Optional[BotScript] = None
    
    def new_script(self, name: str, script_type: ScriptType = ScriptType.ROBOEVONY) -> BotScript:
        """Create a new script"""
        template = self._get_template(script_type)
        script = BotScript(
            name=name,
            script_type=script_type,
            content=template
        )
        self.scripts[name] = script
        self._current_script = script
        return script
    
    def _get_template(self, script_type: ScriptType) -> str:
        """Get script template"""
        if script_type == ScriptType.ROBOEVONY:
            return """# RoboEvony Script
# Created by Svony Studio

# Configuration
set target = 0,0
set troops = warrior:1000

# Main loop
label main
    log Starting cycle
    scout $target
    wait 10
    attack $target $troops
    wait 300
    goto main
"""
        elif script_type == ScriptType.AUTOEVONY:
            return """// AutoEvony Script
// Created by Svony Studio

// Configuration
var target = [0, 0];
var troops = {warrior: 1000};

// Main loop
function main() {
    log("Starting cycle");
    scout(target);
    sleep(10);
    attack(target, troops);
    sleep(300);
}

while(true) {
    main();
}
"""
        return "# Custom Script\n\n"
    
    def load_script(self, file_path: str) -> Optional[BotScript]:
        """Load script from file"""
        path = Path(file_path)
        if not path.exists():
            return None
        
        content = path.read_text(encoding='utf-8', errors='ignore')
        
        # Detect script type
        script_type = self._detect_type(content)
        
        script = BotScript(
            name=path.stem,
            script_type=script_type,
            content=content,
            file_path=str(path)
        )
        
        # Validate
        script.errors = self.validate(script)
        
        self.scripts[script.name] = script
        self._current_script = script
        return script
    
    def save_script(self, script: BotScript, file_path: Optional[str] = None):
        """Save script to file"""
        path = Path(file_path or script.file_path)
        path.write_text(script.content, encoding='utf-8')
        script.file_path = str(path)
    
    def _detect_type(self, content: str) -> ScriptType:
        """Detect script type from content"""
        if "function " in content or "var " in content:
            return ScriptType.AUTOEVONY
        elif "label " in content or content.startswith("#"):
            return ScriptType.ROBOEVONY
        return ScriptType.CUSTOM
    
    def validate(self, script: BotScript) -> List[ScriptError]:
        """Validate script syntax"""
        errors = []
        lines = script.content.split('\n')
        
        # Track control flow
        loop_depth = 0
        if_depth = 0
        labels = set()
        gotos = []
        
        for i, line in enumerate(lines, 1):
            line = line.strip()
            
            # Skip comments and empty lines
            if not line or line.startswith('#') or line.startswith('//'):
                continue
            
            # Parse command
            parts = line.split(None, 1)
            if not parts:
                continue
            
            cmd = parts[0].lower()
            
            # Check known commands
            if cmd not in self.COMMANDS and cmd not in ['else', 'elseif']:
                # Check if it's a label definition
                if line.endswith(':') and not ' ' in line:
                    labels.add(line[:-1])
                    continue
                
                errors.append(ScriptError(
                    line_number=i,
                    column=0,
                    message=f"Unknown command: {cmd}",
                    severity="warning"
                ))
            
            # Track control flow
            if cmd == 'loop':
                loop_depth += 1
            elif cmd == 'endloop':
                loop_depth -= 1
                if loop_depth < 0:
                    errors.append(ScriptError(i, 0, "Unmatched endloop"))
                    loop_depth = 0
            elif cmd == 'if':
                if_depth += 1
            elif cmd == 'endif':
                if_depth -= 1
                if if_depth < 0:
                    errors.append(ScriptError(i, 0, "Unmatched endif"))
                    if_depth = 0
            elif cmd == 'goto':
                if len(parts) > 1:
                    gotos.append((i, parts[1]))
            elif cmd == 'label':
                if len(parts) > 1:
                    labels.add(parts[1])
        
        # Check unclosed blocks
        if loop_depth > 0:
            errors.append(ScriptError(len(lines), 0, f"Unclosed loop block(s): {loop_depth}"))
        if if_depth > 0:
            errors.append(ScriptError(len(lines), 0, f"Unclosed if block(s): {if_depth}"))
        
        # Check goto targets
        for line_num, target in gotos:
            if target not in labels:
                errors.append(ScriptError(
                    line_num, 0, f"Undefined label: {target}", "warning"
                ))
        
        return errors
    
    def get_completions(self, prefix: str) -> List[str]:
        """Get command completions for prefix"""
        prefix_lower = prefix.lower()
        return [
            cmd for cmd in self.COMMANDS
            if cmd.startswith(prefix_lower)
        ]
    
    def get_command_help(self, command: str) -> Optional[ScriptCommand]:
        """Get help for a command"""
        return self.COMMANDS.get(command.lower())
    
    def get_commands_by_category(self, category: str) -> List[ScriptCommand]:
        """Get all commands in a category"""
        return [
            cmd for cmd in self.COMMANDS.values()
            if cmd.category == category
        ]
    
    def format_script(self, script: BotScript) -> str:
        """Format/beautify script"""
        lines = script.content.split('\n')
        formatted = []
        indent = 0
        
        for line in lines:
            stripped = line.strip()
            
            # Decrease indent before these
            if stripped.lower() in ['endloop', 'endif', 'else', 'elseif']:
                indent = max(0, indent - 1)
            
            # Add indented line
            if stripped:
                formatted.append('    ' * indent + stripped)
            else:
                formatted.append('')
            
            # Increase indent after these
            if stripped.lower().startswith(('loop', 'if ', 'else')):
                indent += 1
        
        return '\n'.join(formatted)


# Singleton
_editor: Optional[BotScriptEditor] = None

def get_script_editor() -> BotScriptEditor:
    """Get singleton script editor"""
    global _editor
    if _editor is None:
        _editor = BotScriptEditor()
    return _editor
