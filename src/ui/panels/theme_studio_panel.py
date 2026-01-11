"""
Svony Studio - Theme Studio Panel
Settings UI for theme customization with safe UX.

Tabs:
- Themes: Theme list, duplicate/edit/delete, live preview
- Fonts: UI/Mono font selection, size scale
- Import/Export: Theme JSON import/export
- Preview: Mini preview panel with contrast warnings
"""
import customtkinter as ctk
from tkinter import ttk, colorchooser, filedialog, messagebox
import tkinter as tk
from typing import Dict, List, Optional, Callable, Any
import json

from src.theme import (
    THEME_TOKENS,
    TOKEN_GROUPS,
    get_theme_manager,
    ThemeManager,
    check_contrast_warnings,
    validate_theme,
)


class ColorSwatchButton(ctk.CTkButton):
    """A button that displays a color swatch and opens a color picker."""
    
    def __init__(self, master, token: str, initial_color: str, 
                 on_change: Callable[[str, str], None], **kwargs):
        self.token = token
        self.current_color = initial_color
        self.on_change = on_change
        
        super().__init__(
            master,
            text="",
            width=32,
            height=32,
            fg_color=initial_color,
            hover_color=initial_color,
            border_width=1,
            border_color="#3a3a3a",
            command=self._pick_color,
            **kwargs
        )
    
    def _pick_color(self):
        color = colorchooser.askcolor(
            color=self.current_color,
            title=f"Choose color for {self.token}"
        )
        if color[1]:
            self.set_color(color[1])
            self.on_change(self.token, color[1])
    
    def set_color(self, color: str):
        self.current_color = color
        self.configure(fg_color=color, hover_color=color)
    
    def reset(self, default_color: str):
        self.set_color(default_color)
        self.on_change(self.token, default_color)


