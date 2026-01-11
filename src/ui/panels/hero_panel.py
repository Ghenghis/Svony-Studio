"""
Svony Studio - Hero Panel
Hero management with stats, equipment, and actions
Based on RoboEvony/AutoEvony UI analysis
"""
import customtkinter as ctk
import tkinter as tk
from tkinter import ttk, messagebox
from typing import Dict, List, Optional, Callable, Any

from src.theme.ui_colors import get_colors


class HeroPanel(ctk.CTkFrame):
    """Hero management panel with table and actions"""
    
    HERO_COLUMNS = [
        ("name", "Name", 120),
        ("level", "Level", 60),
        ("politics", "Politics", 70),
        ("attack", "Attack", 70),
        ("intelligence", "Intel", 70),
        ("status", "Status", 80),
        ("loyalty", "Loyalty", 60),
    ]
    
    def __init__(self, parent, on_hero_select: Optional[Callable] = None,
                 on_hero_action: Optional[Callable] = None):
        self.COLORS = get_colors()
        super().__init__(parent, fg_color=self.COLORS["bg_medium"])
        
        self.on_hero_select = on_hero_select
        self.on_hero_action = on_hero_action
        self.heroes: List[Dict] = []
        self.selected_hero: Optional[Dict] = None
        
        self._create_ui()
    
    def _create_ui(self):
        """Create the panel UI"""
        # Header
        header = ctk.CTkFrame(self, fg_color=self.COLORS["bg_dark"], height=40)
        header.pack(fill="x", padx=5, pady=5)
        header.pack_propagate(False)
        
        ctk.CTkLabel(header, text="🦸 HERO MANAGEMENT",
                     font=ctk.CTkFont(size=14, weight="bold"),
                     text_color=self.COLORS["accent_gold"]).pack(side="left", padx=10, pady=5)
        
        # Toolbar
        toolbar = ctk.CTkFrame(self, fg_color=self.COLORS["bg_light"], height=35)
        toolbar.pack(fill="x", padx=5, pady=2)
        toolbar.pack_propagate(False)
        
        ctk.CTkButton(toolbar, text="🔄 Refresh", width=80,
                      fg_color=self.COLORS["bg_dark"],
                      command=self._refresh_heroes).pack(side="left", padx=5, pady=5)
        ctk.CTkButton(toolbar, text="➕ Hire Hero", width=90,
                      fg_color=self.COLORS["accent_green"], text_color="black",
                      command=self._hire_hero).pack(side="left", padx=2)
        
        # Filter
        ctk.CTkLabel(toolbar, text="Filter:",
                     text_color=self.COLORS["text_secondary"]).pack(side="left", padx=(15, 5))
        self.filter_var = ctk.StringVar(value="All")
        filter_menu = ctk.CTkOptionMenu(toolbar, 
                                         values=["All", "Idle", "Mayor", "Marching", "Defending"],
                                         variable=self.filter_var,
                                         fg_color=self.COLORS["bg_dark"], width=100,
                                         command=self._apply_filter)
        filter_menu.pack(side="left", padx=5)
        
        # Sort
        ctk.CTkLabel(toolbar, text="Sort:",
                     text_color=self.COLORS["text_secondary"]).pack(side="left", padx=(15, 5))
        self.sort_var = ctk.StringVar(value="Level")
        sort_menu = ctk.CTkOptionMenu(toolbar,
                                       values=["Level", "Attack", "Politics", "Intelligence", "Name"],
                                       variable=self.sort_var,
                                       fg_color=self.COLORS["bg_dark"], width=100,
                                       command=self._apply_sort)
        sort_menu.pack(side="left", padx=5)
        
        # Main content - split view
        content = ctk.CTkFrame(self, fg_color=self.COLORS["bg_dark"])
        content.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Left: Hero table
        left_frame = ctk.CTkFrame(content, fg_color=self.COLORS["bg_light"])
        left_frame.pack(side="left", fill="both", expand=True, padx=5, pady=5)
        
        # Hero table
        table_frame = ctk.CTkFrame(left_frame, fg_color=self.COLORS["bg_dark"])
        table_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        columns = tuple(col[0] for col in self.HERO_COLUMNS)
        self.hero_tree = ttk.Treeview(table_frame, columns=columns, show="headings", height=15)
        
        for col_id, col_name, col_width in self.HERO_COLUMNS:
            self.hero_tree.heading(col_id, text=col_name)
            self.hero_tree.column(col_id, width=col_width)
        
        vsb = ttk.Scrollbar(table_frame, orient="vertical", command=self.hero_tree.yview)
        self.hero_tree.configure(yscrollcommand=vsb.set)
        
        self.hero_tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        
        self.hero_tree.bind("<<TreeviewSelect>>", self._on_select)
        self.hero_tree.bind("<Double-1>", self._on_double_click)
        
        # Right: Hero details
        right_frame = ctk.CTkFrame(content, fg_color=self.COLORS["bg_light"], width=250)
        right_frame.pack(side="right", fill="y", padx=5, pady=5)
        right_frame.pack_propagate(False)
        
        ctk.CTkLabel(right_frame, text="Hero Details",
                     font=ctk.CTkFont(weight="bold"),
                     text_color=self.COLORS["accent_gold"]).pack(pady=10)
        
        # Detail fields
        self.detail_frame = ctk.CTkFrame(right_frame, fg_color=self.COLORS["bg_dark"])
        self.detail_frame.pack(fill="x", padx=10, pady=5)
        
        self.detail_labels = {}
        details = ["Name", "Level", "Experience", "Politics", "Attack", "Intelligence", 
                   "Status", "Loyalty", "Salary"]
        
        for detail in details:
            row = ctk.CTkFrame(self.detail_frame, fg_color="transparent")
            row.pack(fill="x", padx=5, pady=2)
            
            ctk.CTkLabel(row, text=f"{detail}:", width=80,
                        text_color=self.COLORS["text_secondary"]).pack(side="left")
            self.detail_labels[detail.lower()] = ctk.CTkLabel(row, text="-",
                                                               text_color=self.COLORS["text_primary"])
            self.detail_labels[detail.lower()].pack(side="left", padx=5)
        
        # Equipment section
        ctk.CTkLabel(right_frame, text="Equipment",
                     font=ctk.CTkFont(weight="bold"),
                     text_color=self.COLORS["accent_orange"]).pack(pady=(15, 5))
        
        equip_frame = ctk.CTkFrame(right_frame, fg_color=self.COLORS["bg_dark"])
        equip_frame.pack(fill="x", padx=10, pady=5)
        
        slots = ["Weapon", "Armor", "Helmet", "Mount"]
        for slot in slots:
            row = ctk.CTkFrame(equip_frame, fg_color="transparent")
            row.pack(fill="x", padx=5, pady=2)
            ctk.CTkLabel(row, text=f"{slot}:", width=60,
                        text_color=self.COLORS["text_secondary"]).pack(side="left")
            ctk.CTkLabel(row, text="Empty",
                        text_color=self.COLORS["text_secondary"]).pack(side="left", padx=5)
        
        # Action buttons
        action_frame = ctk.CTkFrame(right_frame, fg_color="transparent")
        action_frame.pack(fill="x", padx=10, pady=15)
        
        ctk.CTkButton(action_frame, text="View Details",
                      fg_color=self.COLORS["accent_blue"],
                      command=self._view_details).pack(fill="x", pady=2)
        ctk.CTkButton(action_frame, text="Assign Role",
                      fg_color=self.COLORS["bg_dark"],
                      command=self._assign_role).pack(fill="x", pady=2)
        ctk.CTkButton(action_frame, text="Manage Equipment",
                      fg_color=self.COLORS["bg_dark"],
                      command=self._manage_equipment).pack(fill="x", pady=2)
        ctk.CTkButton(action_frame, text="Fire Hero",
                      fg_color=self.COLORS["accent_red"], text_color="white",
                      command=self._fire_hero).pack(fill="x", pady=2)
        
        # Add sample data
        self._add_sample_heroes()
    
    def _add_sample_heroes(self):
        """Add sample hero data for demonstration"""
        sample_heroes = [
            {"name": "Napoleon", "level": 45, "politics": 85, "attack": 92, "intelligence": 88, "status": "Idle", "loyalty": 100},
            {"name": "Joan of Arc", "level": 38, "politics": 78, "attack": 85, "intelligence": 80, "status": "Mayor", "loyalty": 95},
            {"name": "Sun Tzu", "level": 42, "politics": 90, "attack": 75, "intelligence": 98, "status": "Idle", "loyalty": 100},
            {"name": "Alexander", "level": 50, "politics": 70, "attack": 98, "intelligence": 82, "status": "Marching", "loyalty": 88},
        ]
        
        for hero in sample_heroes:
            self.hero_tree.insert("", "end", values=(
                hero["name"], hero["level"], hero["politics"],
                hero["attack"], hero["intelligence"], hero["status"], hero["loyalty"]
            ))
        
        self.heroes = sample_heroes
    
    def _on_select(self, event):
        """Handle hero selection"""
        selection = self.hero_tree.selection()
        if not selection:
            return
        
        item = self.hero_tree.item(selection[0])
        values = item.get("values", [])
        
        if values:
            self.selected_hero = {
                "name": values[0],
                "level": values[1],
                "politics": values[2],
                "attack": values[3],
                "intelligence": values[4],
                "status": values[5],
                "loyalty": values[6],
            }
            self._update_details()
            
            if self.on_hero_select:
                self.on_hero_select(self.selected_hero)
    
    def _on_double_click(self, event):
        """Handle double-click"""
        self._view_details()
    
    def _update_details(self):
        """Update detail panel with selected hero"""
        if not self.selected_hero:
            return
        
        self.detail_labels["name"].configure(text=self.selected_hero.get("name", "-"))
        self.detail_labels["level"].configure(text=str(self.selected_hero.get("level", "-")))
        self.detail_labels["experience"].configure(text="50,000 / 100,000")
        self.detail_labels["politics"].configure(text=str(self.selected_hero.get("politics", "-")))
        self.detail_labels["attack"].configure(text=str(self.selected_hero.get("attack", "-")))
        self.detail_labels["intelligence"].configure(text=str(self.selected_hero.get("intelligence", "-")))
        self.detail_labels["status"].configure(text=self.selected_hero.get("status", "-"))
        self.detail_labels["loyalty"].configure(text=str(self.selected_hero.get("loyalty", "-")))
        self.detail_labels["salary"].configure(text="1,000 gold/hr")
    
    def _refresh_heroes(self):
        """Refresh hero list"""
        messagebox.showinfo("Refresh", "Refreshing hero list...")
    
    def _hire_hero(self):
        """Open hire hero dialog"""
        messagebox.showinfo("Hire Hero", "Open Inn to hire new heroes")
    
    def _view_details(self):
        """View full hero details"""
        if self.selected_hero:
            messagebox.showinfo("Hero Details", f"Viewing details for {self.selected_hero.get('name', 'Unknown')}")
    
    def _assign_role(self):
        """Assign hero to a role"""
        if self.selected_hero:
            roles = ["Mayor", "Castellan", "Attack Commander", "Defense Commander"]
            messagebox.showinfo("Assign Role", f"Assign {self.selected_hero.get('name')} to a role")
    
    def _manage_equipment(self):
        """Manage hero equipment"""
        if self.selected_hero:
            messagebox.showinfo("Equipment", f"Managing equipment for {self.selected_hero.get('name')}")
    
    def _fire_hero(self):
        """Fire the selected hero"""
        if self.selected_hero:
            if messagebox.askyesno("Confirm", f"Fire {self.selected_hero.get('name')}?"):
                messagebox.showinfo("Fired", f"{self.selected_hero.get('name')} has been dismissed")
    
    def _apply_filter(self, filter_value: str):
        """Apply filter to hero list"""
        pass  # Would filter the tree
    
    def _apply_sort(self, sort_value: str):
        """Apply sort to hero list"""
        pass  # Would sort the tree
    
    def set_heroes(self, heroes: List[Dict]):
        """Set hero list"""
        self.heroes = heroes
        self.hero_tree.delete(*self.hero_tree.get_children())
        
        for hero in heroes:
            self.hero_tree.insert("", "end", values=(
                hero.get("name", "Unknown"),
                hero.get("level", 0),
                hero.get("politics", 0),
                hero.get("attack", 0),
                hero.get("intelligence", 0),
                hero.get("status", "Unknown"),
                hero.get("loyalty", 0),
            ))
