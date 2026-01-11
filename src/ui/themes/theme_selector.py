"""
Svony Studio - Theme Selector Widget
Dropdown widget for selecting UI themes
"""
import tkinter as tk
from tkinter import ttk
from typing import Callable, Optional

from .theme_manager import ThemeManager, Theme


class ThemeSelector(ttk.Frame):
    """
    Theme selector dropdown widget.
    Allows users to switch between available themes.
    """
    
    def __init__(self, parent, theme_manager: ThemeManager,
                 on_change: Optional[Callable[[Theme], None]] = None):
        super().__init__(parent)
        
        self.theme_manager = theme_manager
        self.on_change = on_change
        
        self._create_widgets()
    
    def _create_widgets(self):
        """Create selector widgets"""
        # Label
        self.label = ttk.Label(self, text="Theme:")
        self.label.pack(side=tk.LEFT, padx=(0, 5))
        
        # Dropdown
        self.theme_var = tk.StringVar(value=self.theme_manager.current_theme.display_name)
        
        display_names = list(self.theme_manager.get_theme_display_names().values())
        self.dropdown = ttk.Combobox(
            self,
            textvariable=self.theme_var,
            values=display_names,
            state="readonly",
            width=15
        )
        self.dropdown.pack(side=tk.LEFT)
        self.dropdown.bind("<<ComboboxSelected>>", self._on_selection)
    
    def _on_selection(self, event=None):
        """Handle theme selection"""
        display_name = self.theme_var.get()
        
        # Find theme name from display name
        for name, theme in self.theme_manager.themes.items():
            if theme.display_name == display_name:
                self.theme_manager.set_theme(name)
                if self.on_change:
                    self.on_change(theme)
                break
    
    def refresh(self):
        """Refresh dropdown values"""
        display_names = list(self.theme_manager.get_theme_display_names().values())
        self.dropdown['values'] = display_names
        self.theme_var.set(self.theme_manager.current_theme.display_name)


class ThemePreview(ttk.Frame):
    """
    Theme preview panel showing color swatches.
    """
    
    def __init__(self, parent, theme: Theme):
        super().__init__(parent)
        self.theme = theme
        self._create_preview()
    
    def _create_preview(self):
        """Create color preview swatches"""
        colors = [
            ("Primary BG", self.theme.bg_primary),
            ("Secondary BG", self.theme.bg_secondary),
            ("Primary Text", self.theme.fg_primary),
            ("Accent", self.theme.accent_primary),
            ("Success", self.theme.success),
            ("Error", self.theme.error),
        ]
        
        for i, (label, color) in enumerate(colors):
            frame = ttk.Frame(self)
            frame.grid(row=i // 3, column=i % 3, padx=2, pady=2)
            
            swatch = tk.Canvas(frame, width=30, height=20, highlightthickness=1)
            swatch.create_rectangle(0, 0, 30, 20, fill=color, outline=color)
            swatch.pack(side=tk.LEFT)
            
            ttk.Label(frame, text=label, font=("", 8)).pack(side=tk.LEFT, padx=2)
    
    def set_theme(self, theme: Theme):
        """Update preview with new theme"""
        self.theme = theme
        for widget in self.winfo_children():
            widget.destroy()
        self._create_preview()


class ThemeSettingsDialog(tk.Toplevel):
    """
    Theme settings dialog with preview and selection.
    """
    
    def __init__(self, parent, theme_manager: ThemeManager,
                 on_apply: Optional[Callable[[Theme], None]] = None):
        super().__init__(parent)
        
        self.theme_manager = theme_manager
        self.on_apply = on_apply
        self.selected_theme = theme_manager.current_theme_name
        
        self.title("Theme Settings")
        self.geometry("400x300")
        self.resizable(False, False)
        
        # Make modal
        self.transient(parent)
        self.grab_set()
        
        self._create_widgets()
        self._center_window()
    
    def _create_widgets(self):
        """Create dialog widgets"""
        main_frame = ttk.Frame(self, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Theme list
        list_frame = ttk.LabelFrame(main_frame, text="Available Themes", padding=5)
        list_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        self.theme_listbox = tk.Listbox(list_frame, height=6)
        self.theme_listbox.pack(fill=tk.BOTH, expand=True)
        
        for name, theme in self.theme_manager.themes.items():
            self.theme_listbox.insert(tk.END, f"{theme.display_name}")
        
        # Select current theme
        names = list(self.theme_manager.themes.keys())
        if self.selected_theme in names:
            self.theme_listbox.selection_set(names.index(self.selected_theme))
        
        self.theme_listbox.bind("<<ListboxSelect>>", self._on_select)
        
        # Preview
        preview_frame = ttk.LabelFrame(main_frame, text="Preview", padding=5)
        preview_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.preview = ThemePreview(preview_frame, self.theme_manager.current_theme)
        self.preview.pack()
        
        # Buttons
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill=tk.X)
        
        ttk.Button(btn_frame, text="Apply", command=self._apply).pack(side=tk.RIGHT, padx=5)
        ttk.Button(btn_frame, text="Cancel", command=self.destroy).pack(side=tk.RIGHT)
    
    def _on_select(self, event=None):
        """Handle theme selection in list"""
        selection = self.theme_listbox.curselection()
        if selection:
            names = list(self.theme_manager.themes.keys())
            self.selected_theme = names[selection[0]]
            theme = self.theme_manager.themes[self.selected_theme]
            self.preview.set_theme(theme)
    
    def _apply(self):
        """Apply selected theme"""
        self.theme_manager.set_theme(self.selected_theme)
        if self.on_apply:
            self.on_apply(self.theme_manager.current_theme)
        self.destroy()
    
    def _center_window(self):
        """Center dialog on parent"""
        self.update_idletasks()
        x = self.master.winfo_x() + (self.master.winfo_width() - self.winfo_width()) // 2
        y = self.master.winfo_y() + (self.master.winfo_height() - self.winfo_height()) // 2
        self.geometry(f"+{x}+{y}")
