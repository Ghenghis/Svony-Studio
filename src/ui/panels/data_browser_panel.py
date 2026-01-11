"""
Svony Studio - Data Browser Panel
Browse and analyze Evony game data (troops, buildings, tech, items)
"""
import customtkinter as ctk
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from typing import Dict, List, Optional, Any
import json
import os
from pathlib import Path

from src.theme.ui_colors import get_colors


class DataBrowserPanel(ctk.CTkFrame):
    """Game data browser panel for troops, buildings, tech, items"""
    
    TROOP_DATA = {
        "Worker": {"food": 50, "lumber": 150, "stone": 0, "iron": 10, "pop": 1, "time": 15, "attack": 5, "defense": 5, "life": 20, "speed": 180, "range": 20, "load": 20},
        "Warrior": {"food": 100, "lumber": 50, "stone": 0, "iron": 30, "pop": 1, "time": 20, "attack": 50, "defense": 50, "life": 100, "speed": 200, "range": 20, "load": 10},
        "Scout": {"food": 100, "lumber": 100, "stone": 0, "iron": 50, "pop": 2, "time": 30, "attack": 20, "defense": 20, "life": 50, "speed": 3000, "range": 20, "load": 5},
        "Pikeman": {"food": 250, "lumber": 100, "stone": 0, "iron": 150, "pop": 1, "time": 40, "attack": 150, "defense": 150, "life": 200, "speed": 300, "range": 20, "load": 15},
        "Swordsman": {"food": 200, "lumber": 50, "stone": 0, "iron": 250, "pop": 1, "time": 50, "attack": 200, "defense": 180, "life": 250, "speed": 275, "range": 20, "load": 20},
        "Archer": {"food": 300, "lumber": 350, "stone": 0, "iron": 100, "pop": 1, "time": 45, "attack": 120, "defense": 50, "life": 100, "speed": 250, "range": 1200, "load": 10},
        "Cavalry": {"food": 500, "lumber": 100, "stone": 0, "iron": 350, "pop": 3, "time": 90, "attack": 250, "defense": 180, "life": 300, "speed": 1000, "range": 20, "load": 30},
        "Cataphract": {"food": 750, "lumber": 200, "stone": 0, "iron": 500, "pop": 4, "time": 150, "attack": 350, "defense": 350, "life": 500, "speed": 750, "range": 20, "load": 45},
        "Transporter": {"food": 200, "lumber": 500, "stone": 0, "iron": 200, "pop": 2, "time": 60, "attack": 10, "defense": 10, "life": 100, "speed": 150, "range": 20, "load": 5000},
        "Ballista": {"food": 900, "lumber": 600, "stone": 0, "iron": 400, "pop": 6, "time": 300, "attack": 450, "defense": 160, "life": 320, "speed": 100, "range": 1400, "load": 50},
        "Ram": {"food": 1000, "lumber": 800, "stone": 0, "iron": 500, "pop": 6, "time": 400, "attack": 200, "defense": 300, "life": 600, "speed": 120, "range": 20, "load": 60},
        "Catapult": {"food": 1500, "lumber": 1000, "stone": 500, "iron": 800, "pop": 8, "time": 600, "attack": 600, "defense": 200, "life": 480, "speed": 80, "range": 1500, "load": 75},
    }
    
    BUILDING_DATA = {
        "Cottage": {"description": "Increases population limit", "max_level": 10, "unlocks_at": 1},
        "Barracks": {"description": "Train infantry troops", "max_level": 10, "unlocks_at": 1},
        "Inn": {"description": "Recruit heroes", "max_level": 10, "unlocks_at": 2},
        "Feasting Hall": {"description": "Manage heroes", "max_level": 10, "unlocks_at": 3},
        "Embassy": {"description": "Alliance features", "max_level": 10, "unlocks_at": 2},
        "Marketplace": {"description": "Trade resources", "max_level": 10, "unlocks_at": 3},
        "Academy": {"description": "Research technologies", "max_level": 10, "unlocks_at": 2},
        "Rally Spot": {"description": "Deploy armies", "max_level": 10, "unlocks_at": 1},
        "Beacon Tower": {"description": "Scout warnings", "max_level": 10, "unlocks_at": 3},
        "Forge": {"description": "Improve equipment", "max_level": 10, "unlocks_at": 5},
        "Workshop": {"description": "Build siege weapons", "max_level": 10, "unlocks_at": 4},
        "Stable": {"description": "Train cavalry", "max_level": 10, "unlocks_at": 4},
        "Relief Station": {"description": "Increase march speed", "max_level": 10, "unlocks_at": 5},
        "Town Hall": {"description": "City center, upgrade limit", "max_level": 10, "unlocks_at": 1},
        "Walls": {"description": "City defense", "max_level": 10, "unlocks_at": 1},
        "Warehouse": {"description": "Protect resources", "max_level": 10, "unlocks_at": 1},
        "Farm": {"description": "Produce food", "max_level": 10, "unlocks_at": 1},
        "Sawmill": {"description": "Produce lumber", "max_level": 10, "unlocks_at": 1},
        "Quarry": {"description": "Produce stone", "max_level": 10, "unlocks_at": 1},
        "Ironmine": {"description": "Produce iron", "max_level": 10, "unlocks_at": 1},
    }
    
    TECH_DATA = {
        "Military": {
            "Military Science": {"max": 10, "desc": "Reduce training time"},
            "Iron Working": {"max": 10, "desc": "Increase troop attack"},
            "Medicine": {"max": 10, "desc": "Increase troop life"},
            "Horseback Riding": {"max": 10, "desc": "Increase cavalry stats"},
            "Archery": {"max": 10, "desc": "Increase archer stats"},
            "Compass": {"max": 10, "desc": "Increase march speed"},
            "Military Tradition": {"max": 10, "desc": "Increase army size"},
        },
        "Economy": {
            "Agriculture": {"max": 10, "desc": "Increase food production"},
            "Lumbering": {"max": 10, "desc": "Increase lumber production"},
            "Masonry": {"max": 10, "desc": "Increase stone production"},
            "Mining": {"max": 10, "desc": "Increase iron production"},
            "Metal Casting": {"max": 10, "desc": "Increase gold production"},
            "Logistics": {"max": 10, "desc": "Increase troop load"},
            "Stockpile": {"max": 10, "desc": "Increase warehouse capacity"},
        },
        "Defense": {
            "Construction": {"max": 10, "desc": "Reduce building time"},
            "Engineering": {"max": 10, "desc": "Increase wall defense"},
            "Privateering": {"max": 10, "desc": "Plunder bonus"},
            "Informatics": {"max": 10, "desc": "Improve scouting"},
        },
    }
    
    def __init__(self, parent, **kwargs):
        self.COLORS = get_colors()
        super().__init__(parent, fg_color=self.COLORS["bg_medium"], **kwargs)
        self._create_ui()
    
    def _create_ui(self):
        """Create the panel UI"""
        # Header
        header = ctk.CTkFrame(self, fg_color=self.COLORS["bg_dark"], height=50)
        header.pack(fill="x", padx=5, pady=5)
        header.pack_propagate(False)
        
        ctk.CTkLabel(header, text="📊 GAME DATA BROWSER",
                     font=ctk.CTkFont(size=16, weight="bold"),
                     text_color=self.COLORS["accent_cyan"]).pack(side="left", padx=15, pady=10)
        
        # Load data button
        ctk.CTkButton(header, text="📂 Load XML Data", width=120,
                      fg_color=self.COLORS["bg_light"],
                      command=self._load_xml_data).pack(side="right", padx=10, pady=10)
        
        # Main tabs
        self.data_tabs = ctk.CTkTabview(self, fg_color=self.COLORS["bg_dark"],
                                         segmented_button_fg_color=self.COLORS["bg_medium"],
                                         segmented_button_selected_color=self.COLORS["accent_cyan"])
        self.data_tabs.pack(fill="both", expand=True, padx=5, pady=5)
        
        self.data_tabs.add("⚔️ Troops")
        self.data_tabs.add("🏛️ Buildings")
        self.data_tabs.add("📚 Technology")
        self.data_tabs.add("📦 Items")
        self.data_tabs.add("🧮 Calculator")
        
        self._create_troops_tab()
        self._create_buildings_tab()
        self._create_tech_tab()
        self._create_items_tab()
        self._create_calculator_tab()
    
    def _create_troops_tab(self):
        """Create troops data tab"""
        tab = self.data_tabs.tab("⚔️ Troops")
        
        # Toolbar
        toolbar = ctk.CTkFrame(tab, fg_color=self.COLORS["bg_light"], height=35)
        toolbar.pack(fill="x", padx=5, pady=5)
        toolbar.pack_propagate(False)
        
        ctk.CTkLabel(toolbar, text="Filter:",
                     text_color=self.COLORS["text_secondary"]).pack(side="left", padx=10, pady=5)
        
        self.troop_filter = ctk.CTkEntry(toolbar, width=200,
                                          fg_color=self.COLORS["bg_dark"],
                                          placeholder_text="Search troops...")
        self.troop_filter.pack(side="left", padx=5)
        self.troop_filter.bind("<KeyRelease>", self._filter_troops)
        
        # Troop table
        table_frame = ctk.CTkFrame(tab, fg_color=self.COLORS["bg_dark"])
        table_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        columns = ("name", "food", "lumber", "iron", "pop", "time", "attack", "defense", "life", "speed", "load")
        self.troop_tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=15)
        
        col_widths = {"name": 100, "food": 60, "lumber": 60, "iron": 60, "pop": 40, 
                      "time": 50, "attack": 60, "defense": 60, "life": 50, "speed": 60, "load": 50}
        
        for col in columns:
            self.troop_tree.heading(col, text=col.title())
            self.troop_tree.column(col, width=col_widths.get(col, 60))
        
        vsb = ttk.Scrollbar(table_frame, orient="vertical", command=self.troop_tree.yview)
        self.troop_tree.configure(yscrollcommand=vsb.set)
        
        self.troop_tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        
        # Populate with data
        self._populate_troops()
        
        # Detail panel
        detail_frame = ctk.CTkFrame(tab, fg_color=self.COLORS["bg_light"], height=120)
        detail_frame.pack(fill="x", padx=5, pady=5)
        
        self.troop_detail = ctk.CTkTextbox(detail_frame, height=100,
                                            fg_color=self.COLORS["bg_dark"],
                                            text_color=self.COLORS["text_primary"])
        self.troop_detail.pack(fill="both", expand=True, padx=5, pady=5)
        self.troop_detail.insert("1.0", "Select a troop to view details...")
        
        self.troop_tree.bind("<<TreeviewSelect>>", self._on_troop_select)
    
    def _create_buildings_tab(self):
        """Create buildings data tab"""
        tab = self.data_tabs.tab("🏛️ Buildings")
        
        # Building list
        list_frame = ctk.CTkFrame(tab, fg_color=self.COLORS["bg_dark"])
        list_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        columns = ("name", "description", "max_level", "unlocks_at")
        self.building_tree = ttk.Treeview(list_frame, columns=columns, show="headings", height=18)
        
        self.building_tree.heading("name", text="Building")
        self.building_tree.heading("description", text="Description")
        self.building_tree.heading("max_level", text="Max Level")
        self.building_tree.heading("unlocks_at", text="Unlocks At")
        
        self.building_tree.column("name", width=120)
        self.building_tree.column("description", width=250)
        self.building_tree.column("max_level", width=80)
        self.building_tree.column("unlocks_at", width=80)
        
        self.building_tree.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Populate
        for name, data in self.BUILDING_DATA.items():
            self.building_tree.insert("", "end", values=(
                name, data["description"], data["max_level"], f"TH {data['unlocks_at']}"
            ))
    
    def _create_tech_tab(self):
        """Create technology data tab"""
        tab = self.data_tabs.tab("📚 Technology")
        
        # Tech tree view
        tree_frame = ctk.CTkFrame(tab, fg_color=self.COLORS["bg_dark"])
        tree_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        columns = ("name", "category", "max_level", "description")
        self.tech_tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=18)
        
        self.tech_tree.heading("name", text="Technology")
        self.tech_tree.heading("category", text="Category")
        self.tech_tree.heading("max_level", text="Max Level")
        self.tech_tree.heading("description", text="Effect")
        
        self.tech_tree.column("name", width=150)
        self.tech_tree.column("category", width=100)
        self.tech_tree.column("max_level", width=80)
        self.tech_tree.column("description", width=250)
        
        self.tech_tree.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Populate
        for category, techs in self.TECH_DATA.items():
            for name, data in techs.items():
                self.tech_tree.insert("", "end", values=(
                    name, category, data["max"], data["desc"]
                ))
    
    def _create_items_tab(self):
        """Create items data tab"""
        tab = self.data_tabs.tab("📦 Items")
        
        # Items placeholder
        ctk.CTkLabel(tab, text="📦 ITEM DATABASE",
                     font=ctk.CTkFont(size=14, weight="bold"),
                     text_color=self.COLORS["accent_orange"]).pack(pady=10)
        
        items_frame = ctk.CTkFrame(tab, fg_color=self.COLORS["bg_dark"])
        items_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        columns = ("name", "type", "effect", "rarity")
        self.items_tree = ttk.Treeview(items_frame, columns=columns, show="headings", height=15)
        
        self.items_tree.heading("name", text="Item")
        self.items_tree.heading("type", text="Type")
        self.items_tree.heading("effect", text="Effect")
        self.items_tree.heading("rarity", text="Rarity")
        
        self.items_tree.column("name", width=150)
        self.items_tree.column("type", width=100)
        self.items_tree.column("effect", width=200)
        self.items_tree.column("rarity", width=80)
        
        self.items_tree.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Sample items
        sample_items = [
            ("Amulet", "Currency", "Spin the wheel", "Common"),
            ("Cent", "Currency", "Premium currency", "Rare"),
            ("Speed Up 15m", "Speed", "Reduce time by 15 min", "Common"),
            ("Speed Up 1h", "Speed", "Reduce time by 1 hour", "Uncommon"),
            ("Speed Up 8h", "Speed", "Reduce time by 8 hours", "Rare"),
            ("Random Teleporter", "Teleport", "Move city randomly", "Uncommon"),
            ("Advanced Teleporter", "Teleport", "Move city to coords", "Rare"),
            ("War Horn", "Buff", "+50% attack for 1h", "Epic"),
            ("Holy Water", "Heal", "Heal 10% wounded", "Common"),
            ("Truce Agreement", "Shield", "24h protection", "Rare"),
        ]
        
        for item in sample_items:
            self.items_tree.insert("", "end", values=item)
    
    def _create_calculator_tab(self):
        """Create troop calculator tab"""
        tab = self.data_tabs.tab("🧮 Calculator")
        
        # Header
        ctk.CTkLabel(tab, text="🧮 TROOP CALCULATOR",
                     font=ctk.CTkFont(size=14, weight="bold"),
                     text_color=self.COLORS["accent_green"]).pack(pady=10)
        
        # Calculator frame
        calc_frame = ctk.CTkFrame(tab, fg_color=self.COLORS["bg_light"])
        calc_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        # Troop selection
        select_frame = ctk.CTkFrame(calc_frame, fg_color="transparent")
        select_frame.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkLabel(select_frame, text="Troop Type:").pack(side="left", padx=5)
        self.calc_troop = ctk.CTkOptionMenu(select_frame, 
                                             values=list(self.TROOP_DATA.keys()),
                                             fg_color=self.COLORS["bg_dark"],
                                             command=self._update_calc)
        self.calc_troop.pack(side="left", padx=10)
        
        ctk.CTkLabel(select_frame, text="Quantity:").pack(side="left", padx=20)
        self.calc_qty = ctk.CTkEntry(select_frame, width=100,
                                      fg_color=self.COLORS["bg_dark"])
        self.calc_qty.pack(side="left", padx=5)
        self.calc_qty.insert(0, "1000")
        self.calc_qty.bind("<KeyRelease>", self._update_calc)
        
        ctk.CTkButton(select_frame, text="Calculate",
                      fg_color=self.COLORS["accent_green"], text_color="black",
                      command=self._update_calc).pack(side="left", padx=20)
        
        # Results
        results_frame = ctk.CTkFrame(calc_frame, fg_color=self.COLORS["bg_dark"])
        results_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        self.calc_results = ctk.CTkTextbox(results_frame,
                                            fg_color=self.COLORS["bg_dark"],
                                            text_color=self.COLORS["accent_green"],
                                            font=("Consolas", 12))
        self.calc_results.pack(fill="both", expand=True, padx=5, pady=5)
        
        self._update_calc()
    
    def _populate_troops(self):
        """Populate troop table with data"""
        for name, data in self.TROOP_DATA.items():
            self.troop_tree.insert("", "end", values=(
                name,
                data["food"],
                data["lumber"],
                data["iron"],
                data["pop"],
                f"{data['time']}s",
                data["attack"],
                data["defense"],
                data["life"],
                data["speed"],
                data["load"]
            ))
    
    def _filter_troops(self, event=None):
        """Filter troops by search text"""
        search = self.troop_filter.get().lower()
        
        # Clear tree
        for item in self.troop_tree.get_children():
            self.troop_tree.delete(item)
        
        # Re-populate with filter
        for name, data in self.TROOP_DATA.items():
            if search in name.lower():
                self.troop_tree.insert("", "end", values=(
                    name,
                    data["food"],
                    data["lumber"],
                    data["iron"],
                    data["pop"],
                    f"{data['time']}s",
                    data["attack"],
                    data["defense"],
                    data["life"],
                    data["speed"],
                    data["load"]
                ))
    
    def _on_troop_select(self, event):
        """Handle troop selection"""
        selection = self.troop_tree.selection()
        if not selection:
            return
        
        item = self.troop_tree.item(selection[0])
        name = item["values"][0]
        
        if name in self.TROOP_DATA:
            data = self.TROOP_DATA[name]
            detail = f"""=== {name} ===

Training Cost:
  Food: {data['food']:,}
  Lumber: {data['lumber']:,}
  Iron: {data['iron']:,}
  Population: {data['pop']}
  Time: {data['time']} seconds

Combat Stats:
  Attack: {data['attack']}
  Defense: {data['defense']}
  Life: {data['life']}
  Speed: {data['speed']}
  Range: {data['range']}
  Load Capacity: {data['load']}
"""
            self.troop_detail.delete("1.0", "end")
            self.troop_detail.insert("1.0", detail)
    
    def _update_calc(self, event=None):
        """Update calculator results"""
        try:
            troop = self.calc_troop.get()
            qty = int(self.calc_qty.get().replace(",", ""))
            
            if troop not in self.TROOP_DATA:
                return
            
            data = self.TROOP_DATA[troop]
            
            total_food = data["food"] * qty
            total_lumber = data["lumber"] * qty
            total_iron = data["iron"] * qty
            total_pop = data["pop"] * qty
            total_time = data["time"] * qty
            
            hours = total_time // 3600
            minutes = (total_time % 3600) // 60
            seconds = total_time % 60
            
            result = f"""╔═══════════════════════════════════════════╗
║  TROOP TRAINING CALCULATOR                ║
╠═══════════════════════════════════════════╣
║  Troop: {troop:<33}║
║  Quantity: {qty:>30,} ║
╠═══════════════════════════════════════════╣
║  RESOURCE REQUIREMENTS                    ║
╠═══════════════════════════════════════════╣
║  🌾 Food:    {total_food:>28,} ║
║  🪵 Lumber:  {total_lumber:>28,} ║
║  �ite Iron:    {total_iron:>28,} ║
║  👥 Population: {total_pop:>25,} ║
╠═══════════════════════════════════════════╣
║  ⏱️ Training Time: {hours:02d}h {minutes:02d}m {seconds:02d}s{' '*14}║
╠═══════════════════════════════════════════╣
║  COMBAT STATS (TOTAL)                     ║
╠═══════════════════════════════════════════╣
║  ⚔️ Total Attack:  {data['attack'] * qty:>22,} ║
║  🛡️ Total Defense: {data['defense'] * qty:>22,} ║
║  ❤️ Total Life:    {data['life'] * qty:>22,} ║
║  📦 Load Capacity: {data['load'] * qty:>22,} ║
╚═══════════════════════════════════════════╝
"""
            self.calc_results.delete("1.0", "end")
            self.calc_results.insert("1.0", result)
            
        except ValueError:
            self.calc_results.delete("1.0", "end")
            self.calc_results.insert("1.0", "Enter a valid number")
    
    def _load_xml_data(self):
        """Load game data from XML files"""
        filepath = filedialog.askopenfilename(
            title="Load Game Data XML",
            filetypes=[("XML files", "*.xml"), ("All files", "*.*")]
        )
        
        if filepath:
            try:
                # Would parse XML and update data
                messagebox.showinfo("Load Data", f"Loading data from:\n{filepath}\n\n(XML parser to be implemented)")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load: {e}")
