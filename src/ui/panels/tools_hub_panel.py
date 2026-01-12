"""
Svony Studio - Tools Hub Panel
Central launcher and manager for all integrated external tools.
"""

import customtkinter as ctk
import tkinter as tk
from tkinter import ttk, messagebox
from typing import Dict, Optional, Callable
import threading
import time

from src.core.tool_launcher import get_tool_launcher, ToolStatus, ToolConfig
from src.theme.ui_colors import get_colors


class ToolsHubPanel(ctk.CTkFrame):
    """
    Central tools hub panel for launching and managing external tools.
    
    Integrates:
    - FlashBrowser - SWF player
    - dnSpy - .NET decompiler
    - Fiddler - HTTP debugger
    - OllyDbg - x86 debugger
    - SWFTools - SWF utilities
    - Wireshark - Network analyzer
    """
    
    CATEGORY_ICONS = {
        "flash": "⚡",
        "debugging": "🐛",
        "network": "🌐",
        "swftools": "🔧",
    }
    
    def __init__(self, parent, **kwargs):
        self.COLORS = get_colors()
        super().__init__(parent, fg_color=self.COLORS["bg_medium"], **kwargs)
        
        self.launcher = get_tool_launcher()
        self._tool_buttons: Dict[str, ctk.CTkButton] = {}
        self._status_labels: Dict[str, ctk.CTkLabel] = {}
        
        self._create_ui()
        self._start_status_monitor()
    
    def _create_ui(self):
        """Create the panel UI"""
        # Header
        header = ctk.CTkFrame(self, fg_color=self.COLORS["bg_dark"], height=60)
        header.pack(fill="x", padx=5, pady=5)
        header.pack_propagate(False)
        
        ctk.CTkLabel(
            header, 
            text="🛠️ TOOLS HUB",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=self.COLORS["accent_green"]
        ).pack(side="left", padx=15, pady=15)
        
        # Refresh button
        ctk.CTkButton(
            header,
            text="🔄 Refresh",
            width=100,
            fg_color=self.COLORS["bg_light"],
            hover_color=self.COLORS["accent_green"],
            command=self._refresh_tools
        ).pack(side="right", padx=10, pady=15)
        
        # Stop All button
        ctk.CTkButton(
            header,
            text="⏹️ Stop All",
            width=100,
            fg_color=self.COLORS["accent_red"],
            hover_color="#ff6666",
            command=self._stop_all_tools
        ).pack(side="right", padx=5, pady=15)
        
        # Main content with scrollable frame
        self.content = ctk.CTkScrollableFrame(
            self, 
            fg_color="transparent",
            scrollbar_fg_color=self.COLORS["bg_light"]
        )
        self.content.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Create category sections
        self._create_category_sections()
        
        # Quick launch bar at bottom
        self._create_quick_launch_bar()
    
    def _create_category_sections(self):
        """Create sections for each tool category"""
        categories = {
            "flash": "Flash Development",
            "debugging": "Debugging & Analysis",
            "network": "Network Tools",
            "swftools": "SWF Utilities"
        }
        
        for cat_id, cat_name in categories.items():
            tools = self.launcher.get_tools_by_category(cat_id)
            if tools:
                self._create_category_section(cat_id, cat_name, tools)
    
    def _create_category_section(self, category_id: str, category_name: str, 
                                  tools: Dict[str, ToolConfig]):
        """Create a single category section"""
        icon = self.CATEGORY_ICONS.get(category_id, "🔧")
        
        # Section frame
        section = ctk.CTkFrame(self.content, fg_color=self.COLORS["bg_dark"])
        section.pack(fill="x", padx=5, pady=5)
        
        # Section header
        header = ctk.CTkFrame(section, fg_color="transparent")
        header.pack(fill="x", padx=10, pady=(10, 5))
        
        ctk.CTkLabel(
            header,
            text=f"{icon} {category_name}",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=self.COLORS["accent_cyan"]
        ).pack(side="left")
        
        # Tools grid
        tools_frame = ctk.CTkFrame(section, fg_color="transparent")
        tools_frame.pack(fill="x", padx=10, pady=(0, 10))
        
        col = 0
        row = 0
        max_cols = 3
        
        for tool_id, config in tools.items():
            self._create_tool_card(tools_frame, tool_id, config, row, col)
            col += 1
            if col >= max_cols:
                col = 0
                row += 1
    
    def _create_tool_card(self, parent, tool_id: str, config: ToolConfig, 
                          row: int, col: int):
        """Create a tool card with launch button and status"""
        card = ctk.CTkFrame(parent, fg_color=self.COLORS["bg_light"], width=200, height=100)
        card.grid(row=row, column=col, padx=5, pady=5, sticky="nsew")
        card.grid_propagate(False)
        
        parent.grid_columnconfigure(col, weight=1)
        
        # Tool icon and name
        name_frame = ctk.CTkFrame(card, fg_color="transparent")
        name_frame.pack(fill="x", padx=10, pady=(10, 5))
        
        ctk.CTkLabel(
            name_frame,
            text=config.icon,
            font=ctk.CTkFont(size=20)
        ).pack(side="left")
        
        ctk.CTkLabel(
            name_frame,
            text=config.name,
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=self.COLORS["text_primary"]
        ).pack(side="left", padx=5)
        
        # Status indicator
        status = self.launcher.get_tool_status(tool_id)
        status_text, status_color = self._get_status_display(status)
        
        status_label = ctk.CTkLabel(
            card,
            text=status_text,
            font=ctk.CTkFont(size=10),
            text_color=status_color
        )
        status_label.pack(anchor="w", padx=10)
        self._status_labels[tool_id] = status_label
        
        # Launch/Stop button
        button_frame = ctk.CTkFrame(card, fg_color="transparent")
        button_frame.pack(fill="x", padx=10, pady=(5, 10))
        
        if status == ToolStatus.RUNNING:
            btn = ctk.CTkButton(
                button_frame,
                text="⏹️ Stop",
                width=80,
                height=28,
                fg_color=self.COLORS["accent_red"],
                hover_color="#ff6666",
                command=lambda tid=tool_id: self._stop_tool(tid)
            )
        else:
            btn = ctk.CTkButton(
                button_frame,
                text="▶️ Launch",
                width=80,
                height=28,
                fg_color=self.COLORS["accent_green"],
                hover_color="#66ff66",
                text_color="black",
                command=lambda tid=tool_id: self._launch_tool(tid)
            )
        btn.pack(side="left")
        self._tool_buttons[tool_id] = btn
        
        # CLI indicator
        if config.supports_cli:
            ctk.CTkLabel(
                button_frame,
                text="CLI",
                font=ctk.CTkFont(size=9),
                text_color=self.COLORS["accent_cyan"]
            ).pack(side="right", padx=5)
    
    def _create_quick_launch_bar(self):
        """Create quick launch bar at bottom"""
        bar = ctk.CTkFrame(self, fg_color=self.COLORS["bg_dark"], height=50)
        bar.pack(fill="x", side="bottom", padx=5, pady=5)
        bar.pack_propagate(False)
        
        ctk.CTkLabel(
            bar,
            text="Quick Launch:",
            font=ctk.CTkFont(size=11),
            text_color=self.COLORS["text_secondary"]
        ).pack(side="left", padx=10, pady=10)
        
        # Quick launch buttons for main tools
        quick_tools = [
            ("flashbrowser", "🌐 Flash"),
            ("dnspy", "🔬 dnSpy"),
            ("fiddler", "🔍 Fiddler"),
            ("swfdump", "📊 Dump")
        ]
        
        for tool_id, label in quick_tools:
            if self.launcher.get_tool_path(tool_id):
                btn = ctk.CTkButton(
                    bar,
                    text=label,
                    width=80,
                    height=30,
                    fg_color=self.COLORS["bg_light"],
                    hover_color=self.COLORS["accent_green"],
                    command=lambda tid=tool_id: self._launch_tool(tid)
                )
                btn.pack(side="left", padx=3, pady=10)
    
    def _get_status_display(self, status: ToolStatus) -> tuple:
        """Get status text and color"""
        status_map = {
            ToolStatus.NOT_FOUND: ("⚫ Not Found", self.COLORS["text_secondary"]),
            ToolStatus.AVAILABLE: ("🟢 Available", self.COLORS["accent_green"]),
            ToolStatus.RUNNING: ("🔵 Running", self.COLORS["accent_cyan"]),
            ToolStatus.ERROR: ("🔴 Error", self.COLORS["accent_red"]),
            ToolStatus.STOPPED: ("🟡 Stopped", self.COLORS["warning"]),
        }
        return status_map.get(status, ("⚫ Unknown", self.COLORS["text_secondary"]))
    
    def _launch_tool(self, tool_id: str):
        """Launch a tool"""
        try:
            self.launcher.launch(tool_id)
            self._update_tool_status(tool_id)
        except FileNotFoundError as e:
            messagebox.showerror("Tool Not Found", str(e))
        except Exception as e:
            messagebox.showerror("Launch Error", f"Failed to launch: {e}")
    
    def _stop_tool(self, tool_id: str):
        """Stop a running tool"""
        self.launcher.stop(tool_id)
        self._update_tool_status(tool_id)
    
    def _stop_all_tools(self):
        """Stop all running tools"""
        if messagebox.askyesno("Confirm", "Stop all running tools?"):
            self.launcher.stop_all()
            self._refresh_tools()
    
    def _update_tool_status(self, tool_id: str):
        """Update status display for a single tool"""
        if tool_id in self._status_labels:
            status = self.launcher.get_tool_status(tool_id)
            text, color = self._get_status_display(status)
            self._status_labels[tool_id].configure(text=text, text_color=color)
            
            # Update button
            if tool_id in self._tool_buttons:
                btn = self._tool_buttons[tool_id]
                if status == ToolStatus.RUNNING:
                    btn.configure(
                        text="⏹️ Stop",
                        fg_color=self.COLORS["accent_red"],
                        command=lambda tid=tool_id: self._stop_tool(tid)
                    )
                else:
                    btn.configure(
                        text="▶️ Launch",
                        fg_color=self.COLORS["accent_green"],
                        command=lambda tid=tool_id: self._launch_tool(tid)
                    )
    
    def _refresh_tools(self):
        """Refresh all tool statuses"""
        for tool_id in self._status_labels.keys():
            self._update_tool_status(tool_id)
    
    def _start_status_monitor(self):
        """Start background thread to monitor tool status"""
        def monitor():
            while True:
                time.sleep(5)
                try:
                    self.after(0, self._refresh_tools)
                except Exception:
                    break
        
        thread = threading.Thread(target=monitor, daemon=True)
        thread.start()
    
    # Public methods for external integration
    
    def launch_flashbrowser(self, swf_path: Optional[str] = None):
        """Launch FlashBrowser with optional SWF"""
        self.launcher.launch_flashbrowser(swf_path)
        self._update_tool_status("flashbrowser")
    
    def launch_dnspy(self, assembly_path: Optional[str] = None):
        """Launch dnSpy with optional assembly"""
        self.launcher.launch_dnspy(assembly_path)
        self._update_tool_status("dnspy")
    
    def launch_fiddler(self):
        """Launch Fiddler"""
        self.launcher.launch_fiddler()
        self._update_tool_status("fiddler")
