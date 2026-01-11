"""
Svony Studio - Asset Preview Panel
Preview and export images, sounds, shapes from SWF files
"""
import customtkinter as ctk
import tkinter as tk
from tkinter import ttk, filedialog
from typing import Dict, List, Optional, Callable, Any
from pathlib import Path
import threading
import os


class AssetPreviewPanel(ctk.CTkFrame):
    """Asset preview panel for images, sounds, and shapes"""
    
    COLORS = {
        "bg_dark": "#0a0a0a",
        "bg_medium": "#1a1a1a",
        "bg_light": "#2a2a2a",
        "accent_green": "#00ff00",
        "accent_orange": "#ff9900",
        "accent_cyan": "#00ffff",
        "text_primary": "#e0e0e0",
        "text_secondary": "#808080",
    }
    
    ASSET_ICONS = {
        "image": "🖼️", "shape": "🔷", "sound": "🔊",
        "font": "🔤", "sprite": "🎬", "binary": "📦",
    }
    
    def __init__(self, parent, ffdec=None, on_asset_select: Optional[Callable] = None):
        super().__init__(parent, fg_color=self.COLORS["bg_medium"])
        
        self.ffdec = ffdec
        self.on_asset_select = on_asset_select
        self.current_swf: Optional[str] = None
        self.assets: Dict[str, List[Dict]] = {
            "images": [], "shapes": [], "sounds": [],
            "fonts": [], "sprites": [], "binary": []
        }
        self.current_asset: Optional[Dict] = None
        self.preview_image = None
        
        self._create_ui()
    
    def _create_ui(self):
        """Create the panel UI"""
        # Header
        header = ctk.CTkFrame(self, fg_color=self.COLORS["bg_dark"], height=40)
        header.pack(fill="x", padx=5, pady=5)
        header.pack_propagate(False)
        
        ctk.CTkLabel(header, text="🎨 ASSET BROWSER",
                     font=ctk.CTkFont(size=14, weight="bold"),
                     text_color=self.COLORS["accent_cyan"]).pack(side="left", padx=10, pady=5)
        
        # Asset type filter
        self.asset_type = ctk.CTkOptionMenu(
            header, values=["All", "Images", "Shapes", "Sounds", "Fonts", "Sprites", "Binary"],
            fg_color=self.COLORS["bg_light"], width=100,
            command=self._filter_assets
        )
        self.asset_type.pack(side="right", padx=10)
        ctk.CTkLabel(header, text="Type:", text_color=self.COLORS["text_secondary"]).pack(side="right")
        
        # Main content - split view
        content = ctk.CTkFrame(self, fg_color=self.COLORS["bg_dark"])
        content.pack(fill="both", expand=True, padx=5, pady=5)
        
        paned = tk.PanedWindow(content, orient=tk.HORIZONTAL, sashwidth=5,
                                bg=self.COLORS["accent_cyan"])
        paned.pack(fill="both", expand=True)
        
        # Left: Asset list
        list_frame = ctk.CTkFrame(paned, fg_color=self.COLORS["bg_light"])
        paned.add(list_frame, minsize=250)
        
        # Search
        search_frame = ctk.CTkFrame(list_frame, fg_color="transparent")
        search_frame.pack(fill="x", padx=5, pady=5)
        
        self.search_var = ctk.StringVar()
        self.search_var.trace_add("write", lambda *args: self._filter_assets())
        ctk.CTkEntry(search_frame, textvariable=self.search_var,
                     placeholder_text="Search assets...",
                     fg_color=self.COLORS["bg_dark"]).pack(fill="x")
        
        # Asset listbox
        self.asset_list = tk.Listbox(list_frame, bg=self.COLORS["bg_dark"],
                                      fg=self.COLORS["text_primary"],
                                      selectbackground=self.COLORS["accent_cyan"],
                                      selectforeground="black",
                                      font=("Consolas", 10), relief="flat")
        self.asset_list.pack(fill="both", expand=True, padx=5, pady=5)
        self.asset_list.bind("<<ListboxSelect>>", self._on_asset_select)
        self.asset_list.bind("<Double-1>", self._on_asset_double_click)
        
        # Right: Preview area
        preview_frame = ctk.CTkFrame(paned, fg_color=self.COLORS["bg_light"])
        paned.add(preview_frame, minsize=300)
        
        # Preview header
        preview_header = ctk.CTkFrame(preview_frame, fg_color=self.COLORS["bg_dark"], height=35)
        preview_header.pack(fill="x", padx=5, pady=5)
        preview_header.pack_propagate(False)
        
        self.preview_title = ctk.CTkLabel(preview_header, text="No asset selected",
                                           text_color=self.COLORS["accent_cyan"])
        self.preview_title.pack(side="left", padx=10, pady=5)
        
        ctk.CTkButton(preview_header, text="Export", width=60,
                      fg_color=self.COLORS["accent_green"], text_color="black",
                      command=self._export_selected).pack(side="right", padx=5)
        
        # Preview canvas
        self.preview_canvas = tk.Canvas(preview_frame, bg=self.COLORS["bg_dark"],
                                         highlightthickness=0)
        self.preview_canvas.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Checkerboard pattern for transparency
        self._draw_checkerboard()
        
        # Asset info
        info_frame = ctk.CTkFrame(preview_frame, fg_color=self.COLORS["bg_dark"])
        info_frame.pack(fill="x", padx=5, pady=5)
        
        self.info_labels = {}
        for key in ["Type", "Size", "Dimensions", "Format"]:
            row = ctk.CTkFrame(info_frame, fg_color="transparent")
            row.pack(fill="x", padx=10, pady=1)
            ctk.CTkLabel(row, text=f"{key}:", width=80,
                        text_color=self.COLORS["text_secondary"]).pack(side="left")
            self.info_labels[key.lower()] = ctk.CTkLabel(row, text="-",
                                                          text_color=self.COLORS["accent_cyan"])
            self.info_labels[key.lower()].pack(side="left", padx=5)
        
        # Toolbar
        toolbar = ctk.CTkFrame(self, fg_color=self.COLORS["bg_dark"], height=40)
        toolbar.pack(fill="x", padx=5, pady=5)
        toolbar.pack_propagate(False)
        
        ctk.CTkButton(toolbar, text="📥 Export All", width=100,
                      fg_color=self.COLORS["accent_green"], text_color="black",
                      command=self._export_all).pack(side="left", padx=5, pady=5)
        ctk.CTkButton(toolbar, text="Export Images", width=100,
                      fg_color=self.COLORS["bg_light"],
                      command=lambda: self._export_type("images")).pack(side="left", padx=2)
        ctk.CTkButton(toolbar, text="Export Shapes", width=100,
                      fg_color=self.COLORS["bg_light"],
                      command=lambda: self._export_type("shapes")).pack(side="left", padx=2)
        ctk.CTkButton(toolbar, text="Export Sounds", width=100,
                      fg_color=self.COLORS["bg_light"],
                      command=lambda: self._export_type("sounds")).pack(side="left", padx=2)
        
        self.status_label = ctk.CTkLabel(toolbar, text="No SWF loaded",
                                          text_color=self.COLORS["text_secondary"])
        self.status_label.pack(side="right", padx=10)
    
    def load_swf(self, swf_path: str):
        """Load assets from SWF"""
        self.current_swf = swf_path
        self.status_label.configure(text=f"Loading: {Path(swf_path).name}...")
        
        def do_load():
            try:
                self._scan_assets(swf_path)
                self.after(0, self._populate_list)
            except Exception as e:
                self.after(0, lambda: self.status_label.configure(text=f"Error: {str(e)[:50]}"))
        
        threading.Thread(target=do_load, daemon=True).start()
    
    def _scan_assets(self, swf_path: str):
        """Scan SWF for assets"""
        self.assets = {k: [] for k in self.assets}
        
        if self.ffdec and self.ffdec.is_available:
            import tempfile
            with tempfile.TemporaryDirectory() as tmpdir:
                # Export all to temp directory to scan
                try:
                    # Export images
                    img_dir = Path(tmpdir) / "images"
                    img_dir.mkdir()
                    self.ffdec.export_images(swf_path, str(img_dir))
                    for img in img_dir.rglob("*"):
                        if img.is_file():
                            self.assets["images"].append({
                                "name": img.name,
                                "path": str(img),
                                "size": img.stat().st_size,
                                "type": "image",
                            })
                except:
                    pass
                
                try:
                    # Export shapes
                    shape_dir = Path(tmpdir) / "shapes"
                    shape_dir.mkdir()
                    self.ffdec.export_shapes(swf_path, str(shape_dir))
                    for shape in shape_dir.rglob("*"):
                        if shape.is_file():
                            self.assets["shapes"].append({
                                "name": shape.name,
                                "path": str(shape),
                                "size": shape.stat().st_size,
                                "type": "shape",
                            })
                except:
                    pass
                
                try:
                    # Export sounds
                    sound_dir = Path(tmpdir) / "sounds"
                    sound_dir.mkdir()
                    self.ffdec.export_sounds(swf_path, str(sound_dir))
                    for sound in sound_dir.rglob("*"):
                        if sound.is_file():
                            self.assets["sounds"].append({
                                "name": sound.name,
                                "path": str(sound),
                                "size": sound.stat().st_size,
                                "type": "sound",
                            })
                except:
                    pass
    
    def _populate_list(self):
        """Populate asset list"""
        self.asset_list.delete(0, tk.END)
        
        total = 0
        for asset_type, assets in self.assets.items():
            icon = self.ASSET_ICONS.get(asset_type.rstrip('s'), "📄")
            for asset in assets:
                display = f"{icon} {asset['name']}"
                self.asset_list.insert(tk.END, display)
                total += 1
        
        self.status_label.configure(text=f"Found {total} assets")
    
    def _filter_assets(self, *args):
        """Filter asset list"""
        self.asset_list.delete(0, tk.END)
        
        search = self.search_var.get().lower()
        type_filter = self.asset_type.get().lower()
        
        for asset_type, assets in self.assets.items():
            if type_filter != "all" and not asset_type.startswith(type_filter.rstrip('s')):
                continue
            
            icon = self.ASSET_ICONS.get(asset_type.rstrip('s'), "📄")
            for asset in assets:
                if search and search not in asset['name'].lower():
                    continue
                display = f"{icon} {asset['name']}"
                self.asset_list.insert(tk.END, display)
    
    def _on_asset_select(self, event):
        """Handle asset selection"""
        selection = self.asset_list.curselection()
        if not selection:
            return
        
        idx = selection[0]
        asset = self._get_asset_by_index(idx)
        if asset:
            self.current_asset = asset
            self._show_preview(asset)
            if self.on_asset_select:
                self.on_asset_select(asset)
    
    def _on_asset_double_click(self, event):
        """Handle double-click to export"""
        self._export_selected()
    
    def _get_asset_by_index(self, idx: int) -> Optional[Dict]:
        """Get asset by list index"""
        current = 0
        for assets in self.assets.values():
            for asset in assets:
                if current == idx:
                    return asset
                current += 1
        return None
    
    def _show_preview(self, asset: Dict):
        """Show asset preview"""
        self.preview_title.configure(text=asset['name'])
        self.info_labels["type"].configure(text=asset.get('type', '-'))
        self.info_labels["size"].configure(text=f"{asset.get('size', 0):,} bytes")
        self.info_labels["format"].configure(text=Path(asset['name']).suffix.upper())
        
        self.preview_canvas.delete("all")
        self._draw_checkerboard()
        
        if asset.get('type') == 'image' and os.path.exists(asset.get('path', '')):
            try:
                from PIL import Image, ImageTk
                img = Image.open(asset['path'])
                self.info_labels["dimensions"].configure(text=f"{img.width} x {img.height}")
                
                # Resize to fit canvas
                canvas_w = self.preview_canvas.winfo_width() or 300
                canvas_h = self.preview_canvas.winfo_height() or 300
                img.thumbnail((canvas_w - 20, canvas_h - 20))
                
                self.preview_image = ImageTk.PhotoImage(img)
                self.preview_canvas.create_image(canvas_w // 2, canvas_h // 2,
                                                  image=self.preview_image, anchor="center")
            except Exception as e:
                self.preview_canvas.create_text(150, 150, text=f"Cannot preview: {str(e)[:30]}",
                                                 fill=self.COLORS["text_secondary"])
        else:
            self.info_labels["dimensions"].configure(text="-")
            self.preview_canvas.create_text(150, 150, text=f"Preview not available\n{asset.get('type', 'Unknown')} file",
                                             fill=self.COLORS["text_secondary"], justify="center")
    
    def _draw_checkerboard(self):
        """Draw checkerboard pattern for transparency"""
        size = 10
        colors = [self.COLORS["bg_dark"], self.COLORS["bg_medium"]]
        for y in range(0, 400, size):
            for x in range(0, 400, size):
                color = colors[(x // size + y // size) % 2]
                self.preview_canvas.create_rectangle(x, y, x + size, y + size,
                                                      fill=color, outline="")
    
    def _export_selected(self):
        """Export selected asset"""
        if not self.current_asset:
            return
        
        filepath = filedialog.asksaveasfilename(
            title="Export Asset",
            initialfile=self.current_asset['name'],
            filetypes=[("All files", "*.*")]
        )
        
        if filepath:
            import shutil
            src = self.current_asset.get('path')
            if src and os.path.exists(src):
                shutil.copy2(src, filepath)
                self.status_label.configure(text=f"Exported: {Path(filepath).name}")
    
    def _export_all(self):
        """Export all assets"""
        if not self.current_swf or not self.ffdec:
            return
        
        output_dir = filedialog.askdirectory(title="Select Export Directory")
        if output_dir:
            self.status_label.configure(text="Exporting all assets...")
            
            def do_export():
                try:
                    self.ffdec.export_all(self.current_swf, output_dir)
                    self.after(0, lambda: self.status_label.configure(text=f"Exported to: {output_dir}"))
                except Exception as e:
                    self.after(0, lambda: self.status_label.configure(text=f"Error: {str(e)[:50]}"))
            
            threading.Thread(target=do_export, daemon=True).start()
    
    def _export_type(self, asset_type: str):
        """Export specific asset type"""
        if not self.current_swf or not self.ffdec:
            return
        
        output_dir = filedialog.askdirectory(title=f"Select Export Directory for {asset_type}")
        if output_dir:
            self.status_label.configure(text=f"Exporting {asset_type}...")
            
            def do_export():
                try:
                    if asset_type == "images":
                        self.ffdec.export_images(self.current_swf, output_dir)
                    elif asset_type == "shapes":
                        self.ffdec.export_shapes(self.current_swf, output_dir)
                    elif asset_type == "sounds":
                        self.ffdec.export_sounds(self.current_swf, output_dir)
                    self.after(0, lambda: self.status_label.configure(text=f"Exported to: {output_dir}"))
                except Exception as e:
                    self.after(0, lambda: self.status_label.configure(text=f"Error: {str(e)[:50]}"))
            
            threading.Thread(target=do_export, daemon=True).start()
    
    def set_ffdec(self, ffdec):
        self.ffdec = ffdec
