"""
Svony Studio - Settings Dialog
Application settings and configuration
"""
import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog
from typing import Optional
from pathlib import Path


class SettingsDialog(ctk.CTkToplevel):
    """Settings configuration dialog"""
    
    COLORS = {
        "bg_dark": "#0a0a0a",
        "bg_medium": "#1a1a1a",
        "bg_light": "#2a2a2a",
        "accent_green": "#00ff00",
        "text_primary": "#e0e0e0",
        "text_secondary": "#808080",
    }
    
    def __init__(self, parent, config, path_manager=None):
        super().__init__(parent)
        
        self.config = config
        self.path_manager = path_manager
        
        self.title("Settings")
        self.geometry("550x450")
        self.configure(fg_color=self.COLORS["bg_dark"])
        self.transient(parent)
        self.grab_set()
        
        self._create_ui()
    
    def _create_ui(self):
        """Create settings UI"""
        # Header
        ctk.CTkLabel(self, text="⬢ SETTINGS", 
                     font=ctk.CTkFont(size=20, weight="bold"),
                     text_color=self.COLORS["accent_green"]).pack(pady=15)
        
        # Tabs
        self.tabview = ctk.CTkTabview(self, fg_color=self.COLORS["bg_medium"])
        self.tabview.pack(fill="both", expand=True, padx=15, pady=10)
        
        self.tabview.add("General")
        self.tabview.add("Tools")
        self.tabview.add("Paths")
        
        self._create_general_tab()
        self._create_tools_tab()
        self._create_paths_tab()
        
        # Buttons
        btn_frame = ctk.CTkFrame(self, fg_color=self.COLORS["bg_dark"])
        btn_frame.pack(fill="x", padx=15, pady=10)
        
        ctk.CTkButton(btn_frame, text="Save", fg_color=self.COLORS["accent_green"],
                      text_color="black", command=self._save).pack(side="right", padx=5)
        ctk.CTkButton(btn_frame, text="Cancel", fg_color=self.COLORS["bg_light"],
                      command=self.destroy).pack(side="right", padx=5)
    
    def _create_general_tab(self):
        """Create general settings tab"""
        tab = self.tabview.tab("General")
        
        # Theme
        ctk.CTkLabel(tab, text="Theme:", text_color=self.COLORS["text_secondary"]).pack(anchor="w", padx=10, pady=(10,0))
        self.theme_var = ctk.StringVar(value=self.config.get("theme", "borg"))
        ctk.CTkOptionMenu(tab, values=["borg", "dark", "light"], variable=self.theme_var,
                          fg_color=self.COLORS["bg_light"]).pack(anchor="w", padx=10, pady=5)
        
        # Auto-save
        self.autosave_var = ctk.BooleanVar(value=self.config.get("autosave", True))
        ctk.CTkCheckBox(tab, text="Auto-save projects", variable=self.autosave_var,
                        fg_color=self.COLORS["accent_green"]).pack(anchor="w", padx=10, pady=10)
        
        # Show line numbers
        self.linenums_var = ctk.BooleanVar(value=self.config.get("show_line_numbers", True))
        ctk.CTkCheckBox(tab, text="Show line numbers in editor", variable=self.linenums_var,
                        fg_color=self.COLORS["accent_green"]).pack(anchor="w", padx=10, pady=5)
    
    def _create_tools_tab(self):
        """Create tools settings tab"""
        tab = self.tabview.tab("Tools")
        
        # FFDec path
        ctk.CTkLabel(tab, text="FFDec Path:", text_color=self.COLORS["text_secondary"]).pack(anchor="w", padx=10, pady=(10,0))
        ffdec_frame = ctk.CTkFrame(tab, fg_color=self.COLORS["bg_light"])
        ffdec_frame.pack(fill="x", padx=10, pady=5)
        
        self.ffdec_entry = ctk.CTkEntry(ffdec_frame, fg_color=self.COLORS["bg_medium"], width=350)
        self.ffdec_entry.insert(0, self.config.get("ffdec_path", ""))
        self.ffdec_entry.pack(side="left", padx=5, pady=5)
        ctk.CTkButton(ffdec_frame, text="Browse", width=70, fg_color=self.COLORS["bg_medium"],
                      command=lambda: self._browse_file(self.ffdec_entry, [("Executable", "*.exe *.jar")])).pack(side="left")
        
        # Ruffle path
        ctk.CTkLabel(tab, text="Ruffle Path:", text_color=self.COLORS["text_secondary"]).pack(anchor="w", padx=10, pady=(10,0))
        ruffle_frame = ctk.CTkFrame(tab, fg_color=self.COLORS["bg_light"])
        ruffle_frame.pack(fill="x", padx=10, pady=5)
        
        self.ruffle_entry = ctk.CTkEntry(ruffle_frame, fg_color=self.COLORS["bg_medium"], width=350)
        self.ruffle_entry.insert(0, self.config.get("ruffle_path", ""))
        self.ruffle_entry.pack(side="left", padx=5, pady=5)
        ctk.CTkButton(ruffle_frame, text="Browse", width=70, fg_color=self.COLORS["bg_medium"],
                      command=lambda: self._browse_file(self.ruffle_entry, [("Executable", "*.exe")])).pack(side="left")
        
        # Java path
        ctk.CTkLabel(tab, text="Java Path (optional):", text_color=self.COLORS["text_secondary"]).pack(anchor="w", padx=10, pady=(10,0))
        java_frame = ctk.CTkFrame(tab, fg_color=self.COLORS["bg_light"])
        java_frame.pack(fill="x", padx=10, pady=5)
        
        self.java_entry = ctk.CTkEntry(java_frame, fg_color=self.COLORS["bg_medium"], width=350)
        self.java_entry.insert(0, self.config.get("java_path", ""))
        self.java_entry.pack(side="left", padx=5, pady=5)
        ctk.CTkButton(java_frame, text="Browse", width=70, fg_color=self.COLORS["bg_medium"],
                      command=lambda: self._browse_file(self.java_entry, [("Executable", "*.exe")])).pack(side="left")
    
    def _create_paths_tab(self):
        """Create paths settings tab"""
        tab = self.tabview.tab("Paths")
        
        if self.path_manager:
            pm = self.path_manager
            
            # Drive letter
            ctk.CTkLabel(tab, text="Bot Drive Letter:", text_color=self.COLORS["text_secondary"]).pack(anchor="w", padx=10, pady=(10,0))
            self.drive_var = ctk.StringVar(value=pm.config.drive_letter)
            ctk.CTkOptionMenu(tab, values=["C", "D", "E", "F", "G", "H"], variable=self.drive_var,
                              fg_color=self.COLORS["bg_light"]).pack(anchor="w", padx=10, pady=5)
            
            # Folder name
            ctk.CTkLabel(tab, text="Bot Folder Name:", text_color=self.COLORS["text_secondary"]).pack(anchor="w", padx=10, pady=(10,0))
            self.folder_entry = ctk.CTkEntry(tab, fg_color=self.COLORS["bg_light"], width=200)
            self.folder_entry.insert(0, pm.config.folder_name)
            self.folder_entry.pack(anchor="w", padx=10, pady=5)
            
            # Preview
            ctk.CTkLabel(tab, text="Path Preview:", text_color=self.COLORS["text_secondary"]).pack(anchor="w", padx=10, pady=(15,0))
            self.preview_label = ctk.CTkLabel(tab, text=str(pm.config.bot_path),
                                               text_color=self.COLORS["accent_green"])
            self.preview_label.pack(anchor="w", padx=10, pady=5)
        else:
            ctk.CTkLabel(tab, text="Path manager not available",
                        text_color=self.COLORS["text_secondary"]).pack(pady=20)
    
    def _browse_file(self, entry, filetypes):
        """Browse for a file"""
        filepath = filedialog.askopenfilename(filetypes=filetypes)
        if filepath:
            entry.delete(0, tk.END)
            entry.insert(0, filepath)
    
    def _save(self):
        """Save settings"""
        # General
        self.config.set("theme", self.theme_var.get())
        self.config.set("autosave", self.autosave_var.get())
        self.config.set("show_line_numbers", self.linenums_var.get())
        
        # Tools
        self.config.set("ffdec_path", self.ffdec_entry.get())
        self.config.set("ruffle_path", self.ruffle_entry.get())
        self.config.set("java_path", self.java_entry.get())
        
        # Paths
        if self.path_manager:
            self.path_manager.set_drive(self.drive_var.get())
            self.path_manager.set_folder(self.folder_entry.get())
        
        self.config.save()
        self.destroy()
