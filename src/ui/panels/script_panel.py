"""
Svony Studio - Script Editor Panel
Panel for editing bot scripts
"""
import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog
from typing import Optional, Callable
from pathlib import Path

from src.theme.ui_colors import get_colors


class ScriptEditorPanel(ctk.CTkFrame):
    """Panel for editing ActionScript and bot scripts"""
    
    def __init__(self, parent, on_save: Optional[Callable] = None):
        self.COLORS = get_colors()
        super().__init__(parent, fg_color=self.COLORS["bg_medium"])
        
        self.on_save = on_save
        self.current_file: Optional[str] = None
        self.modified = False
        
        self._create_ui()
    
    def _create_ui(self):
        """Create panel UI"""
        # Toolbar
        toolbar = ctk.CTkFrame(self, fg_color=self.COLORS["bg_dark"])
        toolbar.pack(fill="x", padx=5, pady=5)
        
        ctk.CTkButton(toolbar, text="New", width=50, fg_color=self.COLORS["bg_light"],
                      command=self.new_script).pack(side="left", padx=2)
        ctk.CTkButton(toolbar, text="Open", width=50, fg_color=self.COLORS["bg_light"],
                      command=self.open_script).pack(side="left", padx=2)
        ctk.CTkButton(toolbar, text="Save", width=50, fg_color=self.COLORS["accent_green"],
                      text_color="black", command=self.save_script).pack(side="left", padx=2)
        
        self.file_label = ctk.CTkLabel(toolbar, text="No file", 
                                        text_color=self.COLORS["text_secondary"])
        self.file_label.pack(side="right", padx=10)
        
        # Script list sidebar
        sidebar = ctk.CTkFrame(self, fg_color=self.COLORS["bg_light"], width=150)
        sidebar.pack(side="left", fill="y", padx=5, pady=5)
        sidebar.pack_propagate(False)
        
        ctk.CTkLabel(sidebar, text="Scripts", 
                     text_color=self.COLORS["accent_green"]).pack(pady=5)
        
        self.script_list = tk.Listbox(sidebar, bg=self.COLORS["bg_medium"], 
                                       fg=self.COLORS["text_primary"],
                                       selectbackground=self.COLORS["accent_green"],
                                       height=15)
        self.script_list.pack(fill="both", expand=True, padx=5, pady=5)
        self.script_list.bind("<<ListboxSelect>>", self._on_script_select)
        
        # Editor area
        editor_frame = ctk.CTkFrame(self, fg_color=self.COLORS["bg_light"])
        editor_frame.pack(side="left", fill="both", expand=True, padx=5, pady=5)
        
        # Line numbers
        self.line_numbers = tk.Text(editor_frame, width=4, bg=self.COLORS["bg_medium"],
                                     fg=self.COLORS["text_secondary"], state="disabled",
                                     font=("Consolas", 11))
        self.line_numbers.pack(side="left", fill="y")
        
        # Text editor
        self.editor = tk.Text(editor_frame, bg=self.COLORS["bg_dark"], 
                               fg=self.COLORS["text_primary"],
                               insertbackground=self.COLORS["accent_green"],
                               font=("Consolas", 11), wrap="none")
        self.editor.pack(side="left", fill="both", expand=True)
        self.editor.bind("<KeyRelease>", self._on_edit)
        
        # Scrollbar
        scrollbar = tk.Scrollbar(editor_frame, command=self._scroll_both)
        scrollbar.pack(side="right", fill="y")
        self.editor.config(yscrollcommand=scrollbar.set)
    
    def _scroll_both(self, *args):
        """Scroll both editor and line numbers"""
        self.editor.yview(*args)
        self.line_numbers.yview(*args)
    
    def _update_line_numbers(self):
        """Update line number display"""
        self.line_numbers.config(state="normal")
        self.line_numbers.delete("1.0", tk.END)
        
        content = self.editor.get("1.0", tk.END)
        lines = content.count('\n')
        line_nums = '\n'.join(str(i) for i in range(1, lines + 1))
        
        self.line_numbers.insert("1.0", line_nums)
        self.line_numbers.config(state="disabled")
    
    def _on_edit(self, event=None):
        """Handle text edit"""
        self.modified = True
        self._update_line_numbers()
    
    def _on_script_select(self, event):
        """Handle script selection from list"""
        selection = self.script_list.curselection()
        if selection:
            script_name = self.script_list.get(selection[0])
            # Load script - would need scripts_dir to be set
    
    def new_script(self):
        """Create new script"""
        if self.modified:
            # Prompt to save
            pass
        
        self.editor.delete("1.0", tk.END)
        self.editor.insert("1.0", "# New Bot Script\n\nlabel main\n    log Starting...\n    wait 60\n    goto main\n")
        self.current_file = None
        self.file_label.configure(text="New Script")
        self.modified = False
        self._update_line_numbers()
    
    def open_script(self):
        """Open script file"""
        filepath = filedialog.askopenfilename(
            title="Open Script",
            filetypes=[("Script files", "*.as *.txt *.bot"), ("All files", "*.*")]
        )
        if filepath:
            self.load_file(filepath)
    
    def load_file(self, filepath: str):
        """Load a script file"""
        try:
            content = Path(filepath).read_text(encoding='utf-8', errors='ignore')
            self.editor.delete("1.0", tk.END)
            self.editor.insert("1.0", content)
            self.current_file = filepath
            self.file_label.configure(text=Path(filepath).name)
            self.modified = False
            self._update_line_numbers()
        except Exception as e:
            print(f"Error loading file: {e}")
    
    def save_script(self):
        """Save current script"""
        if not self.current_file:
            filepath = filedialog.asksaveasfilename(
                title="Save Script",
                defaultextension=".bot",
                filetypes=[("Bot scripts", "*.bot"), ("ActionScript", "*.as"), ("All files", "*.*")]
            )
            if not filepath:
                return
            self.current_file = filepath
        
        content = self.editor.get("1.0", tk.END)
        Path(self.current_file).write_text(content, encoding='utf-8')
        self.file_label.configure(text=Path(self.current_file).name)
        self.modified = False
        
        if self.on_save:
            self.on_save(self.current_file)
    
    def get_content(self) -> str:
        """Get editor content"""
        return self.editor.get("1.0", tk.END)
    
    def set_content(self, content: str):
        """Set editor content"""
        self.editor.delete("1.0", tk.END)
        self.editor.insert("1.0", content)
        self._update_line_numbers()
    
    def set_scripts(self, scripts: list):
        """Populate script list"""
        self.script_list.delete(0, tk.END)
        for script in scripts:
            self.script_list.insert(tk.END, script)
