"""
Svony Studio - SWF Tag Tree Panel
Hierarchical view of SWF structure similar to JPEXS FFDec
"""
import customtkinter as ctk
import tkinter as tk
from tkinter import ttk, filedialog
from typing import Dict, List, Optional, Callable, Any
from pathlib import Path
import threading

from src.theme.ui_colors import get_colors


class SWFTreePanel(ctk.CTkFrame):
    """FFDec-style hierarchical SWF structure browser"""
    
    TAG_ICONS = {
        "header": "📋", "scripts": "📜", "images": "🖼️", "shapes": "🔷",
        "sounds": "🔊", "fonts": "🔤", "texts": "📝", "sprites": "🎬",
        "binary": "📦", "frames": "🎞️", "as3_class": "⬢", "as3_package": "📁",
        "tag": "🏷️", "swf": "📦",
    }
    
    def __init__(self, parent, ffdec=None, on_item_select: Optional[Callable] = None,
                 on_item_double_click: Optional[Callable] = None):
        self.COLORS = get_colors()
        super().__init__(parent, fg_color=self.COLORS["bg_medium"])
        
        self.ffdec = ffdec
        self.on_item_select = on_item_select
        self.on_item_double_click = on_item_double_click
        self.current_swf: Optional[str] = None
        self.swf_data: Dict[str, Any] = {}
        
        self._create_ui()
    
    def _create_ui(self):
        """Create the panel UI"""
        # Header
        header = ctk.CTkFrame(self, fg_color=self.COLORS["bg_dark"], height=40)
        header.pack(fill="x", padx=5, pady=5)
        header.pack_propagate(False)
        
        ctk.CTkLabel(header, text="📂 SWF STRUCTURE",
                     font=ctk.CTkFont(size=14, weight="bold"),
                     text_color=self.COLORS["accent_green"]).pack(side="left", padx=10, pady=5)
        
        ctk.CTkButton(header, text="↻", width=30, fg_color=self.COLORS["bg_light"],
                      command=self._refresh).pack(side="right", padx=5)
        ctk.CTkButton(header, text="▼", width=30, fg_color=self.COLORS["bg_light"],
                      command=self._expand_all).pack(side="right", padx=2)
        ctk.CTkButton(header, text="▲", width=30, fg_color=self.COLORS["bg_light"],
                      command=self._collapse_all).pack(side="right", padx=2)
        
        # Search
        search_frame = ctk.CTkFrame(self, fg_color=self.COLORS["bg_light"])
        search_frame.pack(fill="x", padx=5, pady=2)
        
        self.search_var = ctk.StringVar()
        self.search_var.trace_add("write", lambda *args: self._filter_tree())
        ctk.CTkEntry(search_frame, textvariable=self.search_var,
                     placeholder_text="Filter tags...",
                     fg_color=self.COLORS["bg_dark"]).pack(fill="x", padx=5, pady=5)
        
        # Tree view
        tree_frame = ctk.CTkFrame(self, fg_color=self.COLORS["bg_dark"])
        tree_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("SWF.Treeview", background=self.COLORS["bg_dark"],
                        foreground=self.COLORS["text_primary"],
                        fieldbackground=self.COLORS["bg_dark"], rowheight=22)
        style.configure("SWF.Treeview.Heading", background=self.COLORS["bg_medium"],
                        foreground=self.COLORS["accent_green"])
        style.map("SWF.Treeview", background=[("selected", self.COLORS["accent_green"])],
                  foreground=[("selected", "black")])
        
        self.tree = ttk.Treeview(tree_frame, style="SWF.Treeview",
                                  columns=("type", "size"), show="tree headings")
        self.tree.heading("#0", text="Name", anchor="w")
        self.tree.heading("type", text="Type", anchor="w")
        self.tree.heading("size", text="Size", anchor="e")
        self.tree.column("#0", width=250, minwidth=150)
        self.tree.column("type", width=100, minwidth=60)
        self.tree.column("size", width=80, minwidth=50)
        
        vsb = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(tree_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        tree_frame.grid_rowconfigure(0, weight=1)
        tree_frame.grid_columnconfigure(0, weight=1)
        
        self.tree.bind("<<TreeviewSelect>>", self._on_select)
        self.tree.bind("<Double-1>", self._on_double_click)
        self.tree.bind("<Button-3>", self._on_right_click)
        
        # Status
        self.status_label = ctk.CTkLabel(self, text="No SWF loaded",
                                          text_color=self.COLORS["text_secondary"])
        self.status_label.pack(anchor="w", padx=10, pady=2)
    
    def load_swf(self, swf_path: str):
        """Load and display SWF structure"""
        self.current_swf = swf_path
        self.status_label.configure(text=f"Loading: {Path(swf_path).name}...")
        
        def do_load():
            try:
                self._parse_swf(swf_path)
                self.after(0, self._populate_tree)
            except Exception as e:
                self.after(0, lambda: self.status_label.configure(text=f"Error: {str(e)[:50]}"))
        
        threading.Thread(target=do_load, daemon=True).start()
    
    def _parse_swf(self, swf_path: str):
        """Parse SWF file using FFDec"""
        self.swf_data = {
            "path": swf_path, "filename": Path(swf_path).name,
            "header": {}, "scripts": [], "images": [], "shapes": [],
            "sounds": [], "fonts": [], "texts": [], "sprites": [],
            "binary": [], "frames": [], "tags": [],
        }
        
        if self.ffdec and self.ffdec.is_available:
            try:
                info = self.ffdec.get_swf_info(swf_path)
                self.swf_data["header"] = {
                    "Version": info.version,
                    "Size": f"{info.file_size:,} bytes",
                    "Dimensions": f"{info.width} x {info.height}",
                    "Frame Rate": f"{info.frame_rate} fps",
                    "Frame Count": info.frame_count,
                    "Compression": info.compression.value,
                    "AS Version": f"AS{info.as_version}",
                }
            except Exception as e:
                self.swf_data["header"]["Error"] = str(e)
            
            try:
                classes = self.ffdec.list_as3_classes(swf_path)
                self.swf_data["scripts"] = [
                    {"name": c.full_name, "package": c.package, "class": c.name}
                    for c in classes
                ]
            except:
                pass
            
            try:
                dump = self.ffdec.dump_swf(swf_path)
                self.swf_data["tags"] = dump.get("tags", [])
            except:
                pass
        else:
            self.swf_data["header"]["Note"] = "FFDec not available"
            try:
                with open(swf_path, "rb") as f:
                    header = f.read(8)
                self.swf_data["header"]["Signature"] = header[:3].decode('ascii', errors='ignore')
                self.swf_data["header"]["Version"] = header[3]
            except:
                pass
    
    def _populate_tree(self):
        """Populate tree with SWF data"""
        self.tree.delete(*self.tree.get_children())
        if not self.swf_data:
            return
        
        root = self.tree.insert("", "end", 
                                 text=f"{self.TAG_ICONS['swf']} {self.swf_data.get('filename', 'SWF')}",
                                 values=("SWF", ""), open=True)
        
        # Header
        header = self.tree.insert(root, "end", text=f"{self.TAG_ICONS['header']} Header",
                                   values=("Info", ""), open=True)
        for key, value in self.swf_data.get("header", {}).items():
            self.tree.insert(header, "end", text=f"  {key}: {value}", values=("Property", ""))
        
        # Scripts
        scripts = self.swf_data.get("scripts", [])
        if scripts:
            scripts_node = self.tree.insert(root, "end",
                text=f"{self.TAG_ICONS['scripts']} Scripts ({len(scripts)})",
                values=("AS3", f"{len(scripts)} classes"))
            
            packages: Dict[str, List] = {}
            for script in scripts:
                pkg = script.get("package", "")
                packages.setdefault(pkg, []).append(script)
            
            for pkg_name, pkg_scripts in sorted(packages.items()):
                if pkg_name:
                    pkg_node = self.tree.insert(scripts_node, "end",
                        text=f"{self.TAG_ICONS['as3_package']} {pkg_name}",
                        values=("Package", f"{len(pkg_scripts)} classes"))
                else:
                    pkg_node = scripts_node
                
                for script in pkg_scripts:
                    self.tree.insert(pkg_node, "end",
                        text=f"{self.TAG_ICONS['as3_class']} {script.get('class', 'Unknown')}",
                        values=("Class", ""), tags=("script",))
        
        # Tags
        tags = self.swf_data.get("tags", [])
        if tags:
            tags_node = self.tree.insert(root, "end",
                text=f"{self.TAG_ICONS['tag']} Raw Tags ({len(tags)})",
                values=("Tags", f"{len(tags)} tags"))
            for tag in tags[:100]:
                self.tree.insert(tags_node, "end",
                    text=f"Tag {tag.get('id', '?')}: {tag.get('raw', '')[:50]}",
                    values=("Tag", ""))
        
        # Placeholders
        for section, icon in [("images", "images"), ("shapes", "shapes"), 
                               ("sounds", "sounds"), ("binary", "binary")]:
            items = self.swf_data.get(section, [])
            self.tree.insert(root, "end",
                text=f"{self.TAG_ICONS[icon]} {section.title()} ({len(items)})",
                values=(section.title(), f"{len(items)} items"))
        
        script_count = len(scripts)
        tag_count = len(tags)
        self.status_label.configure(
            text=f"Loaded: {self.swf_data.get('filename', 'SWF')} | {script_count} scripts, {tag_count} tags")
    
    def _on_select(self, event):
        selection = self.tree.selection()
        if selection and self.on_item_select:
            item = self.tree.item(selection[0])
            self.on_item_select({"text": item.get("text", ""), "values": item.get("values", []),
                                  "tags": item.get("tags", [])})
    
    def _on_double_click(self, event):
        selection = self.tree.selection()
        if selection and self.on_item_double_click:
            item = self.tree.item(selection[0])
            self.on_item_double_click({"text": item.get("text", ""), "values": item.get("values", []),
                                        "tags": item.get("tags", [])})
    
    def _on_right_click(self, event):
        selection = self.tree.selection()
        if not selection:
            return
        menu = tk.Menu(self, tearoff=0, bg=self.COLORS["bg_medium"], fg=self.COLORS["text_primary"])
        menu.add_command(label="Export Selected", command=self._export_selected)
        menu.add_command(label="View Source", command=self._view_source)
        menu.add_separator()
        menu.add_command(label="Export All Scripts", command=self._export_all_scripts)
        menu.add_command(label="Export All Images", command=self._export_all_images)
        menu.add_command(label="Export All", command=self._export_all)
        menu.post(event.x_root, event.y_root)
    
    def _export_selected(self):
        if self.on_item_double_click:
            selection = self.tree.selection()
            if selection:
                self.on_item_double_click({"action": "export", "item": self.tree.item(selection[0])})
    
    def _view_source(self):
        if self.on_item_double_click:
            selection = self.tree.selection()
            if selection:
                self.on_item_double_click({"action": "view_source", "item": self.tree.item(selection[0])})
    
    def _export_all_scripts(self):
        if self.ffdec and self.current_swf:
            output_dir = filedialog.askdirectory(title="Select Export Directory")
            if output_dir:
                self.status_label.configure(text="Exporting scripts...")
                threading.Thread(target=lambda: self._do_export("scripts", output_dir), daemon=True).start()
    
    def _export_all_images(self):
        if self.ffdec and self.current_swf:
            output_dir = filedialog.askdirectory(title="Select Export Directory")
            if output_dir:
                self.status_label.configure(text="Exporting images...")
                threading.Thread(target=lambda: self._do_export("images", output_dir), daemon=True).start()
    
    def _export_all(self):
        if self.ffdec and self.current_swf:
            output_dir = filedialog.askdirectory(title="Select Export Directory")
            if output_dir:
                self.status_label.configure(text="Exporting all content...")
                threading.Thread(target=lambda: self._do_export("all", output_dir), daemon=True).start()
    
    def _do_export(self, export_type: str, output_dir: str):
        try:
            if export_type == "scripts":
                self.ffdec.export_scripts(self.current_swf, output_dir)
            elif export_type == "images":
                self.ffdec.export_images(self.current_swf, output_dir)
            elif export_type == "all":
                self.ffdec.export_all(self.current_swf, output_dir)
            self.after(0, lambda: self.status_label.configure(text=f"Export complete: {output_dir}"))
        except Exception as e:
            self.after(0, lambda: self.status_label.configure(text=f"Export failed: {str(e)[:50]}"))
    
    def _filter_tree(self):
        pass  # Filter implementation
    
    def _expand_all(self):
        def expand(item):
            self.tree.item(item, open=True)
            for child in self.tree.get_children(item):
                expand(child)
        for item in self.tree.get_children():
            expand(item)
    
    def _collapse_all(self):
        def collapse(item):
            self.tree.item(item, open=False)
            for child in self.tree.get_children(item):
                collapse(child)
        for item in self.tree.get_children():
            collapse(item)
    
    def _refresh(self):
        if self.current_swf:
            self.load_swf(self.current_swf)
    
    def set_ffdec(self, ffdec):
        self.ffdec = ffdec
