"""
Borg Swarm Control Panel

UI for managing and monitoring the swarm network:
- Agent overview and status
- Task distribution visualization
- Operation control
- Collective intelligence metrics
"""

import logging
from typing import Optional, List, Dict, Any, Callable
from pathlib import Path

try:
    import customtkinter as ctk
    from tkinter import messagebox
    HAS_CTK = True
except ImportError:
    HAS_CTK = False
    ctk = None

from src.borg.swarm_core import SwarmCore, SwarmState, get_swarm_core
from src.borg.agent import BorgAgent, AgentState, AgentCapability, create_agent
from src.borg.task_manager import TaskManager, SwarmTask, TaskPriority, get_task_manager
from src.borg.collective import CollectiveMemory, get_collective_memory
from src.borg.coordinator import SwarmCoordinator, OperationType, CoordinationStrategy, get_swarm_coordinator
from src.theme.ui_colors import get_colors

logger = logging.getLogger(__name__)


class SwarmPanel:
    """
    Control panel for Borg Swarm operations.
    """
    
    COLORS = get_colors()  # Use theme colors
    
    # Keep static reference for class-level access
    _COLORS = {
        "error": "#ff0000",
    }
    
    def __init__(self, parent):
        if not HAS_CTK:
            raise ImportError("customtkinter required for SwarmPanel")
            
        self.parent = parent
        
        # Borg components
        self.swarm_core = get_swarm_core()
        self.task_manager = get_task_manager()
        self.collective = get_collective_memory()
        self.coordinator = get_swarm_coordinator()
        
        # Agent tracking
        self._agents: Dict[str, BorgAgent] = {}
        
        self._create_ui()
        self._setup_callbacks()
        self._start_refresh()
        
    def _create_ui(self):
        """Create the panel UI"""
        self.frame = ctk.CTkFrame(self.parent, fg_color=self.COLORS["bg_medium"])
        self.frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Header with Borg branding
        self._create_header()
        
        # Main content area with tabs
        self.tabview = ctk.CTkTabview(
            self.frame,
            fg_color=self.COLORS["bg_light"],
            segmented_button_fg_color=self.COLORS["bg_dark"],
            segmented_button_selected_color=self.COLORS["borg_green"],
            segmented_button_selected_hover_color="#00cc00"
        )
        self.tabview.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Create tabs
        self.tab_overview = self.tabview.add("Overview")
        self.tab_agents = self.tabview.add("Agents")
        self.tab_tasks = self.tabview.add("Tasks")
        self.tab_operations = self.tabview.add("Operations")
        self.tab_collective = self.tabview.add("Collective")
        
        self._create_overview_tab()
        self._create_agents_tab()
        self._create_tasks_tab()
        self._create_operations_tab()
        self._create_collective_tab()
        
        # Status bar
        self._create_status_bar()
        
    def _create_header(self):
        """Create header with swarm controls"""
        header = ctk.CTkFrame(self.frame, fg_color=self.COLORS["bg_dark"], height=60)
        header.pack(fill="x", padx=5, pady=5)
        header.pack_propagate(False)
        
        # Borg logo/title
        title_frame = ctk.CTkFrame(header, fg_color="transparent")
        title_frame.pack(side="left", padx=10, pady=5)
        
        ctk.CTkLabel(
            title_frame,
            text="◈ BORG COLLECTIVE",
            font=("Consolas", 16, "bold"),
            text_color=self.COLORS["borg_green"]
        ).pack(side="left")
        
        # Swarm state indicator
        self.state_label = ctk.CTkLabel(
            title_frame,
            text="[OFFLINE]",
            font=("Consolas", 12),
            text_color=self.COLORS["offline"]
        )
        self.state_label.pack(side="left", padx=20)
        
        # Control buttons
        btn_frame = ctk.CTkFrame(header, fg_color="transparent")
        btn_frame.pack(side="right", padx=10, pady=5)
        
        self.start_btn = ctk.CTkButton(
            btn_frame,
            text="▶ START",
            command=self._start_swarm,
            width=100,
            fg_color=self.COLORS["borg_green"],
            text_color=self.COLORS["bg_dark"],
            hover_color="#00cc00"
        )
        self.start_btn.pack(side="left", padx=5)
        
        self.stop_btn = ctk.CTkButton(
            btn_frame,
            text="■ STOP",
            command=self._stop_swarm,
            width=100,
            fg_color=self.COLORS["accent_red"],
            hover_color="#cc0000",
            state="disabled"
        )
        self.stop_btn.pack(side="left", padx=5)
        
    def _create_overview_tab(self):
        """Create overview dashboard"""
        # Metrics grid
        metrics_frame = ctk.CTkFrame(self.tab_overview, fg_color=self.COLORS["bg_dark"])
        metrics_frame.pack(fill="x", padx=10, pady=10)
        
        # Create metric cards
        self.metric_cards = {}
        metrics = [
            ("agents", "AGENTS", "0"),
            ("active", "ACTIVE", "0"),
            ("tasks", "TASKS", "0"),
            ("completed", "COMPLETED", "0"),
            ("operations", "OPERATIONS", "0"),
            ("patterns", "PATTERNS", "0"),
        ]
        
        for i, (key, label, value) in enumerate(metrics):
            card = self._create_metric_card(metrics_frame, label, value)
            card.grid(row=0, column=i, padx=5, pady=5, sticky="nsew")
            self.metric_cards[key] = card
            metrics_frame.grid_columnconfigure(i, weight=1)
            
        # Activity log
        log_frame = ctk.CTkFrame(self.tab_overview, fg_color=self.COLORS["bg_dark"])
        log_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        ctk.CTkLabel(
            log_frame,
            text="◈ ACTIVITY LOG",
            font=("Consolas", 12, "bold"),
            text_color=self.COLORS["borg_green"]
        ).pack(anchor="w", padx=10, pady=5)
        
        self.activity_log = ctk.CTkTextbox(
            log_frame,
            font=("Consolas", 10),
            fg_color=self.COLORS["bg_medium"],
            text_color=self.COLORS["borg_green"],
            height=200
        )
        self.activity_log.pack(fill="both", expand=True, padx=10, pady=5)
        
    def _create_metric_card(self, parent, label: str, value: str) -> ctk.CTkFrame:
        """Create a metric display card"""
        card = ctk.CTkFrame(parent, fg_color=self.COLORS["bg_medium"])
        
        ctk.CTkLabel(
            card,
            text=label,
            font=("Consolas", 10),
            text_color=self.COLORS["text_secondary"]
        ).pack(pady=(10, 0))
        
        value_label = ctk.CTkLabel(
            card,
            text=value,
            font=("Consolas", 24, "bold"),
            text_color=self.COLORS["borg_green"]
        )
        value_label.pack(pady=(0, 10))
        card.value_label = value_label
        
        return card
        
    def _create_agents_tab(self):
        """Create agents management tab"""
        # Controls
        ctrl_frame = ctk.CTkFrame(self.tab_agents, fg_color="transparent")
        ctrl_frame.pack(fill="x", padx=10, pady=5)
        
        ctk.CTkButton(
            ctrl_frame,
            text="+ Add Agent",
            command=self._add_agent,
            width=100,
            fg_color=self.COLORS["borg_green"],
            text_color=self.COLORS["bg_dark"]
        ).pack(side="left", padx=5)
        
        ctk.CTkButton(
            ctrl_frame,
            text="Remove Selected",
            command=self._remove_agent,
            width=120,
            fg_color=self.COLORS["accent_red"]
        ).pack(side="left", padx=5)
        
        # Agent list
        list_frame = ctk.CTkFrame(self.tab_agents, fg_color=self.COLORS["bg_dark"])
        list_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        # Headers
        header_frame = ctk.CTkFrame(list_frame, fg_color=self.COLORS["bg_medium"], height=30)
        header_frame.pack(fill="x", padx=5, pady=5)
        header_frame.pack_propagate(False)
        
        headers = ["ID", "NAME", "STATE", "TASKS", "COMPLETED", "RESOURCES"]
        for i, h in enumerate(headers):
            ctk.CTkLabel(
                header_frame,
                text=h,
                font=("Consolas", 10, "bold"),
                text_color=self.COLORS["text_secondary"],
                width=100
            ).pack(side="left", padx=10)
            
        # Agent list area
        self.agents_list = ctk.CTkScrollableFrame(
            list_frame,
            fg_color=self.COLORS["bg_medium"]
        )
        self.agents_list.pack(fill="both", expand=True, padx=5, pady=5)
        
    def _create_tasks_tab(self):
        """Create tasks management tab"""
        # Controls
        ctrl_frame = ctk.CTkFrame(self.tab_tasks, fg_color="transparent")
        ctrl_frame.pack(fill="x", padx=10, pady=5)
        
        ctk.CTkButton(
            ctrl_frame,
            text="+ New Task",
            command=self._create_task,
            width=100,
            fg_color=self.COLORS["borg_green"],
            text_color=self.COLORS["bg_dark"]
        ).pack(side="left", padx=5)
        
        # Task type selector
        ctk.CTkLabel(
            ctrl_frame,
            text="Type:",
            text_color=self.COLORS["text_secondary"]
        ).pack(side="left", padx=(20, 5))
        
        self.task_type_combo = ctk.CTkComboBox(
            ctrl_frame,
            values=["collect", "build", "train", "scout", "attack"],
            width=120
        )
        self.task_type_combo.pack(side="left", padx=5)
        self.task_type_combo.set("collect")
        
        # Task list
        self.tasks_text = ctk.CTkTextbox(
            self.tab_tasks,
            font=("Consolas", 10),
            fg_color=self.COLORS["bg_dark"],
            text_color=self.COLORS["text_primary"]
        )
        self.tasks_text.pack(fill="both", expand=True, padx=10, pady=5)
        
    def _create_operations_tab(self):
        """Create operations tab"""
        # Operation controls
        ctrl_frame = ctk.CTkFrame(self.tab_operations, fg_color="transparent")
        ctrl_frame.pack(fill="x", padx=10, pady=5)
        
        ctk.CTkLabel(
            ctrl_frame,
            text="Operation:",
            text_color=self.COLORS["text_secondary"]
        ).pack(side="left", padx=5)
        
        self.op_type_combo = ctk.CTkComboBox(
            ctrl_frame,
            values=[ot.value for ot in OperationType],
            width=150
        )
        self.op_type_combo.pack(side="left", padx=5)
        self.op_type_combo.set("farming")
        
        ctk.CTkButton(
            ctrl_frame,
            text="Launch Operation",
            command=self._launch_operation,
            width=130,
            fg_color=self.COLORS["borg_green"],
            text_color=self.COLORS["bg_dark"]
        ).pack(side="left", padx=10)
        
        # Operations list
        self.operations_text = ctk.CTkTextbox(
            self.tab_operations,
            font=("Consolas", 10),
            fg_color=self.COLORS["bg_dark"],
            text_color=self.COLORS["text_primary"]
        )
        self.operations_text.pack(fill="both", expand=True, padx=10, pady=5)
        
    def _create_collective_tab(self):
        """Create collective intelligence tab"""
        # Knowledge summary
        summary_frame = ctk.CTkFrame(self.tab_collective, fg_color=self.COLORS["bg_dark"])
        summary_frame.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkLabel(
            summary_frame,
            text="◈ COLLECTIVE KNOWLEDGE",
            font=("Consolas", 12, "bold"),
            text_color=self.COLORS["borg_green"]
        ).pack(anchor="w", padx=10, pady=5)
        
        self.knowledge_text = ctk.CTkTextbox(
            summary_frame,
            font=("Consolas", 10),
            fg_color=self.COLORS["bg_medium"],
            text_color=self.COLORS["text_primary"],
            height=150
        )
        self.knowledge_text.pack(fill="x", padx=10, pady=5)
        
        # Pattern list
        pattern_frame = ctk.CTkFrame(self.tab_collective, fg_color=self.COLORS["bg_dark"])
        pattern_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        ctk.CTkLabel(
            pattern_frame,
            text="◈ LEARNED PATTERNS",
            font=("Consolas", 12, "bold"),
            text_color=self.COLORS["borg_green"]
        ).pack(anchor="w", padx=10, pady=5)
        
        self.patterns_text = ctk.CTkTextbox(
            pattern_frame,
            font=("Consolas", 10),
            fg_color=self.COLORS["bg_medium"],
            text_color=self.COLORS["text_primary"]
        )
        self.patterns_text.pack(fill="both", expand=True, padx=10, pady=5)
        
    def _create_status_bar(self):
        """Create status bar"""
        self.status_var = ctk.StringVar(value="◈ Swarm offline - Click START to initialize")
        
        status_bar = ctk.CTkLabel(
            self.frame,
            textvariable=self.status_var,
            font=("Consolas", 10),
            text_color=self.COLORS["text_secondary"],
            anchor="w"
        )
        status_bar.pack(fill="x", padx=10, pady=2)
        
    def _setup_callbacks(self):
        """Setup swarm callbacks"""
        self.swarm_core.on_agent_join(self._on_agent_join)
        self.swarm_core.on_agent_leave(self._on_agent_leave)
        self.swarm_core.on_state_change(self._on_state_change)
        
    def _start_refresh(self):
        """Start periodic refresh"""
        self._refresh_ui()
        
    def _refresh_ui(self):
        """Refresh UI with current state"""
        try:
            self._update_metrics()
            self._update_agents_list()
            self._update_tasks_list()
            self._update_operations_list()
            self._update_collective()
        except Exception as e:
            logger.error(f"UI refresh error: {e}")
            
        # Schedule next refresh
        self.frame.after(2000, self._refresh_ui)
        
    def _update_metrics(self):
        """Update metric cards"""
        # Swarm metrics
        swarm_metrics = self.swarm_core.get_metrics()
        task_stats = self.task_manager.get_statistics()
        coord_stats = self.coordinator.get_statistics()
        coll_stats = self.collective.get_statistics()
        
        self.metric_cards["agents"].value_label.configure(
            text=str(swarm_metrics.total_agents)
        )
        self.metric_cards["active"].value_label.configure(
            text=str(swarm_metrics.active_agents)
        )
        self.metric_cards["tasks"].value_label.configure(
            text=str(task_stats["pending_tasks"])
        )
        self.metric_cards["completed"].value_label.configure(
            text=str(task_stats["completed_tasks"])
        )
        self.metric_cards["operations"].value_label.configure(
            text=str(coord_stats["active_operations"])
        )
        self.metric_cards["patterns"].value_label.configure(
            text=str(coll_stats["total_patterns"])
        )
        
    def _update_agents_list(self):
        """Update agents list display"""
        # Clear existing
        for widget in self.agents_list.winfo_children():
            widget.destroy()
            
        # Add agent rows
        for agent_id, agent in self._agents.items():
            status = agent.get_status()
            row = ctk.CTkFrame(self.agents_list, fg_color=self.COLORS["bg_dark"], height=30)
            row.pack(fill="x", pady=2)
            
            # State color
            state_color = {
                AgentState.OFFLINE: self.COLORS["offline"],
                AgentState.IDLE: self.COLORS["online"],
                AgentState.BUSY: self.COLORS["busy"],
                AgentState.ERROR: self.COLORS["error"],
            }.get(status.state, self.COLORS["text_secondary"])
            
            ctk.CTkLabel(row, text=agent_id[:8], width=80, 
                        text_color=self.COLORS["text_primary"]).pack(side="left", padx=10)
            ctk.CTkLabel(row, text=agent.config.name, width=100,
                        text_color=self.COLORS["text_primary"]).pack(side="left", padx=10)
            ctk.CTkLabel(row, text=status.state.value.upper(), width=80,
                        text_color=state_color).pack(side="left", padx=10)
            ctk.CTkLabel(row, text=str(status.current_tasks), width=60,
                        text_color=self.COLORS["text_primary"]).pack(side="left", padx=10)
            ctk.CTkLabel(row, text=str(status.completed_tasks), width=80,
                        text_color=self.COLORS["borg_green"]).pack(side="left", padx=10)
            
            res_str = f"G:{status.resources.get('gold', 0)}"
            ctk.CTkLabel(row, text=res_str, width=100,
                        text_color=self.COLORS["accent_orange"]).pack(side="left", padx=10)
                        
    def _update_tasks_list(self):
        """Update tasks display"""
        self.tasks_text.delete("1.0", "end")
        
        pending = self.task_manager.get_pending_tasks()
        running = self.task_manager.get_running_tasks()
        
        self.tasks_text.insert("end", "◈ RUNNING TASKS\n")
        self.tasks_text.insert("end", "=" * 50 + "\n")
        
        for task in running[:20]:
            self.tasks_text.insert(
                "end",
                f"[{task.task_id}] {task.task_type} -> {task.target} "
                f"(Agent: {task.assigned_agent[:8] if task.assigned_agent else 'N/A'})\n"
            )
            
        self.tasks_text.insert("end", "\n◈ PENDING TASKS\n")
        self.tasks_text.insert("end", "=" * 50 + "\n")
        
        for task in pending[:20]:
            self.tasks_text.insert(
                "end",
                f"[{task.task_id}] {task.task_type} -> {task.target} "
                f"(Priority: {task.priority.name})\n"
            )
            
    def _update_operations_list(self):
        """Update operations display"""
        self.operations_text.delete("1.0", "end")
        
        active = self.coordinator.get_active_operations()
        
        self.operations_text.insert("end", "◈ ACTIVE OPERATIONS\n")
        self.operations_text.insert("end", "=" * 50 + "\n\n")
        
        if not active:
            self.operations_text.insert("end", "No active operations\n")
            return
            
        for op in active:
            self.operations_text.insert("end", f"Operation: {op.name}\n")
            self.operations_text.insert("end", f"  ID: {op.operation_id}\n")
            self.operations_text.insert("end", f"  Type: {op.operation_type.value}\n")
            self.operations_text.insert("end", f"  Status: {op.status}\n")
            self.operations_text.insert("end", f"  Phase: {op.current_phase + 1}/{len(op.phases)}\n")
            self.operations_text.insert("end", f"  Agents: {len(op.participating_agents)}\n\n")
            
    def _update_collective(self):
        """Update collective intelligence display"""
        # Knowledge summary
        self.knowledge_text.delete("1.0", "end")
        
        knowledge = self.collective.get_knowledge_summary()
        
        self.knowledge_text.insert("end", f"Total Patterns: {knowledge.total_patterns}\n")
        self.knowledge_text.insert("end", f"Learning Events: {knowledge.total_events}\n")
        self.knowledge_text.insert("end", f"Avg Confidence: {knowledge.avg_confidence:.1%}\n\n")
        
        self.knowledge_text.insert("end", "Pattern Distribution:\n")
        for pt, count in knowledge.pattern_distribution.items():
            self.knowledge_text.insert("end", f"  {pt.value}: {count}\n")
            
        # Patterns list
        self.patterns_text.delete("1.0", "end")
        
        for pattern in knowledge.top_patterns[:10]:
            self.patterns_text.insert("end", f"◈ {pattern.name}\n")
            self.patterns_text.insert("end", f"  Type: {pattern.pattern_type.value}\n")
            self.patterns_text.insert("end", f"  Confidence: {pattern.confidence:.1%}\n")
            self.patterns_text.insert("end", f"  Success Rate: {pattern.success_rate:.1%}\n")
            self.patterns_text.insert("end", f"  Usage: {pattern.usage_count}\n\n")
            
    def _start_swarm(self):
        """Start the swarm"""
        if self.swarm_core.start():
            self.start_btn.configure(state="disabled")
            self.stop_btn.configure(state="normal")
            self.task_manager.start()
            self.coordinator.start()
            self._log_activity("Swarm initialized - Resistance is futile")
            
    def _stop_swarm(self):
        """Stop the swarm"""
        # Disconnect all agents
        for agent in list(self._agents.values()):
            agent.disconnect()
        self._agents.clear()
        
        self.coordinator.stop()
        self.task_manager.stop()
        self.swarm_core.stop()
        
        self.start_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")
        self._log_activity("Swarm shutdown complete")
        
    def _add_agent(self):
        """Add a new agent to the swarm"""
        if self.swarm_core.state != SwarmState.ONLINE:
            messagebox.showwarning("Warning", "Start the swarm first")
            return
            
        agent_num = len(self._agents) + 1
        agent = create_agent(
            name=f"Drone-{agent_num}",
            capabilities=AgentCapability.all_capabilities(),
            swarm_core=self.swarm_core
        )
        
        if agent.connect():
            self._agents[agent.config.agent_id] = agent
            self._log_activity(f"Agent {agent.config.name} assimilated")
        else:
            messagebox.showerror("Error", "Failed to add agent")
            
    def _remove_agent(self):
        """Remove selected agent"""
        if not self._agents:
            return
            
        # Remove last agent for simplicity
        agent_id = list(self._agents.keys())[-1]
        agent = self._agents.pop(agent_id)
        agent.disconnect()
        self._log_activity(f"Agent {agent.config.name} disconnected")
        
    def _create_task(self):
        """Create a new task"""
        task_type = self.task_type_combo.get()
        
        task = SwarmTask(
            task_id="",
            task_type=task_type,
            target="default_target",
            priority=TaskPriority.NORMAL,
        )
        
        self.task_manager.submit_task(task)
        self._log_activity(f"Task created: {task_type}")
        
    def _launch_operation(self):
        """Launch a coordinated operation"""
        op_type_str = self.op_type_combo.get()
        op_type = OperationType(op_type_str)
        
        agent_ids = list(self._agents.keys())
        
        if not agent_ids:
            messagebox.showwarning("Warning", "Add agents first")
            return
            
        op = self.coordinator.create_operation(
            operation_type=op_type,
            name=f"{op_type_str.title()} Operation",
            strategy=CoordinationStrategy.INDEPENDENT,
            target={"location": "default"},
            agent_ids=agent_ids,
        )
        
        self.coordinator.start_operation(op.operation_id)
        self._log_activity(f"Operation launched: {op.name}")
        
    def _on_agent_join(self, agent_id: str, info: Dict):
        """Handle agent join event"""
        self._log_activity(f"Agent {info.get('name', agent_id)} joined collective")
        
    def _on_agent_leave(self, agent_id: str, reason: str):
        """Handle agent leave event"""
        self._log_activity(f"Agent {agent_id[:8]} disconnected: {reason}")
        
    def _on_state_change(self, old_state: SwarmState, new_state: SwarmState):
        """Handle swarm state change"""
        state_colors = {
            SwarmState.OFFLINE: self.COLORS["offline"],
            SwarmState.ONLINE: self.COLORS["online"],
            SwarmState.EXECUTING: self.COLORS["busy"],
            SwarmState.ERROR: self.COLORS["error"],
        }
        
        self.state_label.configure(
            text=f"[{new_state.value.upper()}]",
            text_color=state_colors.get(new_state, self.COLORS["text_secondary"])
        )
        
        self.status_var.set(f"◈ Swarm state: {new_state.value}")
        
    def _log_activity(self, message: str):
        """Log activity to the activity log"""
        import time
        timestamp = time.strftime("%H:%M:%S")
        self.activity_log.insert("end", f"[{timestamp}] {message}\n")
        self.activity_log.see("end")
        
    def get_widget(self):
        """Get the main frame widget"""
        return self.frame


def get_swarm_panel(parent) -> SwarmPanel:
    """Factory function for SwarmPanel"""
    return SwarmPanel(parent)
