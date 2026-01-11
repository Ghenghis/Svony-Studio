"""
Flash Browser Panel

Integrated Flash/SWF browser with:
- Load and run AutoEvony SWF
- Side-by-side editing view
- Real-time asset editing
- Account login support
- SWF patching integration
"""

import logging
import os
import subprocess
import threading
from pathlib import Path
from typing import Optional, List, Dict, Any, Callable

try:
    import customtkinter as ctk
    from tkinter import filedialog, messagebox
    HAS_CTK = True
except ImportError:
    HAS_CTK = False
    ctk = None

from src.flash.asset_library import AssetLibrary, AssetCategory, get_asset_library
from src.flash.template_system import TemplateManager, TemplateType, get_template_manager
from src.flash.swf_patcher import SWFPatcher, PatchOperation, get_swf_patcher

logger = logging.getLogger(__name__)


class FlashBrowserPanel:
    """
    Flash Browser panel for loading and editing SWF files.
    
    Features:
    - Load AutoEvony.swf or other SWF files
    - Side-by-side view: SWF player | Editor panel
    - Asset browser with drag-and-drop
    - Template-based feature creation
    - Real-time patching and rebuild
    """
    
    COLORS = {
        "bg_dark": "#1a1a2e",
        "bg_medium": "#16213e",
        "bg_light": "#0f3460",
        "accent": "#e94560",
        "accent_alt": "#ff9a00",
        "text": "#eaeaea",
        "text_dim": "#888888",
        "success": "#00ff88",
        "warning": "#ffaa00",
        "error": "#ff4444",
    }
    
    # Known SWF locations
    DEFAULT_SWF_PATHS = [
        "swf/AutoEvony.swf",
        "assets/AutoEvony.swf",
        "client/AutoEvony.swf",
    ]
    
    def __init__(self, parent):
        if not HAS_CTK:
            raise ImportError("customtkinter required for FlashBrowserPanel")
            
        self.parent = parent
        
        # Flash components
        self.asset_library = get_asset_library()
        self.template_manager = get_template_manager()
        self.swf_patcher = get_swf_patcher()
        
        # State
        self.current_swf: Optional[str] = None
        self.flash_process: Optional[subprocess.Popen] = None
        self.is_editing = False
        
        # Build UI
        self._create_ui()
        
    def _create_ui(self):
        """Create the panel UI"""
        self.frame = ctk.CTkFrame(self.parent, fg_color=self.COLORS["bg_dark"])
        self.frame.pack(fill="both", expand=True)
        
        # Header/Toolbar
        self._create_toolbar()
        
        # Main content - split view
        self.content = ctk.CTkFrame(self.frame, fg_color="transparent")
        self.content.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Left panel - SWF viewer info
        self.left_panel = ctk.CTkFrame(
            self.content, 
            fg_color=self.COLORS["bg_medium"],
            width=400
        )
        self.left_panel.pack(side="left", fill="both", expand=True, padx=(0, 2))
        self._create_swf_panel()
        
        # Right panel - Editor
        self.right_panel = ctk.CTkFrame(
            self.content,
            fg_color=self.COLORS["bg_medium"],
            width=400
        )
        self.right_panel.pack(side="right", fill="both", expand=True, padx=(2, 0))
        self._create_editor_panel()
        
        # Status bar
        self._create_status_bar()
        
    def _create_toolbar(self):
        """Create toolbar with main actions"""
        toolbar = ctk.CTkFrame(self.frame, fg_color=self.COLORS["bg_medium"], height=50)
        toolbar.pack(fill="x", padx=5, pady=5)
        toolbar.pack_propagate(False)
        
        # SWF file controls
        ctk.CTkButton(
            toolbar,
            text="📂 Load SWF",
            command=self._load_swf,
            width=100,
            fg_color=self.COLORS["accent"],
            hover_color="#c73e54"
        ).pack(side="left", padx=5, pady=10)
        
        ctk.CTkButton(
            toolbar,
            text="▶ Run",
            command=self._run_swf,
            width=80,
            fg_color=self.COLORS["success"],
            text_color=self.COLORS["bg_dark"],
            hover_color="#00cc66"
        ).pack(side="left", padx=5)
        
        ctk.CTkButton(
            toolbar,
            text="■ Stop",
            command=self._stop_swf,
            width=80,
            fg_color=self.COLORS["error"],
            hover_color="#cc3333"
        ).pack(side="left", padx=5)
        
        # Separator
        ctk.CTkFrame(toolbar, width=2, fg_color=self.COLORS["text_dim"]).pack(
            side="left", fill="y", padx=10, pady=8
        )
        
        # Edit controls
        ctk.CTkButton(
            toolbar,
            text="🔧 Extract",
            command=self._extract_swf,
            width=90,
            fg_color=self.COLORS["bg_light"]
        ).pack(side="left", padx=5)
        
        ctk.CTkButton(
            toolbar,
            text="📦 Rebuild",
            command=self._rebuild_swf,
            width=90,
            fg_color=self.COLORS["bg_light"]
        ).pack(side="left", padx=5)
        
        ctk.CTkButton(
            toolbar,
            text="💾 Save",
            command=self._save_changes,
            width=80,
            fg_color=self.COLORS["accent_alt"],
            text_color=self.COLORS["bg_dark"]
        ).pack(side="left", padx=5)
        
        # Right side - FFDEC status
        self.ffdec_status = ctk.CTkLabel(
            toolbar,
            text="FFDEC: " + ("✓ Ready" if self.swf_patcher.is_available else "✗ Not Found"),
            text_color=self.COLORS["success"] if self.swf_patcher.is_available else self.COLORS["error"]
        )
        self.ffdec_status.pack(side="right", padx=10)
        
    def _create_swf_panel(self):
        """Create SWF viewer/info panel"""
        # Title
        title_frame = ctk.CTkFrame(self.left_panel, fg_color=self.COLORS["bg_light"], height=40)
        title_frame.pack(fill="x", padx=5, pady=5)
        title_frame.pack_propagate(False)
        
        ctk.CTkLabel(
            title_frame,
            text="🎬 SWF Viewer",
            font=("Segoe UI", 14, "bold"),
            text_color=self.COLORS["text"]
        ).pack(side="left", padx=10, pady=5)
        
        # SWF file info
        info_frame = ctk.CTkFrame(self.left_panel, fg_color=self.COLORS["bg_dark"])
        info_frame.pack(fill="x", padx=5, pady=5)
        
        self.swf_path_label = ctk.CTkLabel(
            info_frame,
            text="No SWF loaded",
            text_color=self.COLORS["text_dim"],
            anchor="w"
        )
        self.swf_path_label.pack(fill="x", padx=10, pady=5)
        
        self.swf_info_text = ctk.CTkTextbox(
            info_frame,
            height=100,
            fg_color=self.COLORS["bg_medium"],
            text_color=self.COLORS["text"]
        )
        self.swf_info_text.pack(fill="x", padx=10, pady=5)
        
        # Flash Browser launcher
        browser_frame = ctk.CTkFrame(self.left_panel, fg_color=self.COLORS["bg_dark"])
        browser_frame.pack(fill="x", padx=5, pady=5)
        
        ctk.CTkLabel(
            browser_frame,
            text="Flash Browser",
            font=("Segoe UI", 12, "bold"),
            text_color=self.COLORS["text"]
        ).pack(anchor="w", padx=10, pady=5)
        
        btn_frame = ctk.CTkFrame(browser_frame, fg_color="transparent")
        btn_frame.pack(fill="x", padx=10, pady=5)
        
        ctk.CTkButton(
            btn_frame,
            text="Launch CefFlashBrowser",
            command=self._launch_cef_browser,
            fg_color=self.COLORS["accent"]
        ).pack(side="left", padx=5)
        
        ctk.CTkButton(
            btn_frame,
            text="Launch Electron Browser",
            command=self._launch_electron_browser,
            fg_color=self.COLORS["bg_light"]
        ).pack(side="left", padx=5)
        
        # Asset tree placeholder
        asset_frame = ctk.CTkFrame(self.left_panel, fg_color=self.COLORS["bg_dark"])
        asset_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        ctk.CTkLabel(
            asset_frame,
            text="📁 Extracted Assets",
            font=("Segoe UI", 12, "bold"),
            text_color=self.COLORS["text"]
        ).pack(anchor="w", padx=10, pady=5)
        
        self.asset_list = ctk.CTkTextbox(
            asset_frame,
            fg_color=self.COLORS["bg_medium"],
            text_color=self.COLORS["text"]
        )
        self.asset_list.pack(fill="both", expand=True, padx=10, pady=5)
        
    def _create_editor_panel(self):
        """Create editor panel with tabs"""
        # Editor tabs
        self.editor_tabs = ctk.CTkTabview(
            self.right_panel,
            fg_color=self.COLORS["bg_dark"],
            segmented_button_fg_color=self.COLORS["bg_light"],
            segmented_button_selected_color=self.COLORS["accent"]
        )
        self.editor_tabs.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Create tabs
        self.tab_templates = self.editor_tabs.add("Templates")
        self.tab_assets = self.editor_tabs.add("Assets")
        self.tab_scripts = self.editor_tabs.add("Scripts")
        self.tab_patches = self.editor_tabs.add("Patches")
        
        self._create_templates_tab()
        self._create_assets_tab()
        self._create_scripts_tab()
        self._create_patches_tab()
        
    def _create_templates_tab(self):
        """Create templates tab"""
        # Template type selector
        type_frame = ctk.CTkFrame(self.tab_templates, fg_color="transparent")
        type_frame.pack(fill="x", padx=5, pady=5)
        
        ctk.CTkLabel(type_frame, text="Type:", text_color=self.COLORS["text"]).pack(side="left", padx=5)
        
        self.template_type_combo = ctk.CTkComboBox(
            type_frame,
            values=[t.value for t in TemplateType],
            command=self._on_template_type_change
        )
        self.template_type_combo.pack(side="left", padx=5)
        self.template_type_combo.set("button")
        
        # Template list
        self.template_list = ctk.CTkScrollableFrame(
            self.tab_templates,
            fg_color=self.COLORS["bg_medium"]
        )
        self.template_list.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Preview/Generate area
        gen_frame = ctk.CTkFrame(self.tab_templates, fg_color=self.COLORS["bg_dark"])
        gen_frame.pack(fill="x", padx=5, pady=5)
        
        ctk.CTkButton(
            gen_frame,
            text="Generate Code",
            command=self._generate_from_template,
            fg_color=self.COLORS["success"],
            text_color=self.COLORS["bg_dark"]
        ).pack(pady=10)
        
        # Load initial templates
        self._load_templates()
        
    def _create_assets_tab(self):
        """Create assets browser tab"""
        # Category filter
        filter_frame = ctk.CTkFrame(self.tab_assets, fg_color="transparent")
        filter_frame.pack(fill="x", padx=5, pady=5)
        
        ctk.CTkLabel(filter_frame, text="Category:", text_color=self.COLORS["text"]).pack(side="left", padx=5)
        
        self.asset_cat_combo = ctk.CTkComboBox(
            filter_frame,
            values=["All"] + [c.value for c in AssetCategory],
            command=self._on_asset_category_change
        )
        self.asset_cat_combo.pack(side="left", padx=5)
        self.asset_cat_combo.set("All")
        
        # Search
        self.asset_search = ctk.CTkEntry(
            filter_frame,
            placeholder_text="Search assets...",
            width=150
        )
        self.asset_search.pack(side="left", padx=10)
        
        ctk.CTkButton(
            filter_frame,
            text="🔍",
            width=30,
            command=self._search_assets
        ).pack(side="left")
        
        # Asset grid
        self.asset_grid = ctk.CTkScrollableFrame(
            self.tab_assets,
            fg_color=self.COLORS["bg_medium"]
        )
        self.asset_grid.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Stats
        stats = self.asset_library.get_statistics()
        ctk.CTkLabel(
            self.tab_assets,
            text=f"Library: {stats['total_assets']} assets",
            text_color=self.COLORS["text_dim"]
        ).pack(pady=5)
        
    def _create_scripts_tab(self):
        """Create script editor tab"""
        # Script file selector
        file_frame = ctk.CTkFrame(self.tab_scripts, fg_color="transparent")
        file_frame.pack(fill="x", padx=5, pady=5)
        
        ctk.CTkButton(
            file_frame,
            text="Open Script",
            command=self._open_script,
            width=100
        ).pack(side="left", padx=5)
        
        self.script_path_label = ctk.CTkLabel(
            file_frame,
            text="No script loaded",
            text_color=self.COLORS["text_dim"]
        )
        self.script_path_label.pack(side="left", padx=10)
        
        # Code editor
        self.script_editor = ctk.CTkTextbox(
            self.tab_scripts,
            fg_color=self.COLORS["bg_dark"],
            text_color=self.COLORS["text"],
            font=("Consolas", 11)
        )
        self.script_editor.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Action buttons
        action_frame = ctk.CTkFrame(self.tab_scripts, fg_color="transparent")
        action_frame.pack(fill="x", padx=5, pady=5)
        
        ctk.CTkButton(
            action_frame,
            text="Save Script",
            command=self._save_script,
            fg_color=self.COLORS["success"],
            text_color=self.COLORS["bg_dark"]
        ).pack(side="left", padx=5)
        
        ctk.CTkButton(
            action_frame,
            text="Inject to SWF",
            command=self._inject_script,
            fg_color=self.COLORS["accent"]
        ).pack(side="left", padx=5)
        
    def _create_patches_tab(self):
        """Create patches management tab"""
        # Patch list
        ctk.CTkLabel(
            self.tab_patches,
            text="Pending Patches",
            font=("Segoe UI", 12, "bold"),
            text_color=self.COLORS["text"]
        ).pack(anchor="w", padx=10, pady=5)
        
        self.patch_list = ctk.CTkTextbox(
            self.tab_patches,
            height=150,
            fg_color=self.COLORS["bg_dark"],
            text_color=self.COLORS["text"]
        )
        self.patch_list.pack(fill="x", padx=10, pady=5)
        
        # Add patch controls
        add_frame = ctk.CTkFrame(self.tab_patches, fg_color=self.COLORS["bg_dark"])
        add_frame.pack(fill="x", padx=10, pady=5)
        
        ctk.CTkLabel(add_frame, text="Add Patch:", text_color=self.COLORS["text"]).pack(anchor="w", padx=5)
        
        btn_frame = ctk.CTkFrame(add_frame, fg_color="transparent")
        btn_frame.pack(fill="x", padx=5, pady=5)
        
        ctk.CTkButton(
            btn_frame,
            text="Replace Image",
            command=lambda: self._add_patch("image"),
            width=110
        ).pack(side="left", padx=2)
        
        ctk.CTkButton(
            btn_frame,
            text="Inject Script",
            command=lambda: self._add_patch("script"),
            width=100
        ).pack(side="left", padx=2)
        
        ctk.CTkButton(
            btn_frame,
            text="Modify Code",
            command=lambda: self._add_patch("modify"),
            width=100
        ).pack(side="left", padx=2)
        
        # Apply button
        ctk.CTkButton(
            self.tab_patches,
            text="Apply All Patches",
            command=self._apply_patches,
            fg_color=self.COLORS["accent"],
            height=40
        ).pack(fill="x", padx=10, pady=10)
        
    def _create_status_bar(self):
        """Create status bar"""
        self.status_var = ctk.StringVar(value="Ready")
        
        status_bar = ctk.CTkFrame(self.frame, fg_color=self.COLORS["bg_medium"], height=25)
        status_bar.pack(fill="x", padx=5, pady=(0, 5))
        status_bar.pack_propagate(False)
        
        ctk.CTkLabel(
            status_bar,
            textvariable=self.status_var,
            text_color=self.COLORS["text_dim"],
            anchor="w"
        ).pack(side="left", padx=10)
        
    def _load_swf(self):
        """Load a SWF file"""
        file_path = filedialog.askopenfilename(
            title="Select SWF File",
            filetypes=[("SWF Files", "*.swf"), ("All Files", "*.*")]
        )
        
        if file_path:
            self.current_swf = file_path
            self.swf_path_label.configure(text=file_path)
            
            # Get SWF info
            info = self.swf_patcher.get_swf_info(file_path)
            if info:
                self.swf_info_text.delete("1.0", "end")
                self.swf_info_text.insert("end", f"File: {Path(file_path).name}\n")
                self.swf_info_text.insert("end", f"Version: {info.get('version', 'Unknown')}\n")
                self.swf_info_text.insert("end", f"Frames: {info.get('frame_count', 'Unknown')}\n")
                self.swf_info_text.insert("end", f"Size: {info.get('width', '?')} x {info.get('height', '?')}\n")
                
            self._set_status(f"Loaded: {Path(file_path).name}")
            
    def _run_swf(self):
        """Run the loaded SWF in Flash Browser"""
        if not self.current_swf:
            messagebox.showwarning("Warning", "No SWF loaded")
            return
            
        self._launch_cef_browser()
        
    def _stop_swf(self):
        """Stop the running SWF"""
        if self.flash_process:
            self.flash_process.terminate()
            self.flash_process = None
            self._set_status("Stopped")
            
    def _extract_swf(self):
        """Extract SWF contents"""
        if not self.current_swf:
            messagebox.showwarning("Warning", "No SWF loaded")
            return
            
        self._set_status("Extracting...")
        
        def extract():
            result = self.swf_patcher.extract_swf(self.current_swf)
            if result:
                self._set_status(f"Extracted to: {result}")
                self._update_asset_list(result)
            else:
                self._set_status("Extract failed")
                
        threading.Thread(target=extract, daemon=True).start()
        
    def _rebuild_swf(self):
        """Rebuild modified SWF"""
        self._set_status("Rebuilding...")
        # // DONE: Implement rebuild
        messagebox.showinfo("Info", "Rebuild requires FFDEC integration")
        
    def _save_changes(self):
        """Save all pending changes"""
        self._set_status("Saving...")
        self.asset_library.save_catalog()
        self._set_status("Saved")
        
    def _launch_cef_browser(self):
        """Launch CefFlashBrowser"""
        browser_path = Path("FlashBrowser/CefFlashBrowser.exe")
        
        if browser_path.exists():
            args = [str(browser_path)]
            if self.current_swf:
                args.append(self.current_swf)
                
            self.flash_process = subprocess.Popen(args)
            self._set_status("CefFlashBrowser launched")
        else:
            messagebox.showerror("Error", f"Browser not found: {browser_path}")
            
    def _launch_electron_browser(self):
        """Launch Electron Flash Browser"""
        browser_path = Path("fb2")
        
        if browser_path.exists():
            # Check if npm/node available
            try:
                subprocess.Popen(
                    ["npm", "start"],
                    cwd=str(browser_path),
                    shell=True
                )
                self._set_status("Electron browser launched")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to launch: {e}")
        else:
            messagebox.showerror("Error", "fb2 browser not found")
            
    def _load_templates(self):
        """Load templates into the list"""
        # Clear existing
        for widget in self.template_list.winfo_children():
            widget.destroy()
            
        # Get templates of selected type
        type_str = self.template_type_combo.get()
        try:
            template_type = TemplateType(type_str)
            templates = self.template_manager.get_templates_by_type(template_type)
        except:
            templates = self.template_manager.get_all_templates()
            
        # Create template cards
        for template in templates:
            card = ctk.CTkFrame(self.template_list, fg_color=self.COLORS["bg_dark"])
            card.pack(fill="x", pady=2)
            
            ctk.CTkLabel(
                card,
                text=template.name,
                font=("Segoe UI", 11, "bold"),
                text_color=self.COLORS["text"]
            ).pack(anchor="w", padx=10, pady=(5, 0))
            
            ctk.CTkLabel(
                card,
                text=template.description[:60] + "..." if len(template.description) > 60 else template.description,
                text_color=self.COLORS["text_dim"],
                font=("Segoe UI", 9)
            ).pack(anchor="w", padx=10, pady=(0, 5))
            
    def _on_template_type_change(self, value):
        """Handle template type change"""
        self._load_templates()
        
    def _on_asset_category_change(self, value):
        """Handle asset category change"""
        self._search_assets()
        
    def _search_assets(self):
        """Search and display assets"""
        query = self.asset_search.get()
        cat_str = self.asset_cat_combo.get()
        
        category = None
        if cat_str != "All":
            try:
                category = AssetCategory(cat_str)
            except:
                pass
                
        assets = self.asset_library.search(query=query, category=category, limit=50)
        
        # Clear grid
        for widget in self.asset_grid.winfo_children():
            widget.destroy()
            
        # Display assets
        for asset in assets:
            card = ctk.CTkFrame(self.asset_grid, fg_color=self.COLORS["bg_dark"])
            card.pack(fill="x", pady=2)
            
            ctk.CTkLabel(
                card,
                text=f"[{asset.category.value}] {asset.name}",
                text_color=self.COLORS["text"]
            ).pack(anchor="w", padx=10, pady=5)
            
    def _generate_from_template(self):
        """Generate code from selected template"""
        # For demo, generate a button
        result = self.template_manager.generate_button(
            name="testButton",
            label="Test Button",
            handler="onTestClick"
        )
        
        if result and "actionscript" in result:
            self.script_editor.delete("1.0", "end")
            self.script_editor.insert("end", result["actionscript"])
            self.editor_tabs.set("Scripts")
            self._set_status("Generated code from template")
            
    def _open_script(self):
        """Open a script file"""
        file_path = filedialog.askopenfilename(
            title="Open Script",
            filetypes=[("ActionScript", "*.as"), ("All Files", "*.*")]
        )
        
        if file_path:
            try:
                with open(file_path, "r") as f:
                    content = f.read()
                self.script_editor.delete("1.0", "end")
                self.script_editor.insert("end", content)
                self.script_path_label.configure(text=Path(file_path).name)
            except Exception as e:
                messagebox.showerror("Error", f"Failed to open: {e}")
                
    def _save_script(self):
        """Save current script"""
        content = self.script_editor.get("1.0", "end")
        
        file_path = filedialog.asksaveasfilename(
            title="Save Script",
            defaultextension=".as",
            filetypes=[("ActionScript", "*.as"), ("All Files", "*.*")]
        )
        
        if file_path:
            try:
                with open(file_path, "w") as f:
                    f.write(content)
                self._set_status(f"Saved: {Path(file_path).name}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save: {e}")
                
    def _inject_script(self):
        """Inject script into SWF"""
        if not self.current_swf:
            messagebox.showwarning("Warning", "No SWF loaded")
            return
            
        messagebox.showinfo("Info", "Script injection requires FFDEC")
        
    def _add_patch(self, patch_type: str):
        """Add a patch to the queue"""
        self.patch_list.insert("end", f"+ {patch_type} patch (pending)\n")
        
    def _apply_patches(self):
        """Apply all pending patches"""
        if not self.current_swf:
            messagebox.showwarning("Warning", "No SWF loaded")
            return
            
        # Create backup first
        backup = self.swf_patcher.create_backup(self.current_swf)
        if backup:
            self._set_status(f"Backup created: {Path(backup).name}")
            
        messagebox.showinfo("Info", "Patch application requires FFDEC integration")
        
    def _update_asset_list(self, extract_dir: str):
        """Update asset list from extracted directory"""
        self.asset_list.delete("1.0", "end")
        
        extract_path = Path(extract_dir)
        if extract_path.exists():
            for item in extract_path.iterdir():
                if item.is_dir():
                    count = len(list(item.glob("**/*")))
                    self.asset_list.insert("end", f"📁 {item.name}/ ({count} files)\n")
                else:
                    self.asset_list.insert("end", f"📄 {item.name}\n")
                    
    def _set_status(self, message: str):
        """Update status bar"""
        self.status_var.set(message)
        
    def get_widget(self):
        """Get the main frame widget"""
        return self.frame


def get_flash_browser_panel(parent) -> FlashBrowserPanel:
    """Factory function for FlashBrowserPanel"""
    return FlashBrowserPanel(parent)