class TokenEditor(ctk.CTkFrame):
    """Editor row for a single theme token."""
    
    def __init__(self, master, token: str, value: str, default_value: str,
                 on_change: Callable[[str, str], None], **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        
        self.token = token
        self.default_value = default_value
        self.on_change = on_change
        
        # Token label
        label_text = token.split(".")[-1].replace("_", " ").title()
        self.label = ctk.CTkLabel(self, text=label_text, width=120, anchor="w")
        self.label.pack(side="left", padx=(0, 10))
        
        # Color swatch
        self.swatch = ColorSwatchButton(self, token, value, self._on_color_change)
        self.swatch.pack(side="left", padx=(0, 10))
        
        # Hex input
        self.hex_var = tk.StringVar(value=value)
        self.hex_entry = ctk.CTkEntry(
            self, 
            textvariable=self.hex_var, 
            width=100,
            placeholder_text="#000000"
        )
        self.hex_entry.pack(side="left", padx=(0, 10))
        self.hex_entry.bind("<Return>", self._on_hex_change)
        self.hex_entry.bind("<FocusOut>", self._on_hex_change)
        
        # Reset button
        self.reset_btn = ctk.CTkButton(
            self,
            text="↺",
            width=28,
            height=28,
            command=self._reset_to_default
        )
        self.reset_btn.pack(side="left")
    
    def _on_color_change(self, token: str, color: str):
        self.hex_var.set(color)
        self.on_change(token, color)
    
    def _on_hex_change(self, event=None):
        value = self.hex_var.get().strip()
        if value and (value.startswith("#") or len(value) == 6):
            if not value.startswith("#"):
                value = "#" + value
            self.swatch.set_color(value)
            self.on_change(self.token, value)
    
    def _reset_to_default(self):
        self.swatch.reset(self.default_value)
        self.hex_var.set(self.default_value)
    
    def set_value(self, value: str):
        self.hex_var.set(value)
        self.swatch.set_color(value)


class FontSelector(ctk.CTkFrame):
    """Font selection widget."""
    
    COMMON_UI_FONTS = [
        "Segoe UI",
        "Inter",
        "Roboto", 
        "Open Sans",
        "Helvetica Neue",
        "Arial",
        "SF Pro Display",
        "-apple-system",
    ]
    
    COMMON_MONO_FONTS = [
        "JetBrains Mono",
        "Fira Code",
        "Consolas",
        "Monaco",
        "Source Code Pro",
        "Cascadia Code",
        "IBM Plex Mono",
        "Menlo",
    ]
    
    def __init__(self, master, label: str, initial_value: str,
                 font_list: List[str], on_change: Callable[[str], None], **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        
        self.on_change = on_change
        
        # Label
        self.label = ctk.CTkLabel(self, text=label, width=120, anchor="w")
        self.label.pack(side="left", padx=(0, 10))
        
        # Font dropdown
        self.font_var = tk.StringVar(value=initial_value.split(",")[0].strip())
        self.dropdown = ctk.CTkComboBox(
            self,
            values=font_list,
            variable=self.font_var,
            width=200,
            command=self._on_font_change
        )
        self.dropdown.pack(side="left")
    
    def _on_font_change(self, value: str):
        self.on_change(value)
    
    def get_value(self) -> str:
        return self.font_var.get()


class ThemePreviewPanel(ctk.CTkFrame):
    """Mini preview panel showing theme appearance."""
    
    def __init__(self, master, tokens: Dict[str, Any], **kwargs):
        super().__init__(master, **kwargs)
        self.tokens = tokens
        self._build_preview()
    
    def _build_preview(self):
        # Clear existing
        for widget in self.winfo_children():
            widget.destroy()
        
        t = self.tokens
        
        # Configure frame background
        self.configure(fg_color=t.get("app.bg", "#0a0a0a"))
        
        # Toolbar preview
        toolbar = ctk.CTkFrame(self, fg_color=t.get("toolbar.bg", "#0f0f0f"), height=30)
        toolbar.pack(fill="x", padx=5, pady=5)
        ctk.CTkLabel(
            toolbar, 
            text="● ● ●  Toolbar Preview",
            text_color=t.get("toolbar.icon", "#808080")
        ).pack(side="left", padx=10, pady=5)
        
        # Panel preview
        panel = ctk.CTkFrame(self, fg_color=t.get("panel.bg", "#121212"))
        panel.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Text samples
        ctk.CTkLabel(
            panel,
            text="Primary Text",
            text_color=t.get("text.primary", "#e0e0e0"),
            fg_color="transparent"
        ).pack(anchor="w", padx=10, pady=2)
        
        ctk.CTkLabel(
            panel,
            text="Secondary Text",
            text_color=t.get("text.secondary", "#a0a0a0"),
            fg_color="transparent"
        ).pack(anchor="w", padx=10, pady=2)
        
        ctk.CTkLabel(
            panel,
            text="Accent Text",
            text_color=t.get("text.accent", "#00ff88"),
            fg_color="transparent"
        ).pack(anchor="w", padx=10, pady=2)
        
        # Button preview
        btn_frame = ctk.CTkFrame(panel, fg_color="transparent")
        btn_frame.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkButton(
            btn_frame,
            text="Button",
            fg_color=t.get("button.bg", "#1a1a1a"),
            hover_color=t.get("button.bgHover", "#252525"),
            text_color=t.get("button.text", "#e0e0e0"),
            border_color=t.get("button.border", "#3a3a3a"),
            border_width=1,
            width=80
        ).pack(side="left", padx=5)
        
        ctk.CTkButton(
            btn_frame,
            text="Accent",
            fg_color=t.get("accent.primary", "#00ff88"),
            hover_color=t.get("accent.secondary", "#00cc6a"),
            text_color=t.get("text.inverted", "#0a0a0a"),
            width=80
        ).pack(side="left", padx=5)
        
        # Input preview
        ctk.CTkEntry(
            panel,
            placeholder_text="Input field...",
            fg_color=t.get("input.bg", "#0d0d0d"),
            border_color=t.get("input.border", "#2a2a2a"),
            text_color=t.get("text.primary", "#e0e0e0"),
            width=200
        ).pack(padx=10, pady=5)
        
        # Status colors
        status_frame = ctk.CTkFrame(panel, fg_color="transparent")
        status_frame.pack(fill="x", padx=10, pady=5)
        
        for status, label in [("success", "✓"), ("warn", "⚠"), ("error", "✕"), ("info", "ℹ")]:
            ctk.CTkLabel(
                status_frame,
                text=f" {label} ",
                text_color=t.get(f"status.{status}", "#ffffff"),
                fg_color="transparent"
            ).pack(side="left", padx=5)
    
    def update_tokens(self, tokens: Dict[str, Any]):
        self.tokens = tokens
        self._build_preview()


class ContrastWarningsPanel(ctk.CTkFrame):
    """Panel showing contrast warnings."""
    
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        
        self.title = ctk.CTkLabel(self, text="Contrast Warnings", font=("", 12, "bold"))
        self.title.pack(anchor="w", padx=10, pady=(10, 5))
        
        self.warnings_frame = ctk.CTkScrollableFrame(self, height=100)
        self.warnings_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        self.no_warnings = ctk.CTkLabel(
            self.warnings_frame,
            text="✓ No contrast issues detected",
            text_color="#00ff88"
        )
        self.no_warnings.pack(anchor="w")
    
    def update_warnings(self, theme: Dict):
        # Clear existing
        for widget in self.warnings_frame.winfo_children():
            widget.destroy()
        
        warnings = check_contrast_warnings(theme)
        
        if not warnings:
            ctk.CTkLabel(
                self.warnings_frame,
                text="✓ No contrast issues detected",
                text_color="#00ff88"
            ).pack(anchor="w")
        else:
            for warning in warnings:
                ctk.CTkLabel(
                    self.warnings_frame,
                    text=f"⚠ {warning.token}: {warning.message}",
                    text_color="#ffaa00",
                    wraplength=300,
                    justify="left"
                ).pack(anchor="w", pady=2)


class ThemesTab(ctk.CTkFrame):
    """Themes tab - theme list and token editor."""
    
    def __init__(self, master, theme_manager: ThemeManager, 
                 on_theme_change: Callable[[], None], **kwargs):
        super().__init__(master, **kwargs)
        
        self.tm = theme_manager
        self.on_theme_change = on_theme_change
        self.pending_changes: Dict[str, str] = {}
        self.editing_theme_id: Optional[str] = None
        
        self._build_ui()
    
    def _build_ui(self):
        # Left side - theme list
        list_frame = ctk.CTkFrame(self, width=200)
        list_frame.pack(side="left", fill="y", padx=5, pady=5)
        list_frame.pack_propagate(False)
        
        ctk.CTkLabel(list_frame, text="Themes", font=("", 14, "bold")).pack(pady=10)
        
        # Theme listbox
        self.theme_listbox = tk.Listbox(
            list_frame,
            bg="#1a1a1a",
            fg="#e0e0e0",
            selectbackground="#00ff8833",
            selectforeground="#ffffff",
            highlightthickness=0,
            relief="flat"
        )
        self.theme_listbox.pack(fill="both", expand=True, padx=5, pady=5)
        self.theme_listbox.bind("<<ListboxSelect>>", self._on_theme_select)
        
        # Theme action buttons
        btn_frame = ctk.CTkFrame(list_frame, fg_color="transparent")
        btn_frame.pack(fill="x", padx=5, pady=5)
        
        ctk.CTkButton(btn_frame, text="New", width=60, command=self._new_theme).pack(side="left", padx=2)
        ctk.CTkButton(btn_frame, text="Dup", width=60, command=self._duplicate_theme).pack(side="left", padx=2)
        ctk.CTkButton(btn_frame, text="Del", width=60, command=self._delete_theme).pack(side="left", padx=2)
        
        # Right side - token editor
        editor_frame = ctk.CTkFrame(self)
        editor_frame.pack(side="left", fill="both", expand=True, padx=5, pady=5)
        
        # Editor header
        header = ctk.CTkFrame(editor_frame, fg_color="transparent")
        header.pack(fill="x", padx=10, pady=10)
        
        self.theme_name_label = ctk.CTkLabel(header, text="Select a theme", font=("", 14, "bold"))
        self.theme_name_label.pack(side="left")
        
        self.apply_btn = ctk.CTkButton(header, text="Apply", width=80, command=self._apply_theme)
        self.apply_btn.pack(side="right", padx=5)
        
        self.revert_btn = ctk.CTkButton(header, text="Revert", width=80, command=self._revert_changes)
        self.revert_btn.pack(side="right", padx=5)
        
        # Token groups in scrollable frame
        self.editor_scroll = ctk.CTkScrollableFrame(editor_frame)
        self.editor_scroll.pack(fill="both", expand=True, padx=5, pady=5)
        
        self.token_editors: Dict[str, TokenEditor] = {}
        
        # Populate theme list
        self._refresh_theme_list()
    
    def _refresh_theme_list(self):
        self.theme_listbox.delete(0, tk.END)
        for theme_id in self.tm.get_theme_ids():
            theme = self.tm.get_theme(theme_id)
            prefix = "● " if self.tm.is_builtin(theme_id) else "○ "
            self.theme_listbox.insert(tk.END, f"{prefix}{theme.get('name', theme_id)}")
    
    def _on_theme_select(self, event=None):
        selection = self.theme_listbox.curselection()
        if not selection:
            return
        
        idx = selection[0]
        theme_ids = self.tm.get_theme_ids()
        if idx < len(theme_ids):
            self._load_theme_for_editing(theme_ids[idx])
    
    def _load_theme_for_editing(self, theme_id: str):
        self.editing_theme_id = theme_id
        theme = self.tm.get_theme(theme_id)
        if not theme:
            return
        
        self.pending_changes.clear()
        self.theme_name_label.configure(text=theme.get("name", theme_id))
        
        # Clear existing editors
        for widget in self.editor_scroll.winfo_children():
            widget.destroy()
        self.token_editors.clear()
        
        borg_tokens = self.tm.get_borg_theme().get("tokens", {})
        theme_tokens = theme.get("tokens", {})
        
        # Build token editors grouped
        for group_name, tokens in TOKEN_GROUPS.items():
            # Group header
            ctk.CTkLabel(
                self.editor_scroll,
                text=group_name.upper(),
                font=("", 11, "bold"),
                text_color="#808080"
            ).pack(anchor="w", padx=5, pady=(15, 5))
            
            # Token editors
            for token in tokens:
                if token in THEME_TOKENS and THEME_TOKENS[token]["type"] == "color":
                    value = theme_tokens.get(token, borg_tokens.get(token, "#ff00ff"))
                    default = borg_tokens.get(token, "#ff00ff")
                    
                    editor = TokenEditor(
                        self.editor_scroll,
                        token, value, default,
                        self._on_token_change
                    )
                    editor.pack(fill="x", padx=5, pady=2)
                    self.token_editors[token] = editor
    
    def _on_token_change(self, token: str, value: str):
        self.pending_changes[token] = value
    
    def _apply_theme(self):
        if not self.editing_theme_id:
            return
        
        if self.pending_changes:
            if self.tm.is_builtin(self.editing_theme_id):
                # For builtins, create a copy first
                messagebox.showinfo(
                    "Built-in Theme",
                    "Cannot modify built-in themes. Create a duplicate first."
                )
                return
            
            self.tm.update_theme(self.editing_theme_id, {"tokens": self.pending_changes})
            self.pending_changes.clear()
        
        self.tm.apply_theme(self.editing_theme_id)
        self.on_theme_change()
    
    def _revert_changes(self):
        if self.editing_theme_id:
            self.pending_changes.clear()
            self._load_theme_for_editing(self.editing_theme_id)
    
    def _new_theme(self):
        dialog = ThemeNameDialog(self, "New Theme", "Enter theme name:")
        if dialog.result:
            theme_id = dialog.result.lower().replace(" ", "-")
            new_id = self.tm.create_theme({
                "id": theme_id,
                "name": dialog.result,
            })
            if new_id:
                self._refresh_theme_list()
    
    def _duplicate_theme(self):
        if not self.editing_theme_id:
            return
        
        dialog = ThemeNameDialog(self, "Duplicate Theme", "Enter new theme name:")
        if dialog.result:
            new_id = dialog.result.lower().replace(" ", "-")
            result = self.tm.duplicate_theme(self.editing_theme_id, new_id, dialog.result)
            if result:
                self._refresh_theme_list()
    
    def _delete_theme(self):
        if not self.editing_theme_id:
            return
        
        if self.tm.is_builtin(self.editing_theme_id):
            messagebox.showerror("Error", "Cannot delete built-in themes")
            return
        
        if messagebox.askyesno("Confirm Delete", f"Delete theme '{self.editing_theme_id}'?"):
            self.tm.delete_theme(self.editing_theme_id)
            self.editing_theme_id = None
            self._refresh_theme_list()


class FontsTab(ctk.CTkFrame):
    """Fonts tab - font family and size settings."""
    
    def __init__(self, master, theme_manager: ThemeManager,
                 on_change: Callable[[], None], **kwargs):
        super().__init__(master, **kwargs)
        
        self.tm = theme_manager
        self.on_change = on_change
        
        self._build_ui()
    
    def _build_ui(self):
        # UI Font
        self.ui_font = FontSelector(
            self,
            "UI Font:",
            self.tm.get_current_tokens().get("font.uiFamily", "Segoe UI"),
            FontSelector.COMMON_UI_FONTS,
            self._on_ui_font_change
        )
        self.ui_font.pack(fill="x", padx=20, pady=10)
        
        # Mono Font
        self.mono_font = FontSelector(
            self,
            "Mono Font:",
            self.tm.get_current_tokens().get("font.monoFamily", "Consolas"),
            FontSelector.COMMON_MONO_FONTS,
            self._on_mono_font_change
        )
        self.mono_font.pack(fill="x", padx=20, pady=10)
        
        # Size scale
        scale_frame = ctk.CTkFrame(self, fg_color="transparent")
        scale_frame.pack(fill="x", padx=20, pady=10)
        
        ctk.CTkLabel(scale_frame, text="Size Scale:", width=120, anchor="w").pack(side="left")
        
        self.scale_var = tk.DoubleVar(value=1.0)
        self.scale_slider = ctk.CTkSlider(
            scale_frame,
            from_=0.9,
            to=1.2,
            variable=self.scale_var,
            width=200,
            command=self._on_scale_change
        )
        self.scale_slider.pack(side="left", padx=10)
        
        self.scale_label = ctk.CTkLabel(scale_frame, text="100%", width=50)
        self.scale_label.pack(side="left")
        
        # Preview
        ctk.CTkLabel(self, text="Preview:", font=("", 12, "bold")).pack(anchor="w", padx=20, pady=(20, 5))
        
        self.preview_frame = ctk.CTkFrame(self)
        self.preview_frame.pack(fill="x", padx=20, pady=5)
        
        self.preview_ui = ctk.CTkLabel(
            self.preview_frame,
            text="The quick brown fox jumps over the lazy dog",
            font=(self.ui_font.get_value(), 14)
        )
        self.preview_ui.pack(padx=10, pady=10)
        
        self.preview_mono = ctk.CTkLabel(
            self.preview_frame,
            text="def hello(): print('world')",
            font=(self.mono_font.get_value(), 12)
        )
        self.preview_mono.pack(padx=10, pady=10)
    
    def _on_ui_font_change(self, font: str):
        self.preview_ui.configure(font=(font, 14))
        self.on_change()
    
    def _on_mono_font_change(self, font: str):
        self.preview_mono.configure(font=(font, 12))
        self.on_change()
    
    def _on_scale_change(self, value: float):
        self.scale_label.configure(text=f"{int(value * 100)}%")
        self.on_change()


class ImportExportTab(ctk.CTkFrame):
    """Import/Export tab."""
    
    def __init__(self, master, theme_manager: ThemeManager,
                 on_change: Callable[[], None], **kwargs):
        super().__init__(master, **kwargs)
        
        self.tm = theme_manager
        self.on_change = on_change
        
        self._build_ui()
    
    def _build_ui(self):
        # Export section
        export_frame = ctk.CTkFrame(self)
        export_frame.pack(fill="x", padx=20, pady=10)
        
        ctk.CTkLabel(export_frame, text="Export Theme", font=("", 12, "bold")).pack(anchor="w", padx=10, pady=10)
        
        export_inner = ctk.CTkFrame(export_frame, fg_color="transparent")
        export_inner.pack(fill="x", padx=10, pady=5)
        
        self.export_var = tk.StringVar(value=self.tm.get_current_theme_id())
        self.export_dropdown = ctk.CTkComboBox(
            export_inner,
            values=self.tm.get_theme_ids(),
            variable=self.export_var,
            width=200
        )
        self.export_dropdown.pack(side="left", padx=5)
        
        ctk.CTkButton(
            export_inner,
            text="Export JSON",
            command=self._export_theme
        ).pack(side="left", padx=5)
        
        # Import section
        import_frame = ctk.CTkFrame(self)
        import_frame.pack(fill="x", padx=20, pady=10)
        
        ctk.CTkLabel(import_frame, text="Import Theme", font=("", 12, "bold")).pack(anchor="w", padx=10, pady=10)
        
        ctk.CTkButton(
            import_frame,
            text="Import JSON File",
            command=self._import_theme
        ).pack(padx=10, pady=10)
        
        # Schema export
        schema_frame = ctk.CTkFrame(self)
        schema_frame.pack(fill="x", padx=20, pady=10)
        
        ctk.CTkLabel(schema_frame, text="Schema", font=("", 12, "bold")).pack(anchor="w", padx=10, pady=10)
        
        ctk.CTkButton(
            schema_frame,
            text="Export JSON Schema",
            command=self._export_schema
        ).pack(padx=10, pady=10)
    
    def _export_theme(self):
        theme_id = self.export_var.get()
        filepath = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json")],
            initialfile=f"{theme_id}.theme.json"
        )
        if filepath:
            if self.tm.export_theme(theme_id, filepath):
                messagebox.showinfo("Success", f"Theme exported to {filepath}")
            else:
                messagebox.showerror("Error", "Failed to export theme")
    
    def _import_theme(self):
        filepath = filedialog.askopenfilename(
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        if filepath:
            theme_id = self.tm.import_theme(filepath)
            if theme_id:
                messagebox.showinfo("Success", f"Theme '{theme_id}' imported successfully")
                self.on_change()
            else:
                messagebox.showerror("Error", "Failed to import theme. Check the file format.")
    
    def _export_schema(self):
        from src.theme.theme_contract import export_schema
        
        filepath = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json")],
            initialfile="theme-schema.json"
        )
        if filepath:
            export_schema(filepath)
            messagebox.showinfo("Success", f"Schema exported to {filepath}")


class PreviewTab(ctk.CTkFrame):
    """Preview tab with mini preview and contrast warnings."""
    
    def __init__(self, master, theme_manager: ThemeManager, **kwargs):
        super().__init__(master, **kwargs)
        
        self.tm = theme_manager
        self._build_ui()
    
    def _build_ui(self):
        # Preview panel
        self.preview = ThemePreviewPanel(
            self,
            self.tm.get_current_tokens(),
            height=300
        )
        self.preview.pack(fill="x", padx=20, pady=10)
        
        # Contrast warnings
        self.warnings = ContrastWarningsPanel(self)
        self.warnings.pack(fill="x", padx=20, pady=10)
        
        # Refresh
        ctk.CTkButton(
            self,
            text="Refresh Preview",
            command=self.refresh
        ).pack(pady=10)
    
    def refresh(self):
        theme = self.tm.get_current_theme()
        tokens = theme.get("tokens", {})
        self.preview.update_tokens(tokens)
        self.warnings.update_warnings(theme)


class ThemeNameDialog(ctk.CTkToplevel):
    """Simple dialog for entering theme name."""
    
    def __init__(self, parent, title: str, prompt: str):
        super().__init__(parent)
        
        self.title(title)
        self.geometry("300x120")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        
        self.result = None
        
        ctk.CTkLabel(self, text=prompt).pack(pady=10)
        
        self.entry = ctk.CTkEntry(self, width=200)
        self.entry.pack(pady=5)
        self.entry.focus()
        
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(pady=10)
        
        ctk.CTkButton(btn_frame, text="OK", width=80, command=self._ok).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="Cancel", width=80, command=self._cancel).pack(side="left", padx=5)
        
        self.entry.bind("<Return>", lambda e: self._ok())
        self.entry.bind("<Escape>", lambda e: self._cancel())
        
        self.wait_window()
    
    def _ok(self):
        self.result = self.entry.get().strip()
        self.destroy()
    
    def _cancel(self):
        self.result = None
        self.destroy()


