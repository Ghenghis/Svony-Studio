"""
Svony Studio - Project Wizard
Create new projects with guided setup
"""
import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog, messagebox
from pathlib import Path
from typing import Optional, Callable


class ProjectWizard(ctk.CTkToplevel):
    """Wizard for creating new projects"""
    
    COLORS = {
        "bg_dark": "#0a0a0a",
        "bg_medium": "#1a1a1a",
        "bg_light": "#2a2a2a",
        "accent_green": "#00ff00",
        "text_primary": "#e0e0e0",
        "text_secondary": "#808080",
    }
    
    PROJECT_TYPES = {
        "swf_analysis": {
            "name": "SWF Analysis",
            "description": "Analyze and decompile SWF files",
            "folders": ["swf", "scripts", "assets", "patches"]
        },
        "bot_development": {
            "name": "Bot Development",
            "description": "Develop Evony bot scripts",
            "folders": ["scripts", "configs", "logs"]
        },
        "full_project": {
            "name": "Full Project",
            "description": "Complete Evony modding project",
            "folders": ["swf", "scripts", "assets", "patches", "sol", "configs", "docs"]
        }
    }
    
    def __init__(self, parent, on_complete: Optional[Callable] = None):
        super().__init__(parent)
        
        self.on_complete = on_complete
        self.current_step = 0
        self.project_data = {
            "name": "",
            "path": "",
            "type": "full_project"
        }
        
        self.title("New Project Wizard")
        self.geometry("500x400")
        self.configure(fg_color=self.COLORS["bg_dark"])
        self.transient(parent)
        self.grab_set()
        
        self._create_ui()
        self._show_step(0)
    
    def _create_ui(self):
        """Create wizard UI"""
        # Header
        self.header = ctk.CTkLabel(self, text="⬢ NEW PROJECT", 
                                    font=ctk.CTkFont(size=20, weight="bold"),
                                    text_color=self.COLORS["accent_green"])
        self.header.pack(pady=15)
        
        # Progress
        self.progress = ctk.CTkProgressBar(self, fg_color=self.COLORS["bg_light"],
                                            progress_color=self.COLORS["accent_green"])
        self.progress.pack(fill="x", padx=20, pady=5)
        self.progress.set(0.33)
        
        # Content area
        self.content = ctk.CTkFrame(self, fg_color=self.COLORS["bg_medium"])
        self.content.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Navigation buttons
        nav_frame = ctk.CTkFrame(self, fg_color=self.COLORS["bg_dark"])
        nav_frame.pack(fill="x", padx=20, pady=10)
        
        self.back_btn = ctk.CTkButton(nav_frame, text="← Back", fg_color=self.COLORS["bg_light"],
                                       command=self._prev_step)
        self.back_btn.pack(side="left")
        
        self.next_btn = ctk.CTkButton(nav_frame, text="Next →", fg_color=self.COLORS["accent_green"],
                                       text_color="black", command=self._next_step)
        self.next_btn.pack(side="right")
    
    def _show_step(self, step: int):
        """Show a specific wizard step"""
        # Clear content
        for widget in self.content.winfo_children():
            widget.destroy()
        
        self.current_step = step
        self.progress.set((step + 1) / 3)
        
        if step == 0:
            self._step_project_type()
        elif step == 1:
            self._step_project_info()
        elif step == 2:
            self._step_confirm()
        
        self.back_btn.configure(state="normal" if step > 0 else "disabled")
        self.next_btn.configure(text="Create" if step == 2 else "Next →")
    
    def _step_project_type(self):
        """Step 1: Select project type"""
        ctk.CTkLabel(self.content, text="Select Project Type",
                     font=ctk.CTkFont(size=16, weight="bold"),
                     text_color=self.COLORS["text_primary"]).pack(pady=10)
        
        self.type_var = tk.StringVar(value=self.project_data["type"])
        
        for type_id, type_info in self.PROJECT_TYPES.items():
            frame = ctk.CTkFrame(self.content, fg_color=self.COLORS["bg_light"])
            frame.pack(fill="x", padx=10, pady=5)
            
            rb = ctk.CTkRadioButton(frame, text=type_info["name"], variable=self.type_var,
                                     value=type_id, fg_color=self.COLORS["accent_green"])
            rb.pack(side="left", padx=10, pady=10)
            
            ctk.CTkLabel(frame, text=type_info["description"],
                        text_color=self.COLORS["text_secondary"]).pack(side="left", padx=10)
    
    def _step_project_info(self):
        """Step 2: Project name and location"""
        ctk.CTkLabel(self.content, text="Project Details",
                     font=ctk.CTkFont(size=16, weight="bold"),
                     text_color=self.COLORS["text_primary"]).pack(pady=10)
        
        # Name
        ctk.CTkLabel(self.content, text="Project Name:",
                     text_color=self.COLORS["text_secondary"]).pack(anchor="w", padx=10, pady=(10,0))
        self.name_entry = ctk.CTkEntry(self.content, fg_color=self.COLORS["bg_light"], width=400)
        self.name_entry.insert(0, self.project_data["name"])
        self.name_entry.pack(padx=10, pady=5)
        
        # Location
        ctk.CTkLabel(self.content, text="Location:",
                     text_color=self.COLORS["text_secondary"]).pack(anchor="w", padx=10, pady=(10,0))
        
        loc_frame = ctk.CTkFrame(self.content, fg_color=self.COLORS["bg_light"])
        loc_frame.pack(fill="x", padx=10, pady=5)
        
        self.path_entry = ctk.CTkEntry(loc_frame, fg_color=self.COLORS["bg_medium"], width=320)
        self.path_entry.insert(0, self.project_data["path"])
        self.path_entry.pack(side="left", padx=5, pady=5)
        
        ctk.CTkButton(loc_frame, text="Browse", width=70, fg_color=self.COLORS["bg_medium"],
                      command=self._browse_path).pack(side="left", padx=5)
    
    def _step_confirm(self):
        """Step 3: Confirm and create"""
        ctk.CTkLabel(self.content, text="Confirm Project",
                     font=ctk.CTkFont(size=16, weight="bold"),
                     text_color=self.COLORS["text_primary"]).pack(pady=10)
        
        type_info = self.PROJECT_TYPES[self.project_data["type"]]
        
        info_frame = ctk.CTkFrame(self.content, fg_color=self.COLORS["bg_light"])
        info_frame.pack(fill="x", padx=10, pady=10)
        
        rows = [
            ("Name:", self.project_data["name"]),
            ("Type:", type_info["name"]),
            ("Location:", self.project_data["path"]),
            ("Folders:", ", ".join(type_info["folders"]))
        ]
        
        for label, value in rows:
            row = ctk.CTkFrame(info_frame, fg_color=self.COLORS["bg_light"])
            row.pack(fill="x", padx=10, pady=5)
            ctk.CTkLabel(row, text=label, width=80,
                        text_color=self.COLORS["accent_green"]).pack(side="left")
            ctk.CTkLabel(row, text=value,
                        text_color=self.COLORS["text_primary"]).pack(side="left", padx=10)
    
    def _browse_path(self):
        """Browse for project location"""
        path = filedialog.askdirectory(title="Select Project Location")
        if path:
            self.path_entry.delete(0, tk.END)
            self.path_entry.insert(0, path)
    
    def _next_step(self):
        """Move to next step"""
        if self.current_step == 0:
            self.project_data["type"] = self.type_var.get()
            self._show_step(1)
        elif self.current_step == 1:
            name = self.name_entry.get().strip()
            path = self.path_entry.get().strip()
            
            if not name:
                messagebox.showwarning("Required", "Please enter a project name")
                return
            if not path:
                messagebox.showwarning("Required", "Please select a project location")
                return
            
            self.project_data["name"] = name
            self.project_data["path"] = path
            self._show_step(2)
        elif self.current_step == 2:
            self._create_project()
    
    def _prev_step(self):
        """Move to previous step"""
        if self.current_step > 0:
            self._show_step(self.current_step - 1)
    
    def _create_project(self):
        """Create the project"""
        try:
            project_path = Path(self.project_data["path"]) / self.project_data["name"]
            project_path.mkdir(parents=True, exist_ok=True)
            
            type_info = self.PROJECT_TYPES[self.project_data["type"]]
            for folder in type_info["folders"]:
                (project_path / folder).mkdir(exist_ok=True)
            
            # Create project file
            project_file = project_path / f"{self.project_data['name']}.svony"
            project_file.write_text('{"version": "1.0", "type": "' + self.project_data["type"] + '"}')
            
            if self.on_complete:
                self.on_complete(str(project_file))
            
            self.destroy()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to create project: {e}")
