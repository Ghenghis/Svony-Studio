"""
Svony Studio - Console Output Widget
Console/log output display
"""
import customtkinter as ctk
import tkinter as tk
from typing import Optional
from datetime import datetime

from src.theme.ui_colors import get_colors, get_log_colors


class ConsoleOutput(ctk.CTkFrame):
    """Console output widget with log levels"""
    
    def __init__(self, parent, max_lines: int = 1000, **kwargs):
        self.COLORS = get_colors()
        self.LOG_COLORS = get_log_colors()
        super().__init__(parent, fg_color=self.COLORS["bg_medium"], **kwargs)
        
        self.max_lines = max_lines
        self._create_ui()
    
    def _create_ui(self):
        """Create console UI"""
        # Toolbar
        toolbar = ctk.CTkFrame(self, fg_color=self.COLORS["bg_dark"])
        toolbar.pack(fill="x", padx=5, pady=5)
        
        ctk.CTkLabel(toolbar, text="⬢ CONSOLE",
                     text_color=self.COLORS["accent_green"]).pack(side="left", padx=5)
        
        ctk.CTkButton(toolbar, text="Clear", width=50, fg_color=self.COLORS["bg_light"],
                      command=self.clear).pack(side="right", padx=2)
        ctk.CTkButton(toolbar, text="Save", width=50, fg_color=self.COLORS["bg_light"],
                      command=self.save).pack(side="right", padx=2)
        
        # Text output
        self.text = tk.Text(self, bg=self.COLORS["bg_dark"],
                             fg=self.COLORS["text_primary"],
                             font=("Consolas", 10),
                             state="disabled", wrap="word",
                             padx=5, pady=5)
        self.text.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Scrollbar
        scrollbar = tk.Scrollbar(self.text, command=self.text.yview)
        scrollbar.pack(side="right", fill="y")
        self.text.config(yscrollcommand=scrollbar.set)
        
        # Setup log level tags
        for level, color in self.LOG_COLORS.items():
            self.text.tag_config(level, foreground=color)
    
    def log(self, message: str, level: str = "info", timestamp: bool = True):
        """Log a message"""
        self.text.config(state="normal")
        
        if timestamp:
            ts = datetime.now().strftime("%H:%M:%S")
            prefix = f"[{ts}] "
        else:
            prefix = ""
        
        # Add prefix
        self.text.insert("end", prefix, "debug")
        
        # Add message with level color
        self.text.insert("end", f"{message}\n", level)
        
        # Trim if too many lines
        line_count = int(self.text.index("end-1c").split(".")[0])
        if line_count > self.max_lines:
            self.text.delete("1.0", f"{line_count - self.max_lines}.0")
        
        # Auto-scroll
        self.text.see("end")
        self.text.config(state="disabled")
    
    def info(self, message: str):
        """Log info message"""
        self.log(message, "info")
    
    def success(self, message: str):
        """Log success message"""
        self.log(f"✓ {message}", "success")
    
    def warning(self, message: str):
        """Log warning message"""
        self.log(f"⚠ {message}", "warning")
    
    def error(self, message: str):
        """Log error message"""
        self.log(f"✗ {message}", "error")
    
    def debug(self, message: str):
        """Log debug message"""
        self.log(f"» {message}", "debug")
    
    def borg(self, message: str):
        """Log Borg-themed message"""
        self.log(f"⬢ {message}", "borg")
    
    def clear(self):
        """Clear console"""
        self.text.config(state="normal")
        self.text.delete("1.0", "end")
        self.text.config(state="disabled")
    
    def save(self):
        """Save console to file"""
        from tkinter import filedialog
        
        filepath = filedialog.asksaveasfilename(
            title="Save Console Log",
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("Log files", "*.log")]
        )
        if filepath:
            content = self.text.get("1.0", "end")
            with open(filepath, "w") as f:
                f.write(content)
            self.success(f"Log saved to {filepath}")
    
    def get_content(self) -> str:
        """Get all console content"""
        return self.text.get("1.0", "end")