class ThemeStudioPanel(ctk.CTkFrame):
    """
    Main Theme Studio panel with tabbed interface.
    
    Tabs:
    - Themes: Theme selection and token editing
    - Fonts: Font family and size configuration
    - Import/Export: Theme file management
    - Preview: Live preview with contrast warnings
    """
    
    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        
        self.tm = get_theme_manager()
        
        self._build_ui()
    
    def _build_ui(self):
        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkLabel(
            header,
            text="Theme Studio",
            font=("", 18, "bold")
        ).pack(side="left")
        
        ctk.CTkButton(
            header,
            text="Restore Borg Default",
            command=self._restore_borg
        ).pack(side="right")
        
        # Tabview
        self.tabview = ctk.CTkTabview(self)
        self.tabview.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Add tabs
        self.tabview.add("Themes")
        self.tabview.add("Fonts")
        self.tabview.add("Import/Export")
        self.tabview.add("Preview")
        
        # Build tab contents
        self.themes_tab = ThemesTab(
            self.tabview.tab("Themes"),
            self.tm,
            self._on_theme_change
        )
        self.themes_tab.pack(fill="both", expand=True)
        
        self.fonts_tab = FontsTab(
            self.tabview.tab("Fonts"),
            self.tm,
            self._on_theme_change
        )
        self.fonts_tab.pack(fill="both", expand=True)
        
        self.import_export_tab = ImportExportTab(
            self.tabview.tab("Import/Export"),
            self.tm,
            self._on_theme_change
        )
        self.import_export_tab.pack(fill="both", expand=True)
        
        self.preview_tab = PreviewTab(
            self.tabview.tab("Preview"),
            self.tm
        )
        self.preview_tab.pack(fill="both", expand=True)
    
    def _on_theme_change(self):
        """Called when theme changes - refresh preview."""
        self.preview_tab.refresh()
    
    def _restore_borg(self):
        if messagebox.askyesno("Restore Default", "Reset to Borg theme?"):
            self.tm.reset_to_borg()
            self._on_theme_change()
