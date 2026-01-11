"""
Svony Studio - Army Dialog
Create and dispatch armies with hero selection and troop configuration
Based on RoboEvony/AutoEvony UI analysis
"""
import customtkinter as ctk
import tkinter as tk
from tkinter import ttk, messagebox
from typing import Dict, List, Optional, Callable, Any


class ArmyDialog(ctk.CTkToplevel):
    """New Army creation dialog with troop grid and hero selection"""
    
    COLORS = {
        "bg_dark": "#0a0a0a",
        "bg_medium": "#1a1a1a",
        "bg_light": "#2a2a2a",
        "accent_green": "#00ff00",
        "accent_orange": "#ff9900",
        "accent_red": "#ff5555",
        "accent_blue": "#3399ff",
        "text_primary": "#e0e0e0",
        "text_secondary": "#808080",
    }
    
    TROOP_TYPES = [
        ("Worker", "⛏️", 1),
        ("Warrior", "🗡️", 1),
        ("Scout", "🔭", 2),
        ("Pikeman", "🔱", 1),
        ("Swordsman", "⚔️", 1),
        ("Archer", "🏹", 1),
        ("Cavalry", "🐴", 3),
        ("Cataphract", "🛡️", 4),
        ("Transporter", "📦", 2),
        ("Ballista", "🎯", 6),
        ("Ram", "🪵", 6),
        ("Catapult", "💥", 8),
    ]
    
    MISSION_TYPES = [
        ("Attack", "⚔️"),
        ("Scout", "🔭"),
        ("Transport", "📦"),
        ("Reinforce", "🛡️"),
        ("Reassign", "↔️"),
    ]
    
    def __init__(self, parent, city: Optional[Dict] = None,
                 heroes: Optional[List[Dict]] = None,
                 on_dispatch: Optional[Callable] = None):
        super().__init__(parent)
        
        self.city = city or {}
        self.heroes = heroes or []
        self.on_dispatch = on_dispatch
        self.troop_entries: Dict[str, ctk.CTkEntry] = {}
        
        self.title("New Army")
        self.geometry("700x600")
        self.configure(fg_color=self.COLORS["bg_dark"])
        self.transient(parent)
        self.grab_set()
        
        self._create_ui()
    
    def _create_ui(self):
        """Create dialog UI"""
        # Header
        header = ctk.CTkFrame(self, fg_color=self.COLORS["bg_medium"], height=50)
        header.pack(fill="x", padx=10, pady=10)
        header.pack_propagate(False)
        
        ctk.CTkLabel(header, text="⚔️ NEW ARMY",
                     font=ctk.CTkFont(size=18, weight="bold"),
                     text_color=self.COLORS["accent_green"]).pack(side="left", padx=15, pady=10)
        
        city_name = self.city.get("name", "Unknown City")
        ctk.CTkLabel(header, text=f"From: {city_name}",
                     text_color=self.COLORS["text_secondary"]).pack(side="right", padx=15)
        
        # Main content
        content = ctk.CTkFrame(self, fg_color=self.COLORS["bg_medium"])
        content.pack(fill="both", expand=True, padx=10, pady=5)
        
        # Left side: Target & Hero selection
        left_frame = ctk.CTkFrame(content, fg_color=self.COLORS["bg_light"], width=280)
        left_frame.pack(side="left", fill="y", padx=5, pady=5)
        left_frame.pack_propagate(False)
        
        # Mission type
        ctk.CTkLabel(left_frame, text="Mission Type",
                     font=ctk.CTkFont(weight="bold"),
                     text_color=self.COLORS["accent_orange"]).pack(pady=(10, 5), padx=10, anchor="w")
        
        self.mission_var = ctk.StringVar(value="Attack")
        mission_frame = ctk.CTkFrame(left_frame, fg_color="transparent")
        mission_frame.pack(fill="x", padx=10, pady=5)
        
        for mission, icon in self.MISSION_TYPES:
            ctk.CTkRadioButton(mission_frame, text=f"{icon} {mission}",
                               variable=self.mission_var, value=mission,
                               fg_color=self.COLORS["accent_green"]).pack(anchor="w", pady=2)
        
        # Target coordinates
        ctk.CTkLabel(left_frame, text="Target Coordinates",
                     font=ctk.CTkFont(weight="bold"),
                     text_color=self.COLORS["accent_orange"]).pack(pady=(15, 5), padx=10, anchor="w")
        
        coord_frame = ctk.CTkFrame(left_frame, fg_color="transparent")
        coord_frame.pack(fill="x", padx=10, pady=5)
        
        ctk.CTkLabel(coord_frame, text="X:").pack(side="left")
        self.coord_x = ctk.CTkEntry(coord_frame, width=80, fg_color=self.COLORS["bg_dark"])
        self.coord_x.pack(side="left", padx=5)
        
        ctk.CTkLabel(coord_frame, text="Y:").pack(side="left", padx=(10, 0))
        self.coord_y = ctk.CTkEntry(coord_frame, width=80, fg_color=self.COLORS["bg_dark"])
        self.coord_y.pack(side="left", padx=5)
        
        # Quick target buttons
        target_frame = ctk.CTkFrame(left_frame, fg_color="transparent")
        target_frame.pack(fill="x", padx=10, pady=5)
        
        ctk.CTkButton(target_frame, text="Valley", width=60,
                      fg_color=self.COLORS["bg_dark"],
                      command=lambda: self._set_target_type("valley")).pack(side="left", padx=2)
        ctk.CTkButton(target_frame, text="NPC", width=60,
                      fg_color=self.COLORS["bg_dark"],
                      command=lambda: self._set_target_type("npc")).pack(side="left", padx=2)
        ctk.CTkButton(target_frame, text="Player", width=60,
                      fg_color=self.COLORS["bg_dark"],
                      command=lambda: self._set_target_type("player")).pack(side="left", padx=2)
        
        # Hero selection
        ctk.CTkLabel(left_frame, text="Select Hero",
                     font=ctk.CTkFont(weight="bold"),
                     text_color=self.COLORS["accent_orange"]).pack(pady=(15, 5), padx=10, anchor="w")
        
        hero_names = ["(No Hero)"] + [h.get("name", "Unknown") for h in self.heroes]
        self.hero_var = ctk.StringVar(value="(No Hero)")
        self.hero_dropdown = ctk.CTkOptionMenu(left_frame, values=hero_names,
                                                variable=self.hero_var,
                                                fg_color=self.COLORS["bg_dark"],
                                                width=240)
        self.hero_dropdown.pack(padx=10, pady=5)
        
        # March info
        info_frame = ctk.CTkFrame(left_frame, fg_color=self.COLORS["bg_dark"])
        info_frame.pack(fill="x", padx=10, pady=15)
        
        ctk.CTkLabel(info_frame, text="March Time: --:--:--",
                     text_color=self.COLORS["text_secondary"]).pack(pady=5)
        ctk.CTkLabel(info_frame, text="Carry Capacity: 0",
                     text_color=self.COLORS["text_secondary"]).pack(pady=5)
        
        # Right side: Troop grid
        right_frame = ctk.CTkFrame(content, fg_color=self.COLORS["bg_light"])
        right_frame.pack(side="right", fill="both", expand=True, padx=5, pady=5)
        
        ctk.CTkLabel(right_frame, text="Select Troops",
                     font=ctk.CTkFont(weight="bold"),
                     text_color=self.COLORS["accent_green"]).pack(pady=10)
        
        # Troop grid
        troop_grid = ctk.CTkFrame(right_frame, fg_color="transparent")
        troop_grid.pack(fill="both", expand=True, padx=10, pady=5)
        
        for i, (troop, icon, speed) in enumerate(self.TROOP_TYPES):
            row = i // 2
            col = i % 2
            
            cell = ctk.CTkFrame(troop_grid, fg_color=self.COLORS["bg_dark"])
            cell.grid(row=row, column=col, padx=5, pady=5, sticky="ew")
            
            # Troop icon and name
            label_frame = ctk.CTkFrame(cell, fg_color="transparent")
            label_frame.pack(fill="x", padx=5, pady=2)
            
            ctk.CTkLabel(label_frame, text=f"{icon} {troop}",
                        text_color=self.COLORS["text_primary"]).pack(side="left")
            ctk.CTkLabel(label_frame, text=f"(Spd: {speed})",
                        text_color=self.COLORS["text_secondary"],
                        font=ctk.CTkFont(size=10)).pack(side="right")
            
            # Available and input
            input_frame = ctk.CTkFrame(cell, fg_color="transparent")
            input_frame.pack(fill="x", padx=5, pady=2)
            
            ctk.CTkLabel(input_frame, text="Avail: 0",
                        text_color=self.COLORS["text_secondary"],
                        font=ctk.CTkFont(size=10)).pack(side="left")
            
            entry = ctk.CTkEntry(input_frame, width=80,
                                  fg_color=self.COLORS["bg_medium"],
                                  placeholder_text="0")
            entry.pack(side="right")
            self.troop_entries[troop] = entry
            
            # Max button
            ctk.CTkButton(input_frame, text="Max", width=40,
                          fg_color=self.COLORS["bg_light"],
                          font=ctk.CTkFont(size=10),
                          command=lambda t=troop: self._set_max_troops(t)).pack(side="right", padx=2)
        
        # Configure grid columns to expand
        troop_grid.columnconfigure(0, weight=1)
        troop_grid.columnconfigure(1, weight=1)
        
        # Preset buttons
        preset_frame = ctk.CTkFrame(right_frame, fg_color="transparent")
        preset_frame.pack(fill="x", padx=10, pady=5)
        
        ctk.CTkButton(preset_frame, text="Save Preset", width=100,
                      fg_color=self.COLORS["bg_dark"],
                      command=self._save_preset).pack(side="left", padx=5)
        ctk.CTkButton(preset_frame, text="Load Preset", width=100,
                      fg_color=self.COLORS["bg_dark"],
                      command=self._load_preset).pack(side="left", padx=5)
        ctk.CTkButton(preset_frame, text="Clear All", width=80,
                      fg_color=self.COLORS["bg_dark"],
                      command=self._clear_all).pack(side="right", padx=5)
        
        # Bottom buttons
        btn_frame = ctk.CTkFrame(self, fg_color="transparent", height=50)
        btn_frame.pack(fill="x", padx=10, pady=10)
        btn_frame.pack_propagate(False)
        
        ctk.CTkButton(btn_frame, text="Cancel", width=100,
                      fg_color=self.COLORS["bg_light"],
                      command=self.destroy).pack(side="left", padx=10)
        
        ctk.CTkButton(btn_frame, text="Dispatch Army", width=150,
                      fg_color=self.COLORS["accent_green"], text_color="black",
                      font=ctk.CTkFont(weight="bold"),
                      command=self._dispatch).pack(side="right", padx=10)
    
    def _set_target_type(self, target_type: str):
        """Set target type and show appropriate selector"""
        pass  # Would open target selection dialog
    
    def _set_max_troops(self, troop_type: str):
        """Set maximum available troops"""
        if troop_type in self.troop_entries:
            self.troop_entries[troop_type].delete(0, "end")
            self.troop_entries[troop_type].insert(0, "999999")  # Placeholder
    
    def _save_preset(self):
        """Save current configuration as preset"""
        messagebox.showinfo("Save Preset", "Preset saved!")
    
    def _load_preset(self):
        """Load a saved preset"""
        messagebox.showinfo("Load Preset", "Select a preset to load")
    
    def _clear_all(self):
        """Clear all troop entries"""
        for entry in self.troop_entries.values():
            entry.delete(0, "end")
    
    def _dispatch(self):
        """Dispatch the army"""
        # Validate input
        try:
            x = int(self.coord_x.get() or 0)
            y = int(self.coord_y.get() or 0)
        except ValueError:
            messagebox.showerror("Error", "Invalid coordinates")
            return
        
        if x <= 0 or y <= 0:
            messagebox.showerror("Error", "Please enter valid coordinates")
            return
        
        # Collect troop counts
        troops = {}
        total_troops = 0
        for troop, entry in self.troop_entries.items():
            try:
                count = int(entry.get() or 0)
                if count > 0:
                    troops[troop] = count
                    total_troops += count
            except ValueError:
                pass
        
        if total_troops == 0:
            messagebox.showerror("Error", "Please select at least one troop")
            return
        
        # Create army data
        army = {
            "mission": self.mission_var.get(),
            "target_x": x,
            "target_y": y,
            "hero": self.hero_var.get() if self.hero_var.get() != "(No Hero)" else None,
            "troops": troops,
            "total_troops": total_troops,
        }
        
        if self.on_dispatch:
            self.on_dispatch(army)
        
        messagebox.showinfo("Army Dispatched", 
                           f"Dispatching {total_troops:,} troops to ({x}, {y})")
        self.destroy()
