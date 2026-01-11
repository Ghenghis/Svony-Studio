"""
Svony Studio - Progress Tracker Script
Generates markdown from PROJECT_STATE.json and updates progress

Usage:
    python scripts/progress_tracker.py              # Generate markdown
    python scripts/progress_tracker.py mark <item>  # Mark item complete
    python scripts/progress_tracker.py resume       # Generate resume prompt
"""

import json
import sys
from pathlib import Path
from datetime import datetime

PROJECT_ROOT = Path(__file__).parent.parent
STATE_FILE = PROJECT_ROOT / "PROJECT_STATE.json"
PROGRESS_MD = PROJECT_ROOT / "PROGRESS_TRACKER.md"
RESUME_MD = PROJECT_ROOT / "RESUME_PROMPT.md"


def load_state() -> dict:
    """Load project state from JSON"""
    with open(STATE_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_state(state: dict):
    """Save project state to JSON"""
    state["project"]["last_updated"] = datetime.now().isoformat()
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2)


def calculate_progress(state: dict) -> dict:
    """Calculate progress percentages"""
    stats = {
        "total_tasks": 0,
        "completed_tasks": 0,
        "total_tools": 0,
        "completed_tools": 0,
        "phases": {}
    }
    
    # Count phase tasks
    for phase_id, phase in state["phases"].items():
        phase_total = 0
        phase_done = 0
        for task_id, task in phase.get("tasks", {}).items():
            for item_id, item in task.get("items", {}).items():
                phase_total += 1
                stats["total_tasks"] += 1
                if item.get("done"):
                    phase_done += 1
                    stats["completed_tasks"] += 1
        
        stats["phases"][phase_id] = {
            "total": phase_total,
            "done": phase_done,
            "percent": int((phase_done / phase_total * 100) if phase_total > 0 else 0)
        }
    
    # Count tools
    for category, tools in state["tools"].items():
        for tool_id, tool in tools.items():
            stats["total_tools"] += 1
            if tool.get("done"):
                stats["completed_tools"] += 1
    
    return stats


def generate_markdown(state: dict) -> str:
    """Generate progress tracker markdown"""
    stats = calculate_progress(state)
    
    total_items = stats["total_tasks"] + stats["total_tools"]
    done_items = stats["completed_tasks"] + stats["completed_tools"]
    overall_percent = int((done_items / total_items * 100) if total_items > 0 else 0)
    
    bar_filled = overall_percent // 5
    bar_empty = 20 - bar_filled
    
    md = f"""# 📊 SVONY STUDIO - PROGRESS TRACKER
## Auto-Generated from PROJECT_STATE.json

> **Last Updated**: {state['project']['last_updated']}
> **Overall Progress**: {done_items}/{total_items} ({overall_percent}%)
> **Current Phase**: {state['session']['current_phase']}
> **Current Task**: {state['session']['current_task']}

---

## 📈 PROGRESS BAR

```
[{'█' * bar_filled}{'░' * bar_empty}] {overall_percent}%
```

---

## 🎯 PHASE PROGRESS

| Phase | Status | Progress | Items |
|-------|--------|----------|-------|
"""
    
    for phase_id, phase in state["phases"].items():
        p = stats["phases"].get(phase_id, {"total": 0, "done": 0, "percent": 0})
        if phase["status"] == "completed":
            status_icon = "✅"
        elif phase["status"] == "in_progress":
            status_icon = "🔄"
        else:
            status_icon = "⏳"
        md += f"| {phase['name']} | {status_icon} {phase['status']} | {p['percent']}% | {p['done']}/{p['total']} |\n"
    
    md += "\n---\n\n"
    
    # Phase details with checkboxes
    for phase_id, phase in state["phases"].items():
        if phase["status"] == "completed":
            icon = "✅"
        elif phase["status"] == "in_progress":
            icon = "🔄"
        else:
            icon = "⏳"
        md += f"## {icon} {phase['name'].upper()}\n\n"
        
        for task_id, task in phase.get("tasks", {}).items():
            md += f"### {task['name']}\n\n"
            for item_id, item in task.get("items", {}).items():
                checkbox = "x" if item.get("done") else " "
                file_info = f" (`{item.get('file', '')}`)" if item.get("file") else ""
                md += f"- [{checkbox}] {item_id.replace('_', ' ').title()}{file_info}\n"
            md += "\n"
    
    md += "---\n\n## 🔧 TOOLS STATUS\n\n"
    
    # Tools by category
    priority_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    
    for category, tools in state["tools"].items():
        done_count = sum(1 for t in tools.values() if t.get("done"))
        total_count = len(tools)
        md += f"### {category.replace('_', ' ').title()} ({done_count}/{total_count})\n\n"
        
        sorted_tools = sorted(tools.items(), key=lambda x: priority_order.get(x[1].get("priority", "low"), 3))
        
        for tool_id, tool in sorted_tools:
            checkbox = "x" if tool.get("done") else " "
            priority = tool.get("priority", "medium")
            if priority == "critical":
                priority_icon = "🔴"
            elif priority == "high":
                priority_icon = "🟡"
            else:
                priority_icon = "🟢"
            md += f"- [{checkbox}] {priority_icon} {tool_id.replace('_', ' ').title()}\n"
        md += "\n"
    
    md += """---

## 📝 HOW TO UPDATE

### Mark item complete:
```powershell
cd D:\\svony_studio
python scripts/progress_tracker.py mark phase_0.stub_functions.protocol_sniffer_wiring
```

### Generate resume prompt for new chat:
```powershell
python scripts/progress_tracker.py resume
```

### Regenerate this markdown:
```powershell
python scripts/progress_tracker.py
```

---

*This file is auto-generated. Edit PROJECT_STATE.json to update.*
"""
    
    return md


