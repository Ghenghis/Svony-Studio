"""
Svony Studio - Map Panel
Interactive map grid with valley/NPC targeting
Based on RoboEvony/AutoEvony UI analysis
"""
import customtkinter as ctk
import tkinter as tk
from tkinter import ttk, messagebox
from typing import Dict, List, Optional, Callable, Tuple, Any
import math

from src.theme.ui_colors import get_colors


class MapPanel(ctk.CTkFrame):
    """Interactive map grid with zoom and cell info"""
    
    CELL_TYPES = {
        "empty": ("⬜", "cell_empty"),
        "valley": ("🌲", "cell_valley"),
        "npc": ("👹", "cell_npc"),
        "player": ("🏰", "cell_player"),
        "own": ("⭐", "cell_own"),
    }
    
    def __init__(self, parent, on_cell_select: Optional[Callable] = None,
                 on_cell_action: Optional[Callable] = None):
        self.COLORS = get_colors()
        super().__init__(parent, fg_color=self.COLORS["bg_medium"])
        
        self.on_cell_select = on_cell_select
        self.on_cell_action = on_cell_action
        
        self.center_x = 250
        self.center_y = 250
        self.zoom_level = 1.0
        self.cell_size = 30
        self.grid_size = 11  # 11x11 visible grid
        self.selected_cell: Optional[Tuple[int, int]] = None
        self.map_data: Dict[Tuple[int, int], Dict] = {}
        
        self._create_ui()
        self._generate_sample_map()
    
    def _create_ui(self):
        """Create the panel UI"""
        # Header
        header = ctk.CTkFrame(self, fg_color=self.COLORS["bg_dark"], height=40)
        header.pack(fill="x", padx=5, pady=5)
        header.pack_propagate(False)
        
        ctk.CTkLabel(header, text="🗺️ WORLD MAP",
                     font=ctk.CTkFont(size=14, weight="bold"),
                     text_color=self.COLORS["accent_green"]).pack(side="left", padx=10, pady=5)
        
        # Coordinate display
        self.coord_label = ctk.CTkLabel(header, text="Center: (250, 250)",
                                         text_color=self.COLORS["text_secondary"])
        self.coord_label.pack(side="right", padx=10)
        
        # Toolbar
        toolbar = ctk.CTkFrame(self, fg_color=self.COLORS["bg_light"], height=35)
        toolbar.pack(fill="x", padx=5, pady=2)
        toolbar.pack_propagate(False)
        
        # Zoom controls
        ctk.CTkButton(toolbar, text="➖", width=30,
                      fg_color=self.COLORS["bg_dark"],
                      command=self._zoom_out).pack(side="left", padx=2, pady=5)
        
        self.zoom_label = ctk.CTkLabel(toolbar, text="100%", width=50,
                                        text_color=self.COLORS["text_primary"])
        self.zoom_label.pack(side="left", padx=5)
        
        ctk.CTkButton(toolbar, text="➕", width=30,
                      fg_color=self.COLORS["bg_dark"],
                      command=self._zoom_in).pack(side="left", padx=2)
        
        # Go to coordinates
        ctk.CTkLabel(toolbar, text="Go to:",
                     text_color=self.COLORS["text_secondary"]).pack(side="left", padx=(20, 5))
        
        self.goto_x = ctk.CTkEntry(toolbar, width=60, placeholder_text="X",
                                    fg_color=self.COLORS["bg_dark"])
        self.goto_x.pack(side="left", padx=2)
        
        self.goto_y = ctk.CTkEntry(toolbar, width=60, placeholder_text="Y",
                                    fg_color=self.COLORS["bg_dark"])
        self.goto_y.pack(side="left", padx=2)
        
        ctk.CTkButton(toolbar, text="Go", width=40,
                      fg_color=self.COLORS["accent_green"], text_color="black",
                      command=self._goto_coords).pack(side="left", padx=5)
        
        # Quick buttons
        ctk.CTkButton(toolbar, text="🏠 Home", width=70,
                      fg_color=self.COLORS["bg_dark"],
                      command=self._goto_home).pack(side="right", padx=5)
        
        # Main content - split view
        content = ctk.CTkFrame(self, fg_color=self.COLORS["bg_dark"])
        content.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Left: Map canvas
        map_frame = ctk.CTkFrame(content, fg_color=self.COLORS["bg_light"])
        map_frame.pack(side="left", fill="both", expand=True, padx=5, pady=5)
        
        self.canvas = tk.Canvas(map_frame, bg=self.COLORS["bg_dark"],
                                 highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, padx=5, pady=5)
        
        self.canvas.bind("<Button-1>", self._on_click)
        self.canvas.bind("<Button-3>", self._on_right_click)
        self.canvas.bind("<MouseWheel>", self._on_scroll)
        self.canvas.bind("<Configure>", self._on_resize)
        
        # Arrow key navigation
        self.canvas.bind("<Up>", lambda e: self._move_map(0, -1))
        self.canvas.bind("<Down>", lambda e: self._move_map(0, 1))
        self.canvas.bind("<Left>", lambda e: self._move_map(-1, 0))
        self.canvas.bind("<Right>", lambda e: self._move_map(1, 0))
        self.canvas.focus_set()
        
        # Right: Cell info panel
        info_frame = ctk.CTkFrame(content, fg_color=self.COLORS["bg_light"], width=220)
        info_frame.pack(side="right", fill="y", padx=5, pady=5)
        info_frame.pack_propagate(False)
        
        ctk.CTkLabel(info_frame, text="Cell Info",
                     font=ctk.CTkFont(weight="bold"),
                     text_color=self.COLORS["accent_green"]).pack(pady=10)
        
        # Cell details
        self.info_panel = ctk.CTkFrame(info_frame, fg_color=self.COLORS["bg_dark"])
        self.info_panel.pack(fill="x", padx=10, pady=5)
        
        self.info_labels = {}
        info_fields = ["Coordinates", "Type", "Owner", "Level", "Distance"]
        
        for field in info_fields:
            row = ctk.CTkFrame(self.info_panel, fg_color="transparent")
            row.pack(fill="x", padx=5, pady=2)
            
            ctk.CTkLabel(row, text=f"{field}:", width=80,
                        text_color=self.COLORS["text_secondary"]).pack(side="left")
            self.info_labels[field.lower()] = ctk.CTkLabel(row, text="-",
                                                            text_color=self.COLORS["text_primary"])
            self.info_labels[field.lower()].pack(side="left", padx=5)
        
        # Action buttons
        action_frame = ctk.CTkFrame(info_frame, fg_color="transparent")
        action_frame.pack(fill="x", padx=10, pady=15)
        
        ctk.CTkButton(action_frame, text="⚔️ Attack",
                      fg_color=self.COLORS["accent_red"],
                      command=self._attack_cell).pack(fill="x", pady=2)
        ctk.CTkButton(action_frame, text="🔭 Scout",
                      fg_color=self.COLORS["accent_blue"],
                      command=self._scout_cell).pack(fill="x", pady=2)
        ctk.CTkButton(action_frame, text="📦 Transport",
                      fg_color=self.COLORS["bg_dark"],
                      command=self._transport_cell).pack(fill="x", pady=2)
        ctk.CTkButton(action_frame, text="🛡️ Reinforce",
                      fg_color=self.COLORS["bg_dark"],
                      command=self._reinforce_cell).pack(fill="x", pady=2)
        
        # Legend
        legend_frame = ctk.CTkFrame(info_frame, fg_color=self.COLORS["bg_dark"])
        legend_frame.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkLabel(legend_frame, text="Legend",
                     font=ctk.CTkFont(size=11, weight="bold"),
                     text_color=self.COLORS["text_secondary"]).pack(pady=5)
        
        legends = [
            ("⭐ Your Cities", self.COLORS["cell_own"]),
            ("🌲 Valleys", self.COLORS["cell_valley"]),
            ("👹 NPCs", self.COLORS["cell_npc"]),
            ("🏰 Players", self.COLORS["cell_player"]),
        ]
        
        for text, color in legends:
            row = ctk.CTkFrame(legend_frame, fg_color="transparent")
            row.pack(fill="x", padx=5, pady=1)
            ctk.CTkLabel(row, text="■", text_color=color).pack(side="left")
            ctk.CTkLabel(row, text=text, text_color=self.COLORS["text_secondary"],
                        font=ctk.CTkFont(size=10)).pack(side="left", padx=5)
    
    def _generate_sample_map(self):
        """Generate sample map data"""
        import random
        
        for x in range(self.center_x - 20, self.center_x + 20):
            for y in range(self.center_y - 20, self.center_y + 20):
                r = random.random()
                if r < 0.1:
                    self.map_data[(x, y)] = {"type": "valley", "level": random.randint(1, 10)}
                elif r < 0.15:
                    self.map_data[(x, y)] = {"type": "npc", "level": random.randint(1, 10)}
                elif r < 0.18:
                    self.map_data[(x, y)] = {"type": "player", "name": f"Player{random.randint(1, 100)}"}
        
        # Add own city at center
        self.map_data[(self.center_x, self.center_y)] = {"type": "own", "name": "Your City"}
    
    def _draw_map(self):
        """Draw the map grid"""
        self.canvas.delete("all")
        
        canvas_w = self.canvas.winfo_width()
        canvas_h = self.canvas.winfo_height()
        
        if canvas_w < 10 or canvas_h < 10:
            return
        
        cell_size = int(self.cell_size * self.zoom_level)
        
        # Calculate visible range
        cells_x = canvas_w // cell_size + 2
        cells_y = canvas_h // cell_size + 2
        
        start_x = self.center_x - cells_x // 2
        start_y = self.center_y - cells_y // 2
        
        # Draw cells
        for i in range(cells_x):
            for j in range(cells_y):
                world_x = start_x + i
                world_y = start_y + j
                
                screen_x = i * cell_size
                screen_y = j * cell_size
                
                # Get cell data
                cell_data = self.map_data.get((world_x, world_y), {"type": "empty"})
                cell_type = cell_data.get("type", "empty")
                icon, color_key = self.CELL_TYPES.get(cell_type, ("⬜", "cell_empty"))
                color = self.COLORS.get(color_key, self.COLORS["cell_empty"])
                
                # Draw cell
                self.canvas.create_rectangle(
                    screen_x, screen_y,
                    screen_x + cell_size, screen_y + cell_size,
                    fill=color, outline=self.COLORS["bg_medium"],
                    tags=f"cell_{world_x}_{world_y}"
                )
                
                # Draw icon if cell size is large enough
                if cell_size >= 20 and cell_type != "empty":
                    self.canvas.create_text(
                        screen_x + cell_size // 2,
                        screen_y + cell_size // 2,
                        text=icon, font=("Arial", max(8, cell_size // 3)),
                        fill="white"
                    )
        
        # Draw selection highlight
        if self.selected_cell:
            sel_x, sel_y = self.selected_cell
            screen_x = (sel_x - start_x) * cell_size
            screen_y = (sel_y - start_y) * cell_size
            
            self.canvas.create_rectangle(
                screen_x, screen_y,
                screen_x + cell_size, screen_y + cell_size,
                outline=self.COLORS["accent_green"], width=2
            )
        
        # Update coordinate label
        self.coord_label.configure(text=f"Center: ({self.center_x}, {self.center_y})")
    
    def _on_click(self, event):
        """Handle click on map"""
        self.canvas.focus_set()
        
        cell_size = int(self.cell_size * self.zoom_level)
        
        cells_x = self.canvas.winfo_width() // cell_size + 2
        cells_y = self.canvas.winfo_height() // cell_size + 2
        
        start_x = self.center_x - cells_x // 2
        start_y = self.center_y - cells_y // 2
        
        cell_x = start_x + event.x // cell_size
        cell_y = start_y + event.y // cell_size
        
        self.selected_cell = (cell_x, cell_y)
        self._update_cell_info(cell_x, cell_y)
        self._draw_map()
        
        if self.on_cell_select:
            self.on_cell_select(cell_x, cell_y, self.map_data.get((cell_x, cell_y), {}))
    
    def _on_right_click(self, event):
        """Handle right-click context menu"""
        self._on_click(event)
        
        if self.selected_cell:
            menu = tk.Menu(self, tearoff=0)
            menu.configure(bg=self.COLORS["bg_medium"], fg=self.COLORS["text_primary"])
            
            menu.add_command(label="⚔️ Attack", command=self._attack_cell)
            menu.add_command(label="🔭 Scout", command=self._scout_cell)
            menu.add_command(label="📦 Transport", command=self._transport_cell)
            menu.add_separator()
            menu.add_command(label="Set as Target", command=self._set_target)
            
            menu.post(event.x_root, event.y_root)
    
    def _on_scroll(self, event):
        """Handle mouse wheel for zoom"""
        if event.delta > 0:
            self._zoom_in()
        else:
            self._zoom_out()
    
    def _on_resize(self, event):
        """Handle canvas resize"""
        self._draw_map()
    
    def _update_cell_info(self, x: int, y: int):
        """Update cell info panel"""
        cell_data = self.map_data.get((x, y), {"type": "empty"})
        
        self.info_labels["coordinates"].configure(text=f"({x}, {y})")
        self.info_labels["type"].configure(text=cell_data.get("type", "Empty").title())
        self.info_labels["owner"].configure(text=cell_data.get("name", "-"))
        self.info_labels["level"].configure(text=str(cell_data.get("level", "-")))
        
        # Calculate distance from center
        dist = math.sqrt((x - self.center_x) ** 2 + (y - self.center_y) ** 2)
        self.info_labels["distance"].configure(text=f"{dist:.1f}")
    
    def _move_map(self, dx: int, dy: int):
        """Move map center"""
        self.center_x += dx
        self.center_y += dy
        self._draw_map()
    
    def _zoom_in(self):
        """Zoom in"""
        if self.zoom_level < 3.0:
            self.zoom_level *= 1.2
            self.zoom_label.configure(text=f"{int(self.zoom_level * 100)}%")
            self._draw_map()
    
    def _zoom_out(self):
        """Zoom out"""
        if self.zoom_level > 0.3:
            self.zoom_level /= 1.2
            self.zoom_label.configure(text=f"{int(self.zoom_level * 100)}%")
            self._draw_map()
    
    def _goto_coords(self):
        """Go to specified coordinates"""
        try:
            x = int(self.goto_x.get())
            y = int(self.goto_y.get())
            self.center_x = x
            self.center_y = y
            self._draw_map()
        except ValueError:
            messagebox.showerror("Error", "Invalid coordinates")
    
    def _goto_home(self):
        """Go to home city"""
        self.center_x = 250
        self.center_y = 250
        self._draw_map()
    
    def _attack_cell(self):
        """Attack selected cell"""
        if self.selected_cell:
            if self.on_cell_action:
                self.on_cell_action("attack", self.selected_cell)
            else:
                messagebox.showinfo("Attack", f"Attack target: {self.selected_cell}")
    
    def _scout_cell(self):
        """Scout selected cell"""
        if self.selected_cell:
            messagebox.showinfo("Scout", f"Scouting: {self.selected_cell}")
    
    def _transport_cell(self):
        """Transport to selected cell"""
        if self.selected_cell:
            messagebox.showinfo("Transport", f"Transport to: {self.selected_cell}")
    
    def _reinforce_cell(self):
        """Reinforce selected cell"""
        if self.selected_cell:
            messagebox.showinfo("Reinforce", f"Reinforce: {self.selected_cell}")
    
    def _set_target(self):
        """Set selected cell as target"""
        if self.selected_cell:
            messagebox.showinfo("Target Set", f"Target set to: {self.selected_cell}")
