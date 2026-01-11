"""
Svony Studio - City Panel
Multi-city bot interface with tabs, troop tables, and resource display
Based on RoboEvony/AutoEvony UI analysis
"""
import customtkinter as ctk
import tkinter as tk
from tkinter import ttk
from typing import Dict, List, Optional, Callable, Any
from datetime import datetime
import threading
import time

from src.theme.ui_colors import get_colors


class CityPanel(ctk.CTkFrame):
    """Multi-city bot interface panel with real-time updates"""
    
    TROOP_TYPES = [
        "Worker", "Warrior", "Scout", "Pikeman", "Swordsman",
        "Archer", "Cavalry", "Cataphract", "Transporter", "Ballista",
        "Ram", "Catapult", "Trabuchet"
    ]
    
    RESOURCE_TYPES = ["Gold", "Food", "Wood", "Stone", "Iron"]
    
    def __init__(self, parent, on_city_change: Optional[Callable] = None,
                 on_pause: Optional[Callable] = None,
                 on_refresh: Optional[Callable] = None):
        self.COLORS = get_colors()
        super().__init__(parent, fg_color=self.COLORS["bg_medium"])
        
        self.on_city_change = on_city_change
        self.on_pause = on_pause
        self.on_refresh = on_refresh
        
        self.cities: List[Dict] = []
        self.current_city: Optional[Dict] = None
        self.is_paused = False
        self.is_connected = False
        self._update_thread: Optional[threading.Thread] = None
        self._running = True
        
        self._create_ui()
        self._start_clock()
    
    def _create_ui(self):
        """Create the panel UI"""
        # Top bar with clock and controls
        top_bar = ctk.CTkFrame(self, fg_color=self.COLORS["bg_dark"], height=40)
        top_bar.pack(fill="x", padx=5, pady=5)
        top_bar.pack_propagate(False)
        
        # Connection status
        self.status_indicator = ctk.CTkLabel(top_bar, text="●",
                                              text_color=self.COLORS["accent_red"],
                                              font=ctk.CTkFont(size=16))
        self.status_indicator.pack(side="left", padx=5)
        
        self.status_label = ctk.CTkLabel(top_bar, text="Disconnected",
                                          text_color=self.COLORS["text_secondary"])
        self.status_label.pack(side="left", padx=5)
        
        # Real-time clock
        self.clock_label = ctk.CTkLabel(top_bar, text="00:00:00",
                                         font=ctk.CTkFont(size=14, weight="bold"),
                                         text_color=self.COLORS["accent_green"])
        self.clock_label.pack(side="right", padx=10)
        
        ctk.CTkLabel(top_bar, text="Server Time:",
                     text_color=self.COLORS["text_secondary"]).pack(side="right")
        
        # Control buttons
        self.refresh_btn = ctk.CTkButton(top_bar, text="↻ Refresh", width=80,
                                          fg_color=self.COLORS["bg_light"],
                                          command=self._on_refresh)
        self.refresh_btn.pack(side="right", padx=5)
        
        self.pause_btn = ctk.CTkButton(top_bar, text="⏸ Pause", width=80,
                                        fg_color=self.COLORS["accent_orange"],
                                        text_color="black",
                                        command=self._toggle_pause)
        self.pause_btn.pack(side="right", padx=5)
        
        # City tabs
        self.city_tabs = ctk.CTkTabview(self, fg_color=self.COLORS["bg_dark"],
                                         segmented_button_fg_color=self.COLORS["bg_medium"],
                                         segmented_button_selected_color=self.COLORS["accent_green"])
        self.city_tabs.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Add placeholder city
        self._add_city_tab({"name": "No City", "id": 0})
        
        # Resource bar at bottom
        self._create_resource_bar()
    
    def _create_resource_bar(self):
        """Create resource display bar"""
        resource_bar = ctk.CTkFrame(self, fg_color=self.COLORS["bg_dark"], height=35)
        resource_bar.pack(fill="x", padx=5, pady=5)
        resource_bar.pack_propagate(False)
        
        self.resource_labels = {}
        
        resource_colors = {
            "Gold": "#ffd700",
            "Food": "#98fb98",
            "Wood": "#deb887",
            "Stone": "#808080",
            "Iron": "#b0c4de",
        }
        
        for res in self.RESOURCE_TYPES:
            frame = ctk.CTkFrame(resource_bar, fg_color="transparent")
            frame.pack(side="left", padx=10)
            
            ctk.CTkLabel(frame, text=f"{res}:", 
                        text_color=resource_colors.get(res, self.COLORS["text_secondary"]),
                        font=ctk.CTkFont(size=11)).pack(side="left")
            
            self.resource_labels[res] = ctk.CTkLabel(frame, text="0",
                                                      text_color=self.COLORS["text_primary"],
                                                      font=ctk.CTkFont(size=11, weight="bold"))
            self.resource_labels[res].pack(side="left", padx=3)
        
        # Population
        pop_frame = ctk.CTkFrame(resource_bar, fg_color="transparent")
        pop_frame.pack(side="right", padx=10)
        
        ctk.CTkLabel(pop_frame, text="Pop:", 
                    text_color=self.COLORS["accent_blue"]).pack(side="left")
        self.pop_label = ctk.CTkLabel(pop_frame, text="0/0",
                                       text_color=self.COLORS["text_primary"],
                                       font=ctk.CTkFont(weight="bold"))
        self.pop_label.pack(side="left", padx=3)
    
    def _add_city_tab(self, city: Dict):
        """Add a city tab with full interface"""
        name = city.get("name", f"City {city.get('id', 0)}")
        tab = self.city_tabs.add(name)
        
        # Main content area with horizontal split
        content = ctk.CTkFrame(tab, fg_color=self.COLORS["bg_medium"])
        content.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Left side: Troops
        left_frame = ctk.CTkFrame(content, fg_color=self.COLORS["bg_light"])
        left_frame.pack(side="left", fill="both", expand=True, padx=5, pady=5)
        
        ctk.CTkLabel(left_frame, text="⚔️ TROOPS",
                     font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=self.COLORS["accent_green"]).pack(pady=5)
        
        # Troops table
        troop_frame = ctk.CTkFrame(left_frame, fg_color=self.COLORS["bg_dark"])
        troop_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        columns = ("troop", "available", "training", "total")
        troop_tree = ttk.Treeview(troop_frame, columns=columns, show="headings", height=10)
        
        troop_tree.heading("troop", text="Troop Type")
        troop_tree.heading("available", text="Available")
        troop_tree.heading("training", text="Training")
        troop_tree.heading("total", text="Total")
        
        troop_tree.column("troop", width=120)
        troop_tree.column("available", width=80)
        troop_tree.column("training", width=80)
        troop_tree.column("total", width=80)
        
        # Add troop rows
        for troop in self.TROOP_TYPES:
            troop_tree.insert("", "end", values=(troop, "0", "0", "0"))
        
        troop_tree.pack(fill="both", expand=True)
        
        # Right side: Queues
        right_frame = ctk.CTkFrame(content, fg_color=self.COLORS["bg_light"], width=300)
        right_frame.pack(side="right", fill="y", padx=5, pady=5)
        right_frame.pack_propagate(False)
        
        # Building queue
        ctk.CTkLabel(right_frame, text="🏗️ BUILDING QUEUE",
                     font=ctk.CTkFont(size=11, weight="bold"),
                     text_color=self.COLORS["accent_orange"]).pack(pady=5)
        
        build_list = ctk.CTkTextbox(right_frame, height=80,
                                     fg_color=self.COLORS["bg_dark"],
                                     text_color=self.COLORS["text_primary"])
        build_list.pack(fill="x", padx=5, pady=2)
        build_list.insert("1.0", "No buildings in queue")
        build_list.configure(state="disabled")
        
        # Research queue
        ctk.CTkLabel(right_frame, text="📚 RESEARCH QUEUE",
                     font=ctk.CTkFont(size=11, weight="bold"),
                     text_color=self.COLORS["accent_blue"]).pack(pady=5)
        
        research_list = ctk.CTkTextbox(right_frame, height=80,
                                        fg_color=self.COLORS["bg_dark"],
                                        text_color=self.COLORS["text_primary"])
        research_list.pack(fill="x", padx=5, pady=2)
        research_list.insert("1.0", "No research in queue")
        research_list.configure(state="disabled")
        
        # Training queue
        ctk.CTkLabel(right_frame, text="⚔️ TRAINING QUEUE",
                     font=ctk.CTkFont(size=11, weight="bold"),
                     text_color=self.COLORS["accent_green"]).pack(pady=5)
        
        train_list = ctk.CTkTextbox(right_frame, height=80,
                                     fg_color=self.COLORS["bg_dark"],
                                     text_color=self.COLORS["text_primary"])
        train_list.pack(fill="x", padx=5, pady=2)
        train_list.insert("1.0", "No troops training")
        train_list.configure(state="disabled")
        
        # Action buttons
        btn_frame = ctk.CTkFrame(right_frame, fg_color="transparent")
        btn_frame.pack(fill="x", padx=5, pady=10)
        
        ctk.CTkButton(btn_frame, text="New Army",
                      fg_color=self.COLORS["accent_green"], text_color="black",
                      command=self._new_army).pack(fill="x", pady=2)
        ctk.CTkButton(btn_frame, text="Scout",
                      fg_color=self.COLORS["bg_dark"]).pack(fill="x", pady=2)
        ctk.CTkButton(btn_frame, text="Transport",
                      fg_color=self.COLORS["bg_dark"]).pack(fill="x", pady=2)
    
    def _start_clock(self):
        """Start real-time clock update"""
        def update_clock():
            while self._running:
                now = datetime.now()
                time_str = now.strftime("%H:%M:%S")
                try:
                    self.after(0, lambda t=time_str: self.clock_label.configure(text=t))
                except:
                    pass
                time.sleep(1)
        
        self._update_thread = threading.Thread(target=update_clock, daemon=True)
        self._update_thread.start()
    
    def _toggle_pause(self):
        """Toggle pause state"""
        self.is_paused = not self.is_paused
        if self.is_paused:
            self.pause_btn.configure(text="▶ Resume", fg_color=self.COLORS["accent_green"])
        else:
            self.pause_btn.configure(text="⏸ Pause", fg_color=self.COLORS["accent_orange"])
        
        if self.on_pause:
            self.on_pause(self.is_paused)
    
    def _on_refresh(self):
        """Handle refresh button"""
        if self.on_refresh:
            self.on_refresh()
    
    def _new_army(self):
        """Open new army dialog"""
        from .army_dialog import ArmyDialog
        try:
            ArmyDialog(self, self.current_city)
        except:
            pass  # Dialog not yet created
    
    def set_connected(self, connected: bool):
        """Update connection status"""
        self.is_connected = connected
        if connected:
            self.status_indicator.configure(text_color=self.COLORS["accent_green"])
            self.status_label.configure(text="Connected")
        else:
            self.status_indicator.configure(text_color=self.COLORS["accent_red"])
            self.status_label.configure(text="Disconnected")
    
    def set_cities(self, cities: List[Dict]):
        """Set available cities"""
        self.cities = cities
        
        # Remove old tabs
        for tab_name in list(self.city_tabs._tab_dict.keys()):
            self.city_tabs.delete(tab_name)
        
        # Add new tabs
        for city in cities:
            self._add_city_tab(city)
        
        if cities:
            self.current_city = cities[0]
    
    def update_resources(self, resources: Dict[str, int]):
        """Update resource display"""
        for res, value in resources.items():
            if res in self.resource_labels:
                formatted = f"{value:,}"
                self.resource_labels[res].configure(text=formatted)
    
    def update_population(self, current: int, max_pop: int):
        """Update population display"""
        self.pop_label.configure(text=f"{current:,}/{max_pop:,}")
    
    def destroy(self):
        """Clean up on destroy"""
        self._running = False
        super().destroy()
