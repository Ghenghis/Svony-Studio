"""
Svony Studio - Theme Customization Dialog
Full theme editor with live preview and color pickers
"""
import customtkinter as ctk
import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox
from typing import Optional, Callable, Dict
from pathlib import Path

from src.core.theme_manager import (
    ThemeManager, Theme, ThemePreset, ColorScheme, 
    FontSettings, get_theme_manager, PRESET_THEMES
)


class ThemeDialog(ctk.CTkToplevel):
    """Theme customization dialog with live preview"""
    
    def __init__(self, parent, on_apply: Optional[Callable] = None):
        super().__init__(parent)
        
        self.theme_manager = get_theme_manager()
        self.on_apply = on_apply
        self.working_theme = self._copy_theme(self.theme_manager.current_theme)
        
        self.title("Theme Customization")
        self.geometry("900x650")
        self.transient(parent)
        self.grab_set()
        
        self._apply_base_theme()
        self._create_ui()
        self._load_current_values()
    
    def _apply_base_theme(self):
        """Apply base dark theme to dialog"""
        c = self.theme_manager.current_theme.colors
        self.configure(fg_color=c.bg_dark)
    
    def _copy_theme(self, theme: Theme) -> Theme:
        """Create a working copy of theme"""
        from dataclasses import asdict
        return Theme(
            name=theme.name,
            preset=theme.preset,
            colors=ColorScheme(**asdict(theme.colors)),
            fonts=FontSettings(**asdict(theme.fonts)),
        )
    
    def _create_ui(self):
        """Create the dialog UI"""
        c = self.theme_manager.current_theme.colors
        
        # Header
        header = ctk.CTkFrame(self, fg_color=c.bg_medium, height=50)
        header.pack(fill="x", padx=10, pady=10)
        header.pack_propagate(False)
        
        ctk.CTkLabel(header, text="⬢ THEME CUSTOMIZATION",
                     font=ctk.CTkFont(size=18, weight="bold"),
                     text_color=c.accent_primary).pack(side="left", padx=15, pady=10)
        
        # Preset selector
        ctk.CTkLabel(header, text="Preset:", text_color=c.text_secondary).pack(side="left", padx=(30, 5))
        self.preset_var = ctk.StringVar(value=self.theme_manager.current_theme.name)
        self.preset_menu = ctk.CTkOptionMenu(
            header, values=self.theme_manager.get_all_names(),
            variable=self.preset_var, command=self._on_preset_change,
            fg_color=c.bg_light, width=150
        )
        self.preset_menu.pack(side="left", padx=5)
        
        # Main content - tabs
        self.tabview = ctk.CTkTabview(self, fg_color=c.bg_medium)
        self.tabview.pack(fill="both", expand=True, padx=10, pady=5)
        
        self.tabview.add("Colors")
        self.tabview.add("Buttons")
        self.tabview.add("Fonts")
        self.tabview.add("Preview")
        
        self._create_colors_tab()
        self._create_buttons_tab()
        self._create_fonts_tab()
        self._create_preview_tab()
        
        # Bottom buttons
        btn_frame = ctk.CTkFrame(self, fg_color=c.bg_dark)
        btn_frame.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkButton(btn_frame, text="Apply", fg_color=c.accent_primary,
                      text_color="black", command=self._apply).pack(side="right", padx=5)
        ctk.CTkButton(btn_frame, text="Save Theme", fg_color=c.bg_light,
                      command=self._save_theme).pack(side="right", padx=5)
        ctk.CTkButton(btn_frame, text="Export", fg_color=c.bg_light,
                      command=self._export).pack(side="right", padx=5)
        ctk.CTkButton(btn_frame, text="Import", fg_color=c.bg_light,
                      command=self._import).pack(side="right", padx=5)
        ctk.CTkButton(btn_frame, text="Reset", fg_color=c.bg_light,
                      command=self._reset).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="Cancel", fg_color=c.bg_light,
                      command=self.destroy).pack(side="left", padx=5)
    
    def _create_colors_tab(self):
        """Create colors customization tab"""
        tab = self.tabview.tab("Colors")
        c = self.theme_manager.current_theme.colors
        
        # Scrollable frame
        scroll = ctk.CTkScrollableFrame(tab, fg_color=c.bg_light)
        scroll.pack(fill="both", expand=True, padx=5, pady=5)
        
        self.color_entries = {}
        
        # Background colors
        self._add_color_section(scroll, "Background Colors", [
            ("bg_darkest", "Darkest Background"),
            ("bg_dark", "Dark Background"),
            ("bg_medium", "Medium Background"),
            ("bg_light", "Light Background"),
            ("bg_lighter", "Lighter Background"),
        ])
        
        # Accent colors
        self._add_color_section(scroll, "Accent Colors", [
            ("accent_primary", "Primary Accent (main color)"),
            ("accent_secondary", "Secondary Accent"),
            ("accent_tertiary", "Tertiary Accent"),
        ])
        
        # Text colors
        self._add_color_section(scroll, "Text Colors", [
            ("text_primary", "Primary Text"),
            ("text_secondary", "Secondary Text"),
            ("text_muted", "Muted Text"),
            ("text_highlight", "Highlighted Text"),
        ])
        
        # Semantic colors
        self._add_color_section(scroll, "Semantic Colors", [
            ("success", "Success"),
            ("warning", "Warning"),
            ("error", "Error"),
            ("info", "Info"),
        ])
        
        # Panel colors
        self._add_color_section(scroll, "Panel Colors", [
            ("panel_header", "Panel Header"),
            ("panel_border", "Panel Border"),
        ])
    
    def _create_buttons_tab(self):
        """Create button customization tab"""
        tab = self.tabview.tab("Buttons")
        c = self.theme_manager.current_theme.colors
        
        scroll = ctk.CTkScrollableFrame(tab, fg_color=c.bg_light)
        scroll.pack(fill="both", expand=True, padx=5, pady=5)
        
        self._add_color_section(scroll, "Primary Button", [
            ("button_primary_bg", "Background"),
            ("button_primary_fg", "Text Color"),
        ])
        
        self._add_color_section(scroll, "Secondary Button", [
            ("button_secondary_bg", "Background"),
            ("button_secondary_fg", "Text Color"),
        ])
        
        self._add_color_section(scroll, "Danger Button", [
            ("button_danger_bg", "Background"),
            ("button_danger_fg", "Text Color"),
        ])
        
        self._add_color_section(scroll, "Hover", [
            ("button_hover", "Hover Color"),
        ])
        
        # Table/List colors
        self._add_color_section(scroll, "Table/List", [
            ("table_header_bg", "Header Background"),
            ("table_row_bg", "Row Background"),
            ("table_row_alt_bg", "Alternate Row"),
            ("table_selected_bg", "Selected Background"),
            ("table_selected_fg", "Selected Text"),
        ])
        
        # Status colors
        self._add_color_section(scroll, "Status Indicators", [
            ("status_online", "Online"),
            ("status_offline", "Offline"),
            ("status_running", "Running"),
            ("status_stopped", "Stopped"),
            ("status_scripting", "Scripting"),
        ])
    
    def _create_fonts_tab(self):
        """Create font customization tab"""
        tab = self.tabview.tab("Fonts")
        c = self.theme_manager.current_theme.colors
        
        scroll = ctk.CTkScrollableFrame(tab, fg_color=c.bg_light)
        scroll.pack(fill="both", expand=True, padx=5, pady=5)
        
        self.font_entries = {}
        
        # Font families
        family_frame = ctk.CTkFrame(scroll, fg_color=c.bg_medium)
        family_frame.pack(fill="x", padx=5, pady=5)
        
        ctk.CTkLabel(family_frame, text="Font Families", 
                     font=ctk.CTkFont(weight="bold"),
                     text_color=c.accent_primary).pack(anchor="w", padx=10, pady=5)
        
        fonts = ["Segoe UI", "Arial", "Helvetica", "Consolas", "Courier New", "Verdana", "Tahoma"]
        
        for key, label in [("family_primary", "Primary"), ("family_mono", "Monospace"), ("family_header", "Headers")]:
            row = ctk.CTkFrame(family_frame, fg_color=c.bg_medium)
            row.pack(fill="x", padx=10, pady=3)
            ctk.CTkLabel(row, text=f"{label}:", width=100, text_color=c.text_secondary).pack(side="left")
            var = ctk.StringVar(value=getattr(self.working_theme.fonts, key))
            menu = ctk.CTkOptionMenu(row, values=fonts, variable=var, fg_color=c.bg_light, width=150)
            menu.pack(side="left", padx=5)
            self.font_entries[key] = var
        
        # Font sizes
        size_frame = ctk.CTkFrame(scroll, fg_color=c.bg_medium)
        size_frame.pack(fill="x", padx=5, pady=5)
        
        ctk.CTkLabel(size_frame, text="Font Sizes",
                     font=ctk.CTkFont(weight="bold"),
                     text_color=c.accent_primary).pack(anchor="w", padx=10, pady=5)
        
        for key, label in [
            ("size_tiny", "Tiny"), ("size_small", "Small"), ("size_normal", "Normal"),
            ("size_medium", "Medium"), ("size_large", "Large"), ("size_xlarge", "X-Large"),
            ("size_header", "Header"), ("size_title", "Title"), ("size_banner", "Banner")
        ]:
            row = ctk.CTkFrame(size_frame, fg_color=c.bg_medium)
            row.pack(fill="x", padx=10, pady=3)
            ctk.CTkLabel(row, text=f"{label}:", width=100, text_color=c.text_secondary).pack(side="left")
            
            current = getattr(self.working_theme.fonts, key)
            var = ctk.IntVar(value=current)
            
            slider = ctk.CTkSlider(row, from_=8, to=32, variable=var, width=150,
                                   fg_color=c.bg_light, progress_color=c.accent_primary)
            slider.pack(side="left", padx=5)
            
            size_label = ctk.CTkLabel(row, text=str(current), width=30, text_color=c.text_primary)
            size_label.pack(side="left")
            
            var.trace_add("write", lambda *args, l=size_label, v=var: l.configure(text=str(v.get())))
            self.font_entries[key] = var
    
    def _create_preview_tab(self):
        """Create live preview tab"""
        tab = self.tabview.tab("Preview")
        c = self.working_theme.colors
        
        self.preview_frame = ctk.CTkFrame(tab, fg_color=c.bg_dark)
        self.preview_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        self._update_preview()
    
    def _update_preview(self):
        """Update the preview with current theme settings"""
        # Clear existing
        for widget in self.preview_frame.winfo_children():
            widget.destroy()
        
        c = self.working_theme.colors
        
        # Header preview
        header = ctk.CTkFrame(self.preview_frame, fg_color=c.bg_medium)
        header.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkLabel(header, text="⬢ PREVIEW HEADER",
                     font=ctk.CTkFont(size=16, weight="bold"),
                     text_color=c.accent_primary).pack(side="left", padx=10, pady=10)
        
        # Buttons preview
        btn_frame = ctk.CTkFrame(self.preview_frame, fg_color=c.bg_light)
        btn_frame.pack(fill="x", padx=10, pady=5)
        
        ctk.CTkButton(btn_frame, text="Primary", fg_color=c.button_primary_bg,
                      text_color=c.button_primary_fg).pack(side="left", padx=10, pady=10)
        ctk.CTkButton(btn_frame, text="Secondary", fg_color=c.button_secondary_bg,
                      text_color=c.button_secondary_fg).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="Danger", fg_color=c.button_danger_bg,
                      text_color=c.button_danger_fg).pack(side="left", padx=5)
        
        # Panel preview
        panel = ctk.CTkFrame(self.preview_frame, fg_color=c.bg_medium, 
                             border_color=c.panel_border, border_width=1)
        panel.pack(fill="x", padx=10, pady=5)
        
        ctk.CTkLabel(panel, text="Panel with border",
                     text_color=c.text_primary).pack(padx=10, pady=10)
        
        # Status preview
        status_frame = ctk.CTkFrame(self.preview_frame, fg_color=c.bg_light)
        status_frame.pack(fill="x", padx=10, pady=5)
        
        for status, color_key in [("Online", "status_online"), ("Running", "status_running"), 
                                   ("Scripting", "status_scripting"), ("Stopped", "status_stopped")]:
            color = getattr(c, color_key)
            ctk.CTkLabel(status_frame, text=f"● {status}", text_color=color).pack(side="left", padx=10, pady=5)
        
        # Text preview
        text_frame = ctk.CTkFrame(self.preview_frame, fg_color=c.bg_medium)
        text_frame.pack(fill="x", padx=10, pady=5)
        
        ctk.CTkLabel(text_frame, text="Primary Text", text_color=c.text_primary).pack(anchor="w", padx=10)
        ctk.CTkLabel(text_frame, text="Secondary Text", text_color=c.text_secondary).pack(anchor="w", padx=10)
        ctk.CTkLabel(text_frame, text="Muted Text", text_color=c.text_muted).pack(anchor="w", padx=10, pady=(0, 5))
        
        # Semantic colors
        semantic_frame = ctk.CTkFrame(self.preview_frame, fg_color=c.bg_light)
        semantic_frame.pack(fill="x", padx=10, pady=5)
        
        ctk.CTkLabel(semantic_frame, text="✓ Success message", text_color=c.success).pack(side="left", padx=10, pady=5)
        ctk.CTkLabel(semantic_frame, text="⚠ Warning message", text_color=c.warning).pack(side="left", padx=10)
        ctk.CTkLabel(semantic_frame, text="✗ Error message", text_color=c.error).pack(side="left", padx=10)
    
    def _add_color_section(self, parent, title: str, colors: list):
        """Add a section of color pickers"""
        c = self.theme_manager.current_theme.colors
        
        frame = ctk.CTkFrame(parent, fg_color=c.bg_medium)
        frame.pack(fill="x", padx=5, pady=5)
        
        ctk.CTkLabel(frame, text=title, font=ctk.CTkFont(weight="bold"),
                     text_color=c.accent_primary).pack(anchor="w", padx=10, pady=5)
        
        for key, label in colors:
            row = ctk.CTkFrame(frame, fg_color=c.bg_medium)
            row.pack(fill="x", padx=10, pady=2)
            
            ctk.CTkLabel(row, text=label, width=180, text_color=c.text_secondary).pack(side="left")
            
            current_color = getattr(self.working_theme.colors, key, "#ffffff")
            
            # Color preview button
            color_btn = ctk.CTkButton(row, text="", width=40, height=24, fg_color=current_color,
                                       hover_color=current_color,
                                       command=lambda k=key, b=None: self._pick_color(k))
            color_btn.pack(side="left", padx=5)
            
            # Hex entry
            entry = ctk.CTkEntry(row, width=80, fg_color=c.bg_light)
            entry.insert(0, current_color)
            entry.pack(side="left", padx=5)
            entry.bind("<Return>", lambda e, k=key, ent=entry: self._on_color_entry(k, ent))
            
            self.color_entries[key] = (color_btn, entry)
    
    def _pick_color(self, key: str):
        """Open color picker for a key"""
        current = getattr(self.working_theme.colors, key, "#ffffff")
        color = colorchooser.askcolor(color=current, title=f"Choose {key}")
        
        if color[1]:
            self._set_color(key, color[1])
    
    def _on_color_entry(self, key: str, entry):
        """Handle color entry change"""
        value = entry.get().strip()
        if value.startswith("#") and len(value) == 7:
            self._set_color(key, value)
    
    def _set_color(self, key: str, value: str):
        """Set a color value"""
        setattr(self.working_theme.colors, key, value)
        
        if key in self.color_entries:
            btn, entry = self.color_entries[key]
            btn.configure(fg_color=value, hover_color=value)
            entry.delete(0, tk.END)
            entry.insert(0, value)
        
        self._update_preview()
    
    def _on_preset_change(self, name: str):
        """Handle preset selection change"""
        for preset, theme in PRESET_THEMES.items():
            if theme.name == name:
                self.working_theme = self._copy_theme(theme)
                self._load_current_values()
                self._update_preview()
                return
    
    def _load_current_values(self):
        """Load current theme values into UI"""
        for key, widgets in self.color_entries.items():
            if isinstance(widgets, tuple):
                btn, entry = widgets
                value = getattr(self.working_theme.colors, key, "#ffffff")
                btn.configure(fg_color=value, hover_color=value)
                entry.delete(0, tk.END)
                entry.insert(0, value)
    
    def _apply(self):
        """Apply the theme"""
        # Update theme manager
        self.theme_manager.current_theme = self.working_theme
        
        if self.on_apply:
            self.on_apply(self.working_theme)
        
        self.destroy()
    
    def _save_theme(self):
        """Save current theme"""
        name = ctk.CTkInputDialog(text="Theme name:", title="Save Theme").get_input()
        if name:
            self.working_theme.name = name
            self.working_theme.preset = ThemePreset.CUSTOM
            self.theme_manager.custom_themes[name] = self.working_theme
            self.theme_manager.save_theme(self.working_theme)
            messagebox.showinfo("Saved", f"Theme '{name}' saved successfully")
    
    def _export(self):
        """Export theme to file"""
        path = filedialog.asksaveasfilename(
            title="Export Theme",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json")]
        )
        if path:
            self.theme_manager.export_theme(path, self.working_theme)
            messagebox.showinfo("Exported", f"Theme exported to {path}")
    
    def _import(self):
        """Import theme from file"""
        path = filedialog.askopenfilename(
            title="Import Theme",
            filetypes=[("JSON files", "*.json")]
        )
        if path:
            try:
                theme = self.theme_manager.import_theme(path)
                self.working_theme = self._copy_theme(theme)
                self._load_current_values()
                self._update_preview()
                messagebox.showinfo("Imported", f"Theme '{theme.name}' imported")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to import: {e}")
    
    def _reset(self):
        """Reset to current theme manager theme"""
        self.working_theme = self._copy_theme(self.theme_manager.current_theme)
        self._load_current_values()
        self._update_preview()