def generate_resume_prompt(state: dict) -> str:
    """Generate a resume prompt for new conversations"""
    stats = calculate_progress(state)
    
    # Find incomplete items
    incomplete_tasks = []
    for phase_id, phase in state["phases"].items():
        if phase["status"] in ["in_progress", "not_started"]:
            for task_id, task in phase.get("tasks", {}).items():
                for item_id, item in task.get("items", {}).items():
                    if not item.get("done"):
                        incomplete_tasks.append({
                            "phase": phase["name"],
                            "task": task["name"],
                            "item": item_id,
                            "file": item.get("file")
                        })
    
    next_task = incomplete_tasks[0]['item'] if incomplete_tasks else 'Check PROJECT_STATE.json'
    
    prompt = f"""# 🔄 RESUME PROMPT - Paste This Into New Chat

---

## PROJECT CONTEXT

**Project**: Svony Studio
**Location**: D:\\svony_studio
**Progress**: {stats['completed_tasks']}/{stats['total_tasks']} tasks, {stats['completed_tools']}/{stats['total_tools']} tools

## CURRENT STATE

**Phase**: {state['session']['current_phase']}
**Task**: {state['session']['current_task']}
**Last Action**: {state['session']['last_action']}
**Last File**: {state['session'].get('last_file_edited', 'None')}

## WHAT NEEDS TO BE DONE NEXT

"""
    
    # Show next 10 incomplete items
    for i, item in enumerate(incomplete_tasks[:10]):
        prompt += f"{i+1}. **{item['task']}**: {item['item'].replace('_', ' ')}"
        if item.get('file'):
            prompt += f" (in `{item['file']}`)"
        prompt += "\n"
    
    prompt += f"""

## RESUME INSTRUCTIONS

Please continue the Svony Studio project. Read these files first:

1. `D:\\svony_studio\\PROJECT_STATE.json` - Current progress state
2. `D:\\svony_studio\\docs\\MASTER_ACTION_PLAN_v2.md` - Full action plan
3. `D:\\svony_studio\\docs\\IMMEDIATE_FIXES.md` - Specific fixes needed

Then continue with the next incomplete task.

**IMPORTANT**: After completing each task, update PROJECT_STATE.json by marking items as `"done": true`.

---

## QUICK START COMMAND

```
Read D:\\svony_studio\\PROJECT_STATE.json and continue from where we left off. 
The next task is: {next_task}
```

---

*Generated: {datetime.now().isoformat()}*
"""
    
    return prompt


def mark_complete(state: dict, path: str) -> bool:
    """Mark an item as complete by dot-notation path"""
    parts = path.split(".")
    
    # Handle different path types
    if parts[0].startswith("phase_"):
        # Path like: phase_0.stub_functions.protocol_sniffer_wiring
        phase_key = parts[0]
        task_key = parts[1] if len(parts) > 1 else None
        item_key = parts[2] if len(parts) > 2 else None
        
        if phase_key in state["phases"]:
            if task_key and task_key in state["phases"][phase_key].get("tasks", {}):
                if item_key and item_key in state["phases"][phase_key]["tasks"][task_key].get("items", {}):
                    state["phases"][phase_key]["tasks"][task_key]["items"][item_key]["done"] = True
                    print(f"[DONE] Marked complete: {path}")
                    return True
    
    elif parts[0] == "tools":
        # Path like: tools.network.amf_decoder
        category = parts[1] if len(parts) > 1 else None
        tool_key = parts[2] if len(parts) > 2 else None
        
        if category in state["tools"]:
            if tool_key and tool_key in state["tools"][category]:
                state["tools"][category][tool_key]["done"] = True
                print(f"[DONE] Marked complete: {path}")
                return True
    
    print(f"[ERROR] Path not found: {path}")
    return False


def main():
    state = load_state()
    
    if len(sys.argv) > 1:
        command = sys.argv[1]
        
        if command == "mark" and len(sys.argv) > 2:
            path = sys.argv[2]
            if mark_complete(state, path):
                save_state(state)
                # Regenerate markdown
                md = generate_markdown(state)
                with open(PROGRESS_MD, "w", encoding="utf-8") as f:
                    f.write(md)
                print(f"[UPDATED] {PROGRESS_MD}")
        
        elif command == "resume":
            resume = generate_resume_prompt(state)
            with open(RESUME_MD, "w", encoding="utf-8") as f:
                f.write(resume)
            print(f"[GENERATED] Resume prompt: {RESUME_MD}")
            print("\n" + "="*60)
            print(resume)
        
        elif command == "status":
            stats = calculate_progress(state)
            total = stats["total_tasks"] + stats["total_tools"]
            done = stats["completed_tasks"] + stats["completed_tools"]
            pct = int((done / total * 100) if total > 0 else 0)
            print(f"[PROGRESS] {done}/{total} ({pct}%)")
            print(f"   Tasks: {stats['completed_tasks']}/{stats['total_tasks']}")
            print(f"   Tools: {stats['completed_tools']}/{stats['total_tools']}")
        
        else:
            print("Usage:")
            print("  python progress_tracker.py              # Generate markdown")
            print("  python progress_tracker.py mark <path>  # Mark item complete")
            print("  python progress_tracker.py resume       # Generate resume prompt")
            print("  python progress_tracker.py status       # Show quick status")
    
    else:
        # Default: generate both files
        md = generate_markdown(state)
        with open(PROGRESS_MD, "w", encoding="utf-8") as f:
            f.write(md)
        print(f"[GENERATED] {PROGRESS_MD}")
        
        resume = generate_resume_prompt(state)
        with open(RESUME_MD, "w", encoding="utf-8") as f:
            f.write(resume)
        print(f"[GENERATED] {RESUME_MD}")


if __name__ == "__main__":
    main()
