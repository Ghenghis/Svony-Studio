"""
Svony Studio - Project Tree View Widget
Hierarchical file/project browser
"""
import customtkinter as ctk
import tkinter as tk
from tkinter import ttk
from typing import Optional, Callable, Dict, List
from pathlib import Path

from src.theme.ui_colors import get_colors


class ProjectTreeView(ctk.CTkFrame):
    """Tree view for project file browser"""
    
    # File type icons
    ICONS = {
        "folder": "📁",
        "swf": "📦",
        "as": "📜",
        "sol": "💾",
        "xml": "📋",
        "json": "📋",
        "png": "🖼️",
        "jpg": "🖼️",
        "mp3": "🔊",
        "default": "📄"
    }
    
    def __init__(self, parent, on_select: Optional[Callable] = None,
                 on_double_click: Optional[Callable] = None,
                 on_right_click: Optional[Callable] = None, **kwargs):
        self.COLORS = get_colors()
        super().__init__(parent, fg_color=self.COLORS["bg_medium"], **kwargs)
        
        self.on_select = on_select
        self.on_double_click = on_double_click
        self.on_right_click = on_right_click
        self.root_path: Optional[Path] = None
        
        self._create_ui()
    
    def _create_ui(self):
        """Create tree view UI"""
        # Search/filter bar
        filter_frame = ctk.CTkFrame(self, fg_color=self.COLORS["bg_dark"])
        filter_frame.pack(fill="x", padx=5, pady=5)
        
        self.filter_entry = ctk.CTkEntry(filter_frame, placeholder_text="Filter...",
                                          fg_color=self.COLORS["bg_light"], width=150)
        self.filter_entry.pack(side="left", padx=5, pady=5, fill="x", expand=True)
        self.filter_entry.bind("<KeyRelease>", self._on_filter)
        
        # Treeview
        tree_frame = ctk.CTkFrame(self, fg_color=self.COLORS["bg_light"])
        tree_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        self.tree = ttk.Treeview(tree_frame, show="tree", style="Dark.Treeview")
        self.tree.pack(side="left", fill="both", expand=True)
        
        # Scrollbar
        scrollbar = tk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        scrollbar.pack(side="right", fill="y")
        self.tree.config(yscrollcommand=scrollbar.set)
        
        # Bindings
        self.tree.bind("<<TreeviewSelect>>", self._on_select)
        self.tree.bind("<Double-1>", self._on_double_click)
        self.tree.bind("<Button-3>", self._on_right_click)
    
    def set_root(self, path: str):
        """Set root directory for tree"""
        self.root_path = Path(path)
        self.refresh()
    
    def refresh(self):
        """Refresh tree contents"""
        self.tree.delete(*self.tree.get_children())
        
        if not self.root_path or not self.root_path.exists():
            return
        
        # Add root
        root_id = self.tree.insert("", "end", text=f"⬢ {self.root_path.name}", open=True)
        self._populate_tree(root_id, self.root_path)
    
    def _populate_tree(self, parent_id: str, path: Path, depth: int = 0):
        """Recursively populate tree"""
        if depth > 5:  # Limit depth
            return
        
        try:
            items = sorted(path.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower()))
        except PermissionError:
            return
        
        for item in items:
            if item.name.startswith("."):
                continue
            
            icon = self._get_icon(item)
            item_id = self.tree.insert(parent_id, "end", text=f"{icon} {item.name}",
                                         values=(str(item),))
            
            if item.is_dir():
                self._populate_tree(item_id, item, depth + 1)
    
    def _get_icon(self, path: Path) -> str:
        """Get icon for file type"""
        if path.is_dir():
            return self.ICONS["folder"]
        
        ext = path.suffix.lower().lstrip(".")
        return self.ICONS.get(ext, self.ICONS["default"])
    
    def _on_filter(self, event):
        """Handle filter input"""
        query = self.filter_entry.get().lower()
        
        def filter_item(item_id):
            text = self.tree.item(item_id, "text").lower()
            children = self.tree.get_children(item_id)
            
            # Check children first
            has_visible_child = any(filter_item(c) for c in children)
            
            # Show if matches or has visible children
            visible = query in text or has_visible_child or not query
            
            # Note: ttk.Treeview doesn't support hiding items directly
            # Would need to rebuild tree for true filtering
            return visible
        
        for item in self.tree.get_children():
            filter_item(item)
    
    def _on_select(self, event):
        """Handle item selection"""
        if self.on_select:
            selection = self.tree.selection()
            if selection:
                item = self.tree.item(selection[0])
                values = item.get("values", [])
                path = values[0] if values else None
                self.on_select(path, item["text"])
    
    def _on_double_click(self, event):
        """Handle double-click"""
        if self.on_double_click:
            selection = self.tree.selection()
            if selection:
                item = self.tree.item(selection[0])
                values = item.get("values", [])
                path = values[0] if values else None
                self.on_double_click(path, item["text"])
    
    def _on_right_click(self, event):
        """Handle right-click"""
        if self.on_right_click:
            item_id = self.tree.identify_row(event.y)
            if item_id:
                self.tree.selection_set(item_id)
                item = self.tree.item(item_id)
                values = item.get("values", [])
                path = values[0] if values else None
                self.on_right_click(event, path, item["text"])
    
    def get_selected(self) -> Optional[str]:
        """Get selected item path"""
        selection = self.tree.selection()
        if selection:
            values = self.tree.item(selection[0]).get("values", [])
            return values[0] if values else None
        return None
    
    def expand_all(self):
        """Expand all tree nodes"""
        def expand(item):
            self.tree.item(item, open=True)
            for child in self.tree.get_children(item):
                expand(child)
        
        for item in self.tree.get_children():
            expand(item)
    
    def collapse_all(self):
        """Collapse all tree nodes"""
        def collapse(item):
            self.tree.item(item, open=False)
            for child in self.tree.get_children(item):
                collapse(child)
        
        for item in self.tree.get_children():
            collapse(item)
