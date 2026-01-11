"""
Svony Studio - Asset Browser Panel
Panel for browsing SWF assets (images, sounds, etc.) with thumbnail support
"""
import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog
from typing import List, Dict, Optional, Callable
from pathlib import Path
from PIL import Image, ImageTk
import io
import os

from src.theme.ui_colors import get_colors


class AssetBrowserPanel(ctk.CTkFrame):
    """Panel for browsing and exporting SWF assets with thumbnails"""
    
    ASSET_TYPES = ["All", "Images", "Sounds", "Shapes", "Sprites", "Fonts", "Texts"]
    THUMB_SIZE = (64, 64)
    
    def __init__(self, parent, on_export: Optional[Callable] = None, 
                 cache_dir: Optional[str] = None):
        self.COLORS = get_colors()
        super().__init__(parent, fg_color=self.COLORS["bg_medium"])
        
        self.on_export = on_export
        self.assets: List[Dict] = []
        self.current_filter = "All"
        self.view_mode = "list"  # "list" or "grid"
        self.thumbnails: Dict[str, ImageTk.PhotoImage] = {}
        self.cache_dir = Path(cache_dir) if cache_dir else None
        
        self._create_ui()
    
    def _create_ui(self):
        """Create panel UI"""
        # Toolbar
        toolbar = ctk.CTkFrame(self, fg_color=self.COLORS["bg_dark"])
        toolbar.pack(fill="x", padx=5, pady=5)
        
        ctk.CTkLabel(toolbar, text="Filter:", 
                     text_color=self.COLORS["text_secondary"]).pack(side="left", padx=5)
        
        self.filter_var = ctk.StringVar(value="All")
        self.filter_menu = ctk.CTkOptionMenu(toolbar, values=self.ASSET_TYPES,
                                              variable=self.filter_var,
                                              fg_color=self.COLORS["bg_light"],
                                              command=self._on_filter)
        self.filter_menu.pack(side="left", padx=5)
        
        # View mode toggle
        self.view_btn = ctk.CTkButton(toolbar, text="Grid", width=50,
                                       fg_color=self.COLORS["bg_light"],
                                       command=self._toggle_view)
        self.view_btn.pack(side="left", padx=10)
        
        ctk.CTkButton(toolbar, text="Export All", width=80, 
                      fg_color=self.COLORS["accent_green"],
                      text_color="black", command=self._export_all).pack(side="right", padx=5)
        ctk.CTkButton(toolbar, text="Export Selected", width=100, 
                      fg_color=self.COLORS["bg_light"],
                      command=self._export_selected).pack(side="right", padx=5)
        
        # Asset count
        self.count_label = ctk.CTkLabel(toolbar, text="0 assets",
                                         text_color=self.COLORS["text_secondary"])
        self.count_label.pack(side="right", padx=10)
        
        # Asset list
        list_frame = ctk.CTkFrame(self, fg_color=self.COLORS["bg_light"])
        list_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Create treeview for assets
        columns = ("name", "type", "size", "dimensions")
        self.tree = tk.ttk.Treeview(list_frame, columns=columns, show="headings",
                                     style="Dark.Treeview")
        
        self.tree.heading("name", text="Name")
        self.tree.heading("type", text="Type")
        self.tree.heading("size", text="Size")
        self.tree.heading("dimensions", text="Dimensions")
        
        self.tree.column("name", width=200)
        self.tree.column("type", width=80)
        self.tree.column("size", width=80)
        self.tree.column("dimensions", width=100)
        
        # Scrollbar
        scrollbar = tk.Scrollbar(list_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Grid view frame (hidden by default)
        self.grid_frame = ctk.CTkScrollableFrame(self, fg_color=self.COLORS["bg_light"])
        
        # Preview area
        preview_frame = ctk.CTkFrame(self, fg_color=self.COLORS["bg_light"], height=120)
        preview_frame.pack(fill="x", padx=5, pady=5)
        preview_frame.pack_propagate(False)
        
        # Preview image
        self.preview_image_label = tk.Label(preview_frame, bg=self.COLORS["bg_light"])
        self.preview_image_label.pack(side="left", padx=10, pady=10)
        
        # Preview info
        preview_info = ctk.CTkFrame(preview_frame, fg_color=self.COLORS["bg_light"])
        preview_info.pack(side="left", fill="both", expand=True, padx=10)
        
        self.preview_name = ctk.CTkLabel(preview_info, text="Select an asset",
                                          text_color=self.COLORS["accent_green"],
                                          font=ctk.CTkFont(size=14, weight="bold"))
        self.preview_name.pack(anchor="w", pady=5)
        
        self.preview_details = ctk.CTkLabel(preview_info, text="",
                                             text_color=self.COLORS["text_secondary"])
        self.preview_details.pack(anchor="w")
        
        self.preview_path = ctk.CTkLabel(preview_info, text="",
                                          text_color=self.COLORS["text_secondary"],
                                          font=ctk.CTkFont(size=10))
        self.preview_path.pack(anchor="w")
    
    def set_assets(self, assets: List[Dict], assets_dir: Optional[str] = None):
        """Set assets from external source"""
        self.assets = assets
        self.assets_dir = Path(assets_dir) if assets_dir else None
        self._load_thumbnails()
        self._populate_list()
    
    def _load_thumbnails(self):
        """Load thumbnails for image assets"""
        self.thumbnails.clear()
        
        if not self.assets_dir:
            return
        
        for asset in self.assets:
            asset_type = asset.get("type", "").lower()
            if not any(t in asset_type for t in ["image", "bitmap", "png", "jpg"]):
                continue
            
            name = asset.get("name", "")
            # Try to find the exported image
            for ext in [".png", ".jpg", ".gif", ".bmp"]:
                img_path = self.assets_dir / f"{name}{ext}"
                if img_path.exists():
                    try:
                        img = Image.open(img_path)
                        img.thumbnail(self.THUMB_SIZE, Image.Resampling.LANCZOS)
                        self.thumbnails[name] = ImageTk.PhotoImage(img)
                    except Exception:
                        pass
                    break
    
    def _toggle_view(self):
        """Toggle between list and grid view"""
        if self.view_mode == "list":
            self.view_mode = "grid"
            self.view_btn.configure(text="List")
            self.tree.pack_forget()
            self.grid_frame.pack(fill="both", expand=True, padx=5, pady=5, before=self.preview_name.master.master)
            self._populate_grid()
        else:
            self.view_mode = "list"
            self.view_btn.configure(text="Grid")
            self.grid_frame.pack_forget()
            self.tree.master.pack(fill="both", expand=True, padx=5, pady=5)
            self._populate_list()
    
    def _populate_grid(self):
        """Populate grid view with thumbnails"""
        for widget in self.grid_frame.winfo_children():
            widget.destroy()
        
        filtered = self._filter_assets(self.assets)
        cols = 6
        
        for i, asset in enumerate(filtered):
            row, col = divmod(i, cols)
            
            frame = ctk.CTkFrame(self.grid_frame, fg_color=self.COLORS["bg_medium"],
                                  width=80, height=90)
            frame.grid(row=row, column=col, padx=3, pady=3)
            frame.grid_propagate(False)
            
            name = asset.get("name", "Unknown")
            
            # Thumbnail or icon
            if name in self.thumbnails:
                img_label = tk.Label(frame, image=self.thumbnails[name],
                                      bg=self.COLORS["bg_medium"])
                img_label.pack(pady=2)
            else:
                icon = self._get_type_icon(asset.get("type", ""))
                ctk.CTkLabel(frame, text=icon, font=ctk.CTkFont(size=24)).pack(pady=5)
            
            # Name (truncated)
            display_name = name[:10] + ".." if len(name) > 12 else name
            ctk.CTkLabel(frame, text=display_name, 
                        text_color=self.COLORS["text_primary"],
                        font=ctk.CTkFont(size=9)).pack()
            
            # Bind click
            frame.bind("<Button-1>", lambda e, a=asset: self._show_preview(a))
    
    def _get_type_icon(self, asset_type: str) -> str:
        """Get icon for asset type"""
        asset_type = asset_type.lower()
        if "image" in asset_type or "bitmap" in asset_type:
            return "🖼️"
        elif "sound" in asset_type or "audio" in asset_type:
            return "🔊"
        elif "shape" in asset_type:
            return "⬡"
        elif "sprite" in asset_type:
            return "🎬"
        elif "font" in asset_type:
            return "🔤"
        elif "text" in asset_type:
            return "📝"
        return "📄"
    
    def _show_preview(self, asset: Dict):
        """Show asset preview"""
        name = asset.get("name", "Unknown")
        
        # Update preview info
        self.preview_name.configure(text=name)
        self.preview_details.configure(
            text=f"Type: {asset.get('type', 'Unknown')} | Size: {self._format_size(asset.get('size', 0))}"
        )
        self.preview_path.configure(text=asset.get("path", ""))
        
        # Show thumbnail if available
        if name in self.thumbnails:
            self.preview_image_label.configure(image=self.thumbnails[name])
        else:
            self.preview_image_label.configure(image="")
    
    def _populate_list(self):
        """Populate asset list"""
        self.tree.delete(*self.tree.get_children())
        
        filtered = self._filter_assets(self.assets)
        
        for asset in filtered:
            self.tree.insert("", "end", values=(
                asset.get("name", "Unknown"),
                asset.get("type", "Unknown"),
                self._format_size(asset.get("size", 0)),
                asset.get("dimensions", "-")
            ))
        
        self.count_label.configure(text=f"{len(filtered)} assets")
    
    def _filter_assets(self, assets: List[Dict]) -> List[Dict]:
        """Filter assets by current filter"""
        if self.current_filter == "All":
            return assets
        
        type_map = {
            "Images": ["image", "bitmap", "jpg", "png", "gif"],
            "Sounds": ["sound", "audio", "mp3", "wav"],
            "Shapes": ["shape", "morphshape"],
            "Sprites": ["sprite", "movieclip"],
            "Fonts": ["font", "text"],
            "Texts": ["definetext", "statictext", "dynamictext"]
        }
        
        allowed = type_map.get(self.current_filter, [])
        return [a for a in assets if any(t in a.get("type", "").lower() for t in allowed)]
    
    def _format_size(self, size: int) -> str:
        """Format file size"""
        if size < 1024:
            return f"{size} B"
        elif size < 1024 * 1024:
            return f"{size // 1024} KB"
        else:
            return f"{size // (1024 * 1024)} MB"
    
    def _on_filter(self, value):
        """Handle filter change"""
        self.current_filter = value
        self._populate_list()
    
    def _export_selected(self):
        """Export selected assets"""
        selection = self.tree.selection()
        if not selection:
            return
        
        output_dir = filedialog.askdirectory(title="Select Export Directory")
        if output_dir and self.on_export:
            items = [self.tree.item(s)["values"][0] for s in selection]
            self.on_export(items, output_dir)
    
    def _export_all(self):
        """Export all visible assets"""
        output_dir = filedialog.askdirectory(title="Select Export Directory")
        if output_dir and self.on_export:
            items = [self.tree.item(c)["values"][0] for c in self.tree.get_children()]
            self.on_export(items, output_dir)
    
    def get_selected(self) -> List[str]:
        """Get selected asset names"""
        return [self.tree.item(s)["values"][0] for s in self.tree.selection()]
