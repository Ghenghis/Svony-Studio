"""
Svony Studio - Main Application
A comprehensive development environment for Evony Age II client and bot modification.

   ███████╗██╗   ██╗ ██████╗ ███╗   ██╗██╗   ██╗
   ██╔════╝██║   ██║██╔═══██╗████╗  ██║╚██╗ ██╔╝
   ███████╗██║   ██║██║   ██║██╔██╗ ██║ ╚████╔╝ 
   ╚════██║╚██╗ ██╔╝██║   ██║██║╚██╗██║  ╚██╔╝  
   ███████║ ╚████╔╝ ╚██████╔╝██║ ╚████║   ██║   
   ╚══════╝  ╚═══╝   ╚═════╝ ╚═╝  ╚═══╝   ╚═╝   
                    STUDIO
        "Resistance is Futile" - Borg

Uses FFDec as the core SWF engine with custom Evony-specific panels and workflows.
https://github.com/Ghenghis/Svony-Studio
"""

import customtkinter as ctk
from tkinter import filedialog, messagebox, ttk
import tkinter as tk
import os
import sys
import json
import subprocess
import threading
import shutil
from pathlib import Path
from datetime import datetime
import webbrowser

# Add src to path
sys.path.insert(0, os.path.dirname(__file__))

from src.core.project import SvonyProject
from src.core.swf_tools import FFDecWrapper, SWFToolsWrapper
from src.core.sol_manager import SOLManager
from src.core.config import Config
from src.core.path_manager import get_path_manager
from src.core.bot_launcher import get_bot_launcher
from src.core.search import get_search_engine, CodeSearchEngine
from src.core.patches import get_patcher, QuickPatchMenu
from src.core.theme_manager import get_theme_manager, ThemePreset
from src.core.build_system import get_build_system
from src.evony import get_class_browser, get_protocol, get_script_editor
from src.ui.dialogs import SOLEditorDialog, SettingsDialog, ProjectWizard, ThemeDialog
from src.ui.panels.sol_panel import SOLManagerPanel
from src.ui.panels.script_panel import ScriptEditorPanel
from src.ui.panels.account_table import AccountTablePanel
from src.ui.panels.tor_status_panel import TorStatusPanel
from src.ui.panels.running_bots_panel import RunningBotsPanel
from src.ui.panels.protocol_panel import ProtocolAnalyzerPanel
from src.ui.panels.swf_tree_panel import SWFTreePanel
from src.ui.panels.decompiler_panel import DecompilerPanel
from src.ui.panels.asset_preview_panel import AssetPreviewPanel
from src.ui.panels.testing_suite_panel import TestingSuitePanel
# Phase 0 Fix: Import missing panels
from src.ui.panels.asset_panel import AssetBrowserPanel
from src.ui.panels.city_panel import CityPanel
from src.ui.panels.hero_panel import HeroPanel
from src.ui.panels.map_panel import MapPanel
from src.ui.panels.army_dialog import ArmyDialog
from src.ui.panels.crypto_panel import CryptoPanel
from src.ui.panels.data_browser_panel import DataBrowserPanel
from src.ui.panels.re_tools_panel import REToolsPanel
from src.ui.panels.tools_hub_panel import ToolsHubPanel
from src.ui.widgets import ConsoleOutput, CodeEditor, ProjectTreeView
from src.core.ffdec_extended import FFDecExtended
from src.core.tool_launcher import get_tool_launcher
from src.core.flash_version_manager import get_flash_version_manager


class SvonyStudioApp(ctk.CTk):
    """Main application window for Svony Studio"""
    
    APP_NAME = "Svony Studio"
    VERSION = "1.0.0"
    AUTHOR = "Borg"
    GITHUB = "https://github.com/Ghenghis/Svony-Studio"
    TAGLINE = "Resistance is Futile"
    
    # Theme-aware color scheme (initialized from ThemeManager)
    COLORS = {}
    
    @classmethod
    def _init_colors(cls):
        """Initialize colors from theme manager"""
        tm = get_theme_manager()
        c = tm.current_theme.colors
        cls.COLORS = {
            "bg_dark": c.bg_dark,
            "bg_medium": c.bg_medium,
            "bg_light": c.bg_light,
            "accent_green": c.accent_primary,
            "accent_cyan": c.accent_secondary,
            "accent_orange": c.warning,
            "accent_red": c.error,
            "text_primary": c.text_primary,
            "text_secondary": c.text_secondary,
            "warning": c.warning,
            "error": c.error,
            "success": c.success,
        }
    
    def __init__(self):
        super().__init__()
        
        # Initialize theme and colors first
        self.theme_manager = get_theme_manager()
        self._init_colors()
        self.theme_manager.on_theme_change(self._on_theme_change)
        
        # Initialize configuration
        self.config = Config()
        
        # Window setup
        self.title(f"{self.APP_NAME} v{self.VERSION} - {self.TAGLINE}")
        self.geometry("1600x1000")
        self.minsize(1200, 800)
        
        # Set icon if available
        icon_path = Path(__file__).parent / "assets" / "icon.ico"
        if icon_path.exists():
            self.iconbitmap(str(icon_path))
        
        # Set appearance - dark theme
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("green")
        
        # Initialize components
        self.project = None
        self.ffdec = FFDecWrapper(self.config.get("ffdec_path"))
        self.swftools = SWFToolsWrapper(self.config.get("swftools_path"))
        self.sol_manager = SOLManager()
        
        # Track state
        self.current_swf = None
        self.modified = False
        self.accounts = []
        
        # Build UI
        self._create_header()
        self._create_menu_bar()
        self._create_toolbar()
        self._create_main_layout()
        self._create_status_bar()
        
        # Bind events
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.bind("<Control-o>", lambda e: self._open_swf())
        self.bind("<Control-s>", lambda e: self._save_project())
        self.bind("<F5>", lambda e: self._run_swf())
        
        # Auto-load last project
        last_project = self.config.get("last_project")
        if last_project and os.path.exists(last_project):
            self._load_project(last_project)
            
        self._update_status("Svony Studio initialized. Resistance is futile.")
        self._log_console(self._get_ascii_banner())
        
    def _get_ascii_banner(self) -> str:
        """Get ASCII art banner"""
        return """
╔═══════════════════════════════════════════════════════════════════════════════╗
║                                                                               ║
║   ███████╗██╗   ██╗ ██████╗ ███╗   ██╗██╗   ██╗    ███████╗████████╗██╗   ██╗║
║   ██╔════╝██║   ██║██╔═══██╗████╗  ██║╚██╗ ██╔╝    ██╔════╝╚══██╔══╝██║   ██║║
║   ███████╗██║   ██║██║   ██║██╔██╗ ██║ ╚████╔╝     ███████╗   ██║   ██║   ██║║
║   ╚════██║╚██╗ ██╔╝██║   ██║██║╚██╗██║  ╚██╔╝      ╚════██║   ██║   ██║   ██║║
║   ███████║ ╚████╔╝ ╚██████╔╝██║ ╚████║   ██║       ███████║   ██║   ╚██████╔╝║
║   ╚══════╝  ╚═══╝   ╚═════╝ ╚═╝  ╚═══╝   ╚═╝       ╚══════╝   ╚═╝    ╚═════╝ ║
║                                                                               ║
║                    ╔═══════════════════════════════════╗                      ║
║                    ║   "Resistance is Futile" - Borg  ║                      ║
║                    ╚═══════════════════════════════════╝                      ║
║                                                                               ║
║   Evony Age II - Client & Bot Development Environment                        ║
║   Version: 1.0.0 | https://github.com/Ghenghis/Svony-Studio                  ║
║                                                                               ║
╚═══════════════════════════════════════════════════════════════════════════════╝
"""
        
    def _create_header(self):
        """Create branded header"""
        self.header = ctk.CTkFrame(self, height=50, corner_radius=0, 
                                    fg_color=self.COLORS["bg_dark"])
        self.header.pack(fill="x")
        self.header.pack_propagate(False)
        
        # Logo/Title
        title_frame = ctk.CTkFrame(self.header, fg_color="transparent")
        title_frame.pack(side="left", padx=10)
        
        # Borg cube icon (text representation)
        ctk.CTkLabel(
            title_frame, 
            text="⬢",  # Hexagon as cube representation
            font=ctk.CTkFont(size=28),
            text_color=self.COLORS["accent_green"]
        ).pack(side="left", padx=5)
        
        ctk.CTkLabel(
            title_frame, 
            text="SVONY",
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color=self.COLORS["accent_green"]
        ).pack(side="left")
        
        ctk.CTkLabel(
            title_frame, 
            text="STUDIO",
            font=ctk.CTkFont(size=24),
            text_color=self.COLORS["text_primary"]
        ).pack(side="left", padx=5)
        
        # Tagline
        ctk.CTkLabel(
            self.header,
            text=f"// {self.TAGLINE}",
            font=ctk.CTkFont(size=11, slant="italic"),
            text_color=self.COLORS["text_secondary"]
        ).pack(side="left", padx=20)
        
        # Right side - version and links
        right_frame = ctk.CTkFrame(self.header, fg_color="transparent")
        right_frame.pack(side="right", padx=10)
        
        ctk.CTkButton(
            right_frame,
            text="GitHub",
            width=70,
            height=25,
            fg_color="transparent",
            border_width=1,
            border_color=self.COLORS["accent_green"],
            hover_color=self.COLORS["bg_light"],
            command=lambda: webbrowser.open(self.GITHUB)
        ).pack(side="right", padx=5)
        
        ctk.CTkLabel(
            right_frame,
            text=f"v{self.VERSION}",
            font=ctk.CTkFont(size=11),
            text_color=self.COLORS["text_secondary"]
        ).pack(side="right", padx=10)
        
    def _create_menu_bar(self):
        """Create the menu bar"""
        self.menu_frame = ctk.CTkFrame(self, height=35, corner_radius=0,
                                        fg_color=self.COLORS["bg_medium"])
        self.menu_frame.pack(fill="x")
        self.menu_frame.pack_propagate(False)
        
        # Menu buttons with dropdowns
        menus = [
            ("File", self._show_file_menu),
            ("Edit", self._show_edit_menu),
            ("View", self._show_view_menu),
            ("Tools", self._show_tools_menu),
            ("Evony", self._show_evony_menu),
            ("Help", self._show_help_menu),
        ]
        
        for name, command in menus:
            btn = ctk.CTkButton(
                self.menu_frame, text=name, width=60, height=28,
                fg_color="transparent", 
                hover_color=self.COLORS["bg_light"],
                text_color=self.COLORS["text_primary"],
                command=command
            )
            btn.pack(side="left", padx=2, pady=3)
            
    def _create_toolbar(self):
        """Create the main toolbar"""
        self.toolbar = ctk.CTkFrame(self, height=50, corner_radius=0,
                                     fg_color=self.COLORS["bg_medium"])
        self.toolbar.pack(fill="x", padx=5, pady=(0, 5))
        self.toolbar.pack_propagate(False)
        
        # Left side - file operations
        left_frame = ctk.CTkFrame(self.toolbar, fg_color="transparent")
        left_frame.pack(side="left", fill="y")
        
        tools_left = [
            ("📁", "Open SWF (Ctrl+O)", self._open_swf),
            ("💾", "Save Project (Ctrl+S)", self._save_project),
            ("📂", "Open Project", self._open_project),
        ]
        
        for icon, tooltip, cmd in tools_left:
            btn = ctk.CTkButton(
                left_frame, text=icon, width=40, height=40,
                fg_color=self.COLORS["bg_light"],
                hover_color=self.COLORS["accent_green"],
                command=cmd
            )
            btn.pack(side="left", padx=2, pady=5)
            self._add_tooltip(btn, tooltip)
            
        # Separator
        self._add_separator(self.toolbar)
        
        # Center - main tools
        center_frame = ctk.CTkFrame(self.toolbar, fg_color="transparent")
        center_frame.pack(side="left", fill="y")
        
        tools_center = [
            ("🔧", "Open in FFDec (F2)", self._open_ffdec),
            ("▶️", "Run SWF (F5)", self._run_swf),
            ("🔄", "Reload", self._reload_swf),
            ("📊", "Analyze", self._analyze_swf),
        ]
        
        for icon, tooltip, cmd in tools_center:
            btn = ctk.CTkButton(
                center_frame, text=icon, width=40, height=40,
                fg_color=self.COLORS["bg_light"],
                hover_color=self.COLORS["accent_green"],
                command=cmd
            )
            btn.pack(side="left", padx=2, pady=5)
            self._add_tooltip(btn, tooltip)
            
        # Separator
        self._add_separator(self.toolbar)
        
        # Evony tools with Borg green accent
        evony_frame = ctk.CTkFrame(self.toolbar, fg_color="transparent")
        evony_frame.pack(side="left", fill="y")
        
        tools_evony = [
            ("🔑", "SOL Manager - Assimilate Accounts", self._show_sol_manager),
            ("📜", "Bot Scripts - Directives", self._show_script_editor),
            ("🎨", "Asset Browser - Collective Resources", self._show_asset_browser),
            ("🔍", "Find SharedObjects", self._find_sharedobjects),
            ("⬢", "Borg Mode - Full Assimilation", self._borg_mode),
        ]
        
        for icon, tooltip, cmd in tools_evony:
            btn = ctk.CTkButton(
                evony_frame, text=icon, width=40, height=40,
                fg_color=self.COLORS["bg_light"],
                hover_color=self.COLORS["accent_green"],
                border_width=1,
                border_color=self.COLORS["accent_green"],
                command=cmd
            )
            btn.pack(side="left", padx=2, pady=5)
            self._add_tooltip(btn, tooltip)
            
        # Right side - quick actions
        right_frame = ctk.CTkFrame(self.toolbar, fg_color="transparent")
        right_frame.pack(side="right", fill="y")
        
        # Flash Player selector
        self.player_var = ctk.StringVar(value="Flash Player 11")
        player_menu = ctk.CTkOptionMenu(
            right_frame, 
            values=["Flash Player 11", "Ruffle", "Debug Player"],
            variable=self.player_var, 
            width=140,
            fg_color=self.COLORS["bg_light"],
            button_color=self.COLORS["accent_green"],
            button_hover_color=self.COLORS["accent_cyan"]
        )
        player_menu.pack(side="right", padx=5, pady=5)
        
        ctk.CTkLabel(
            right_frame, 
            text="Runner:",
            text_color=self.COLORS["text_secondary"]
        ).pack(side="right", padx=5)
        
    def _add_separator(self, parent):
        """Add a vertical separator"""
        sep = ctk.CTkFrame(parent, width=2, fg_color=self.COLORS["accent_green"])
        sep.pack(side="left", fill="y", padx=10, pady=8)
        
    def _create_main_layout(self):
        """Create the main content area with panels"""
        # Main container
        self.main_container = ctk.CTkFrame(self, fg_color=self.COLORS["bg_dark"])
        self.main_container.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Create paned window for resizable panels
        self.paned = tk.PanedWindow(
            self.main_container, orient=tk.HORIZONTAL,
            sashwidth=5, bg=self.COLORS["accent_green"],
            sashrelief=tk.FLAT
        )
        self.paned.pack(fill="both", expand=True)
        
        # Left panel - Project Explorer
        self.left_panel = ctk.CTkFrame(self.paned, width=280,
                                        fg_color=self.COLORS["bg_medium"])
        self.paned.add(self.left_panel, minsize=200)
        self._create_project_panel()
        
        # Center panel - Main content area with tabs
        self.center_panel = ctk.CTkFrame(self.paned, 
                                          fg_color=self.COLORS["bg_medium"])
        self.paned.add(self.center_panel, minsize=400)
        self._create_center_panel()
        
        # Right panel - SOL Manager & Info
        self.right_panel = ctk.CTkFrame(self.paned, width=320,
                                         fg_color=self.COLORS["bg_medium"])
        self.paned.add(self.right_panel, minsize=250)
        self._create_right_panel()
        
    def _create_project_panel(self):
        """Create the project explorer panel"""
        # Title with Borg styling
        title_frame = ctk.CTkFrame(self.left_panel, fg_color="transparent")
        title_frame.pack(fill="x", padx=5, pady=5)
        
        ctk.CTkLabel(
            title_frame, 
            text="⬢ COLLECTIVE",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=self.COLORS["accent_green"]
        ).pack(side="left")
        
        ctk.CTkButton(
            title_frame, text="⟳", width=25, height=25,
            fg_color="transparent",
            hover_color=self.COLORS["bg_light"],
            command=self._refresh_project_tree
        ).pack(side="right")
        
        # Search
        self.project_search = ctk.CTkEntry(
            self.left_panel, 
            placeholder_text="Search the Collective...",
            fg_color=self.COLORS["bg_dark"],
            border_color=self.COLORS["accent_green"]
        )
        self.project_search.pack(fill="x", padx=5, pady=5)
        self.project_search.bind("<KeyRelease>", self._filter_project_tree)
        
        # Tree view
        tree_frame = ctk.CTkFrame(self.left_panel, fg_color=self.COLORS["bg_dark"])
        tree_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Style the treeview with Borg colors
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "Borg.Treeview",
            background=self.COLORS["bg_dark"],
            foreground=self.COLORS["accent_green"],
            fieldbackground=self.COLORS["bg_dark"],
            rowheight=25
        )
        style.map("Borg.Treeview", 
                  background=[("selected", self.COLORS["bg_light"])],
                  foreground=[("selected", self.COLORS["accent_cyan"])])
        
        self.project_tree = ttk.Treeview(
            tree_frame, style="Borg.Treeview",
            show="tree headings"
        )
        self.project_tree.pack(fill="both", expand=True)
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(
            tree_frame, orient="vertical",
            command=self.project_tree.yview
        )
        scrollbar.pack(side="right", fill="y")
        self.project_tree.configure(yscrollcommand=scrollbar.set)
        
        # Bind events
        self.project_tree.bind("<Double-1>", self._on_tree_double_click)
        self.project_tree.bind("<Button-3>", self._on_tree_right_click)
        
    def _create_center_panel(self):
        """Create the center tabbed panel"""
        self.tab_view = ctk.CTkTabview(
            self.center_panel,
            fg_color=self.COLORS["bg_dark"],
            segmented_button_fg_color=self.COLORS["bg_medium"],
            segmented_button_selected_color=self.COLORS["accent_green"],
            segmented_button_selected_hover_color=self.COLORS["accent_cyan"]
        )
        self.tab_view.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Add tabs
        self.tab_view.add("⬢ Overview")
        self.tab_view.add("🔧 SWF Editor")
        self.tab_view.add("📜 Scripts")
        self.tab_view.add("🎨 Assets")
        self.tab_view.add("🔐 Crypto")
        self.tab_view.add("📊 Data")
        self.tab_view.add("🛠️ RE Tools")
        self.tab_view.add("🔍 Search")
        self.tab_view.add("🤖 Bots")
        self.tab_view.add("📡 Protocol")
        self.tab_view.add("🧪 Testing")
        self.tab_view.add("🛠️ Tools Hub")
        self.tab_view.add("📝 Console")
        
        # Create tab contents
        self._create_overview_tab()
        self._create_swf_editor_tab()
        self._create_scripts_tab()
        self._create_assets_tab()
        self._create_crypto_tab()
        self._create_data_tab()
        self._create_re_tools_tab()
        self._create_search_tab()
        self._create_bots_tab()
        self._create_protocol_tab()
        self._create_testing_tab()
        self._create_tools_hub_tab()
        self._create_console_tab()
        
    def _create_overview_tab(self):
        """Create the overview/info tab"""
        tab = self.tab_view.tab("⬢ Overview")
        
        # SWF Info section
        info_frame = ctk.CTkFrame(tab, fg_color=self.COLORS["bg_light"])
        info_frame.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkLabel(
            info_frame, 
            text="⬢ TARGET DESIGNATION",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=self.COLORS["accent_green"]
        ).pack(anchor="w", padx=10, pady=5)
        
        # Info grid
        self.swf_info_labels = {}
        info_fields = [
            ("Designation", "filename"),
            ("Mass", "size"),
            ("Version", "version"),
            ("Frequency", "framerate"),
            ("Dimensions", "dimensions"),
            ("Compression", "compression"),
            ("Scripts", "script_count"),
            ("Images", "image_count"),
            ("Sounds", "sound_count"),
        ]
        
        for i, (label, key) in enumerate(info_fields):
            row = ctk.CTkFrame(info_frame, fg_color="transparent")
            row.pack(fill="x", padx=10, pady=2)
            
            ctk.CTkLabel(
                row, text=f"{label}:", width=100, anchor="w",
                text_color=self.COLORS["text_secondary"]
            ).pack(side="left")
            lbl = ctk.CTkLabel(
                row, text="-", anchor="w",
                text_color=self.COLORS["accent_green"]
            )
            lbl.pack(side="left", fill="x", expand=True)
            self.swf_info_labels[key] = lbl
            
        # Quick Actions
        actions_frame = ctk.CTkFrame(tab, fg_color=self.COLORS["bg_light"])
        actions_frame.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkLabel(
            actions_frame, 
            text="⚡ ASSIMILATION PROTOCOLS",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=self.COLORS["accent_green"]
        ).pack(anchor="w", padx=10, pady=5)
        
        btn_frame = ctk.CTkFrame(actions_frame, fg_color="transparent")
        btn_frame.pack(fill="x", padx=10, pady=5)
        
        actions = [
            ("Extract Scripts", self._export_all_scripts),
            ("Extract Images", self._export_all_images),
            ("Extract Sounds", self._export_all_sounds),
            ("Deobfuscate", self._deobfuscate_swf),
        ]
        
        for text, cmd in actions:
            ctk.CTkButton(
                btn_frame, text=text, 
                fg_color=self.COLORS["bg_dark"],
                border_width=1,
                border_color=self.COLORS["accent_green"],
                hover_color=self.COLORS["accent_green"],
                command=cmd
            ).pack(side="left", padx=5, pady=5)
            
        # Evony Analysis section
        evony_frame = ctk.CTkFrame(tab, fg_color=self.COLORS["bg_light"])
        evony_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        ctk.CTkLabel(
            evony_frame, 
            text="🔬 COLLECTIVE ANALYSIS",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=self.COLORS["accent_green"]
        ).pack(anchor="w", padx=10, pady=5)
        
        self.evony_analysis_text = ctk.CTkTextbox(
            evony_frame, height=200,
            fg_color=self.COLORS["bg_dark"],
            text_color=self.COLORS["accent_green"],
            font=("Consolas", 11)
        )
        self.evony_analysis_text.pack(fill="both", expand=True, padx=10, pady=5)
    
    def _create_swf_editor_tab(self):
        """Create the SWF Editor tab with FFDec integration"""
        tab = self.tab_view.tab("🔧 SWF Editor")
        
        # Initialize FFDec
        try:
            self.ffdec = FFDecExtended()
            ffdec_status = "FFDec Available" if self.ffdec.is_available else "FFDec Not Found"
        except:
            self.ffdec = None
            ffdec_status = "FFDec Not Available"
        
        # Create paned layout
        paned = tk.PanedWindow(tab, orient=tk.HORIZONTAL, sashwidth=5,
                                bg=self.COLORS["accent_green"])
        paned.pack(fill="both", expand=True)
        
        # Left: SWF Tree Panel
        left_frame = ctk.CTkFrame(paned, fg_color=self.COLORS["bg_dark"])
        paned.add(left_frame, minsize=280)
        
        self.swf_tree = SWFTreePanel(
            left_frame, ffdec=self.ffdec,
            on_item_select=self._on_swf_item_select,
            on_item_double_click=self._on_swf_item_double_click
        )
        self.swf_tree.pack(fill="both", expand=True)
        
        # Right: Tabbed view for decompiler/assets
        right_frame = ctk.CTkFrame(paned, fg_color=self.COLORS["bg_dark"])
        paned.add(right_frame, minsize=500)
        
        # Sub-tabs for different views
        self.swf_tabs = ctk.CTkTabview(right_frame, fg_color=self.COLORS["bg_medium"])
        self.swf_tabs.pack(fill="both", expand=True, padx=5, pady=5)
        
        self.swf_tabs.add("📜 Decompiler")
        self.swf_tabs.add("🎨 Assets")
        self.swf_tabs.add("📋 Info")
        
        # Decompiler panel
        decompiler_tab = self.swf_tabs.tab("📜 Decompiler")
        self.decompiler_panel = DecompilerPanel(decompiler_tab, ffdec=self.ffdec,
                                                  on_save=self._on_decompiler_save)
        self.decompiler_panel.pack(fill="both", expand=True)
        
        # Asset preview panel
        assets_tab = self.swf_tabs.tab("🎨 Assets")
        self.asset_preview = AssetPreviewPanel(assets_tab, ffdec=self.ffdec,
                                                 on_asset_select=self._on_asset_preview_select)
        self.asset_preview.pack(fill="both", expand=True)
        
        # Info panel
        info_tab = self.swf_tabs.tab("📋 Info")
        self.swf_info_text = ctk.CTkTextbox(info_tab, fg_color=self.COLORS["bg_dark"],
                                             text_color=self.COLORS["accent_green"],
                                             font=("Consolas", 11))
        self.swf_info_text.pack(fill="both", expand=True, padx=5, pady=5)
        self.swf_info_text.insert("1.0", f"SWF Editor Ready\n{ffdec_status}\n\nOpen a SWF file to begin analysis.")
        
        # Toolbar at bottom
        toolbar = ctk.CTkFrame(tab, fg_color=self.COLORS["bg_light"], height=40)
        toolbar.pack(fill="x", padx=5, pady=5)
        toolbar.pack_propagate(False)
        
        ctk.CTkButton(toolbar, text="📂 Open SWF", width=100,
                      fg_color=self.COLORS["accent_green"], text_color="black",
                      command=self._open_swf_file).pack(side="left", padx=5, pady=5)
        ctk.CTkButton(toolbar, text="💾 Save", width=60,
                      fg_color=self.COLORS["bg_dark"],
                      command=self._save_swf).pack(side="left", padx=2)
        ctk.CTkButton(toolbar, text="Export All", width=80,
                      fg_color=self.COLORS["bg_dark"],
                      command=self._export_all_from_swf).pack(side="left", padx=2)
        ctk.CTkButton(toolbar, text="🔧 FFDec GUI", width=90,
                      fg_color=self.COLORS["accent_orange"], text_color="black",
                      command=self._launch_ffdec_gui).pack(side="right", padx=5)
    
    def _on_swf_item_select(self, item: dict):
        """Handle SWF tree item selection"""
        self._log_console(f"Selected: {item.get('text', 'Unknown')}")
    
    def _on_swf_item_double_click(self, item: dict):
        """Handle SWF tree item double-click"""
        tags = item.get('tags', [])
        if 'script' in tags:
            class_name = item.get('text', '').replace('⬢ ', '')
            if hasattr(self, 'swf_tree') and self.swf_tree.current_swf:
                self.decompiler_panel.load_class(self.swf_tree.current_swf, class_name)
                self.swf_tabs.set("📜 Decompiler")
    
    def _on_decompiler_save(self, filepath: str):
        """Handle decompiler save"""
        self._log_console(f"Script saved: {filepath}")
    
    def _on_asset_preview_select(self, asset: dict):
        """Handle asset selection"""
        self._log_console(f"Asset: {asset.get('name', 'Unknown')}")
    
    def _open_swf_file(self):
        """Open SWF file for editing"""
        from tkinter import filedialog
        filepath = filedialog.askopenfilename(
            title="Open SWF File",
            filetypes=[("SWF files", "*.swf"), ("All files", "*.*")]
        )
        if filepath:
            self.swf_tree.load_swf(filepath)
            self.asset_preview.load_swf(filepath)
            self._log_console(f"Opened: {filepath}")
    
    def _save_swf(self):
        """Save modified SWF"""
        self._log_console("Save SWF - not implemented yet")
    
    def _export_all_from_swf(self):
        """Export all content from current SWF"""
        if hasattr(self, 'swf_tree') and self.swf_tree.current_swf:
            self.swf_tree._export_all()
    
    def _launch_ffdec_gui(self):
        """Launch FFDec GUI"""
        if self.ffdec and self.ffdec.is_available:
            swf_path = self.swf_tree.current_swf if hasattr(self, 'swf_tree') else None
            self.ffdec.launch_gui(swf_path)
            self._log_console("Launched FFDec GUI")
        else:
            self._log_console("FFDec not available")
        
    def _create_scripts_tab(self):
        """Create the scripts editor tab"""
        tab = self.tab_view.tab("📜 Scripts")
        
        # Script Editor Panel - using the dedicated component
        self.script_panel = ScriptEditorPanel(tab, on_save=self._on_script_save)
        self.script_panel.pack(fill="both", expand=True, padx=5, pady=5)
    
    def _on_script_save(self, filepath: str):
        """Handle script save callback"""
        self._log_console(f"Script saved: {filepath}")
        
    def _create_assets_tab(self):
        """Create the assets browser tab"""
        tab = self.tab_view.tab("🎨 Assets")
        
        # Asset categories
        cat_frame = ctk.CTkFrame(tab, height=40, fg_color=self.COLORS["bg_light"])
        cat_frame.pack(fill="x", padx=5, pady=5)
        
        categories = ["All", "Images", "Sounds", "Fonts", "Shapes", "Sprites"]
        self.asset_category = ctk.StringVar(value="All")
        
        for cat in categories:
            ctk.CTkRadioButton(
                cat_frame, text=cat, 
                variable=self.asset_category,
                value=cat, 
                fg_color=self.COLORS["accent_green"],
                hover_color=self.COLORS["accent_cyan"],
                command=self._filter_assets
            ).pack(side="left", padx=10, pady=5)
            
        # Asset grid
        self.asset_frame = ctk.CTkScrollableFrame(
            tab, 
            fg_color=self.COLORS["bg_dark"]
        )
        self.asset_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        ctk.CTkLabel(
            self.asset_frame,
            text="Load a SWF to assimilate assets",
            font=ctk.CTkFont(size=14),
            text_color=self.COLORS["text_secondary"]
        ).pack(pady=50)
        
    def _create_crypto_tab(self):
        """Create the crypto tools tab"""
        tab = self.tab_view.tab("🔐 Crypto")
        
        # Add CryptoPanel
        self.crypto_panel = CryptoPanel(tab)
        self.crypto_panel.pack(fill="both", expand=True)
    
    def _create_data_tab(self):
        """Create the data browser tab"""
        tab = self.tab_view.tab("📊 Data")
        
        # Add DataBrowserPanel
        self.data_browser = DataBrowserPanel(tab)
        self.data_browser.pack(fill="both", expand=True)
    
    def _create_re_tools_tab(self):
        """Create the reverse engineering tools tab"""
        tab = self.tab_view.tab("🛠️ RE Tools")
        
        # Add REToolsPanel
        self.re_tools = REToolsPanel(tab, ffdec=self.ffdec if hasattr(self, 'ffdec') else None)
        self.re_tools.pack(fill="both", expand=True)
    
    def _create_search_tab(self):
        """Create the search tab"""
        tab = self.tab_view.tab("🔍 Search")
        
        # Search controls
        search_frame = ctk.CTkFrame(tab, fg_color=self.COLORS["bg_light"])
        search_frame.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkLabel(
            search_frame, 
            text="Search Pattern:",
            text_color=self.COLORS["text_secondary"]
        ).pack(side="left", padx=5)
        
        self.search_entry = ctk.CTkEntry(
            search_frame, width=300,
            fg_color=self.COLORS["bg_dark"],
            border_color=self.COLORS["accent_green"]
        )
        self.search_entry.pack(side="left", padx=5)
        self.search_entry.bind("<Return>", lambda e: self._do_search())
        
        ctk.CTkButton(
            search_frame, text="Scan", width=80,
            fg_color=self.COLORS["accent_green"],
            hover_color=self.COLORS["accent_cyan"],
            command=self._do_search
        ).pack(side="left", padx=5)
        
        # Search options
        opt_frame = ctk.CTkFrame(tab, fg_color=self.COLORS["bg_light"])
        opt_frame.pack(fill="x", padx=10, pady=5)
        
        self.search_scripts = ctk.CTkCheckBox(
            opt_frame, text="Scripts",
            fg_color=self.COLORS["accent_green"],
            hover_color=self.COLORS["accent_cyan"]
        )
        self.search_scripts.pack(side="left", padx=10)
        self.search_scripts.select()
        
        self.search_strings = ctk.CTkCheckBox(
            opt_frame, text="Strings",
            fg_color=self.COLORS["accent_green"]
        )
        self.search_strings.pack(side="left", padx=10)
        
        self.search_case = ctk.CTkCheckBox(
            opt_frame, text="Case Sensitive",
            fg_color=self.COLORS["accent_green"]
        )
        self.search_case.pack(side="left", padx=10)
        
        self.search_regex = ctk.CTkCheckBox(
            opt_frame, text="Regex",
            fg_color=self.COLORS["accent_green"]
        )
        self.search_regex.pack(side="left", padx=10)
        
        # Preset patterns
        preset_frame = ctk.CTkFrame(tab, fg_color=self.COLORS["bg_light"])
        preset_frame.pack(fill="x", padx=10, pady=5)
        
        ctk.CTkLabel(
            preset_frame, 
            text="⬢ Assimilation Presets:",
            text_color=self.COLORS["accent_green"]
        ).pack(side="left", padx=5)
        
        presets = [
            ("SharedObject", "SharedObject|getLocal"),
            ("Network", "URLLoader|URLRequest|send"),
            ("Crypto", "MD5|SHA|encrypt|decrypt"),
            ("Login", "login|password|username"),
            ("Server", "server|serverIp|\\.php"),
        ]
        
        for name, pattern in presets:
            ctk.CTkButton(
                preset_frame, text=name, width=80,
                fg_color=self.COLORS["bg_dark"],
                hover_color=self.COLORS["accent_green"],
                command=lambda p=pattern: self._search_preset(p)
            ).pack(side="left", padx=2)
            
        # Results
        self.search_results = ctk.CTkTextbox(
            tab, 
            font=("Consolas", 10),
            fg_color=self.COLORS["bg_dark"],
            text_color=self.COLORS["accent_green"]
        )
        self.search_results.pack(fill="both", expand=True, padx=10, pady=10)
    
    def _create_bots_tab(self):
        """Create the bots management tab with full RoboEvony-style interface"""
        tab = self.tab_view.tab("🤖 Bots")
        
        # Create sub-tab view for different bot sections
        bot_tabs = ctk.CTkTabview(tab, fg_color=self.COLORS["bg_dark"],
                                   segmented_button_fg_color=self.COLORS["bg_medium"],
                                   segmented_button_selected_color=self.COLORS["accent_green"])
        bot_tabs.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Add sub-tabs
        bot_tabs.add("🏙️ Cities")
        bot_tabs.add("⚔️ Army")
        bot_tabs.add("🦸 Heroes")
        bot_tabs.add("🗺️ Map")
        bot_tabs.add("👥 Accounts")
        bot_tabs.add("🤖 Running")
        
        # Cities tab - Multi-city bot interface
        cities_tab = bot_tabs.tab("🏙️ Cities")
        self.city_panel = CityPanel(
            cities_tab,
            on_city_change=self._on_city_change,
            on_pause=self._on_bot_pause,
            on_refresh=self._on_bot_refresh
        )
        self.city_panel.pack(fill="both", expand=True)
        
        # Army tab - Army deployment with dialog
        army_tab = bot_tabs.tab("⚔️ Army")
        army_frame = ctk.CTkFrame(army_tab, fg_color=self.COLORS["bg_medium"])
        army_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Army toolbar
        army_toolbar = ctk.CTkFrame(army_frame, fg_color=self.COLORS["bg_dark"], height=40)
        army_toolbar.pack(fill="x", padx=5, pady=5)
        army_toolbar.pack_propagate(False)
        
        ctk.CTkLabel(army_toolbar, text="⚔️ ARMY MANAGEMENT",
                     font=ctk.CTkFont(size=14, weight="bold"),
                     text_color=self.COLORS["accent_green"]).pack(side="left", padx=10, pady=5)
        
        ctk.CTkButton(army_toolbar, text="➕ New Army", width=100,
                      fg_color=self.COLORS["accent_green"], text_color="black",
                      command=self._open_army_dialog).pack(side="right", padx=10, pady=5)
        ctk.CTkButton(army_toolbar, text="📋 Load Preset", width=100,
                      fg_color=self.COLORS["bg_light"],
                      command=self._load_army_preset).pack(side="right", padx=5)
        
        # Army list
        army_list_frame = ctk.CTkFrame(army_frame, fg_color=self.COLORS["bg_dark"])
        army_list_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        columns = ("status", "hero", "troops", "target", "eta")
        self.army_tree = ttk.Treeview(army_list_frame, columns=columns, show="headings", height=12)
        self.army_tree.heading("status", text="Status")
        self.army_tree.heading("hero", text="Hero")
        self.army_tree.heading("troops", text="Troops")
        self.army_tree.heading("target", text="Target")
        self.army_tree.heading("eta", text="ETA")
        self.army_tree.column("status", width=80)
        self.army_tree.column("hero", width=120)
        self.army_tree.column("troops", width=100)
        self.army_tree.column("target", width=100)
        self.army_tree.column("eta", width=80)
        self.army_tree.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Add sample armies
        self.army_tree.insert("", "end", values=("Marching", "Napoleon", "50,000", "(245, 248)", "05:32"))
        self.army_tree.insert("", "end", values=("Idle", "Joan of Arc", "25,000", "-", "-"))
        
        # Heroes tab
        heroes_tab = bot_tabs.tab("🦸 Heroes")
        self.hero_panel = HeroPanel(
            heroes_tab,
            on_hero_select=self._on_hero_select,
            on_hero_action=self._on_hero_action
        )
        self.hero_panel.pack(fill="both", expand=True)
        
        # Map tab
        map_tab = bot_tabs.tab("🗺️ Map")
        self.map_panel = MapPanel(
            map_tab,
            on_cell_select=self._on_map_cell_select,
            on_cell_action=self._on_map_cell_action
        )
        self.map_panel.pack(fill="both", expand=True)
        
        # Accounts tab - Original account management
        accounts_tab = bot_tabs.tab("👥 Accounts")
        accounts_paned = tk.PanedWindow(accounts_tab, orient=tk.HORIZONTAL, sashwidth=5,
                                         bg=self.COLORS["accent_green"])
        accounts_paned.pack(fill="both", expand=True)
        
        self.account_table = AccountTablePanel(
            accounts_paned,
            on_select=self._on_account_table_select,
            on_launch=self._launch_bot_with_account
        )
        accounts_paned.add(self.account_table, minsize=400)
        
        self.tor_panel = TorStatusPanel(
            accounts_paned,
            on_new_identity=self._on_tor_new_identity
        )
        accounts_paned.add(self.tor_panel, minsize=300)
        
        # Running bots tab
        running_tab = bot_tabs.tab("🤖 Running")
        self.running_bots_panel = RunningBotsPanel(
            running_tab,
            on_stop=self._on_bot_stopped,
            on_restart=self._on_bot_restarted
        )
        self.running_bots_panel.pack(fill="both", expand=True)
    
    def _on_city_change(self, city: dict):
        """Handle city selection change"""
        self._log_console(f"City changed: {city.get('name', 'Unknown')}")
    
    def _on_bot_pause(self, is_paused: bool):
        """Handle bot pause toggle"""
        status = "paused" if is_paused else "resumed"
        self._log_console(f"Bot {status}")
    
    def _on_bot_refresh(self):
        """Handle bot data refresh"""
        self._log_console("Refreshing bot data...")
    
    def _open_army_dialog(self):
        """Open army creation dialog"""
        ArmyDialog(self, on_dispatch=self._on_army_dispatch)
    
    def _on_army_dispatch(self, army: dict):
        """Handle army dispatch"""
        self._log_console(f"Army dispatched: {army.get('total_troops', 0):,} troops to ({army.get('target_x')}, {army.get('target_y')})")
        # Add to army tree
        if hasattr(self, 'army_tree'):
            self.army_tree.insert("", 0, values=(
                "Marching",
                army.get('hero', 'No Hero'),
                f"{army.get('total_troops', 0):,}",
                f"({army.get('target_x')}, {army.get('target_y')})",
                "--:--"
            ))
    
    def _load_army_preset(self):
        """Load army preset"""
        self._log_console("Loading army presets...")
    
    def _on_hero_select(self, hero: dict):
        """Handle hero selection"""
        self._log_console(f"Hero selected: {hero.get('name', 'Unknown')}")
    
    def _on_hero_action(self, action: str, hero: dict):
        """Handle hero action"""
        self._log_console(f"Hero action: {action} on {hero.get('name', 'Unknown')}")
    
    def _on_map_cell_select(self, x: int, y: int, cell_data: dict):
        """Handle map cell selection"""
        self._log_console(f"Map cell selected: ({x}, {y}) - {cell_data.get('type', 'empty')}")
    
    def _on_map_cell_action(self, action: str, coords: tuple):
        """Handle map cell action"""
        self._log_console(f"Map action: {action} at {coords}")
    
    def _on_account_table_select(self, account: dict):
        """Handle account selection from table"""
        self._log_console(f"Selected: {account.get('email', account.get('username', 'Unknown'))}")
    
    def _on_tor_new_identity(self):
        """Handle Tor new identity request"""
        self._log_console("Tor: New identity requested")
    
    def _on_bot_stopped(self, bot: dict):
        """Handle bot stopped"""
        self._log_console(f"Bot stopped: {bot.get('account', 'Unknown')} (PID: {bot.get('pid')})")
    
    def _on_bot_restarted(self, bot: dict):
        """Handle bot restarted"""
        self._log_console(f"Bot restarted: {bot.get('account', 'Unknown')}")
    
    def _create_protocol_tab(self):
        """Create the protocol analyzer tab"""
        tab = self.tab_view.tab("📡 Protocol")
        
        # Protocol Analyzer Panel
        self.protocol_panel = ProtocolAnalyzerPanel(tab)
        self.protocol_panel.pack(fill="both", expand=True, padx=5, pady=5)
    
    def _create_testing_tab(self):
        """Create the testing suite tab with dual SWF viewer and packet analysis"""
        tab = self.tab_view.tab("🧪 Testing")
        
        # Testing Suite Panel - dual SWF viewer with packet interceptor
        self.testing_panel = TestingSuitePanel(tab)
        self.testing_panel.pack(fill="both", expand=True, padx=5, pady=5)
    
    def _create_tools_hub_tab(self):
        """Create the Tools Hub tab for launching external tools"""
        tab = self.tab_view.tab("🛠️ Tools Hub")
        
        # Tools Hub Panel - central launcher for FlashBrowser, dnSpy, Fiddler, etc.
        self.tools_hub = ToolsHubPanel(tab)
        self.tools_hub.pack(fill="both", expand=True, padx=5, pady=5)
        
    def _create_console_tab(self):
        """Create the console/output tab"""
        tab = self.tab_view.tab("📝 Console")
        
        # Console toolbar
        console_toolbar = ctk.CTkFrame(tab, height=35,
                                        fg_color=self.COLORS["bg_light"])
        console_toolbar.pack(fill="x")
        
        ctk.CTkButton(
            console_toolbar, text="Clear", width=60,
            fg_color=self.COLORS["bg_dark"],
            hover_color=self.COLORS["accent_green"],
            command=self._clear_console
        ).pack(side="left", padx=5, pady=5)
        
        ctk.CTkButton(
            console_toolbar, text="Save Log", width=80,
            fg_color=self.COLORS["bg_dark"],
            hover_color=self.COLORS["accent_green"],
            command=self._save_console_log
        ).pack(side="left", padx=5, pady=5)
        
        # Console output
        self.console_output = ctk.CTkTextbox(
            tab, 
            font=("Consolas", 10),
            fg_color=self.COLORS["bg_dark"],
            text_color=self.COLORS["accent_green"],
            state="disabled"
        )
        self.console_output.pack(fill="both", expand=True, padx=5, pady=5)
        
    def _create_right_panel(self):
        """Create the right panel with SOL manager and properties"""
        # SOL Manager Panel - using the dedicated component
        self.sol_panel = SOLManagerPanel(
            self.right_panel,
            sol_manager=self.sol_manager,
            on_account_select=self._on_sol_select_account,
            on_launch=self._launch_bot_with_account
        )
        self.sol_panel.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Properties section
        prop_frame = ctk.CTkFrame(self.right_panel, fg_color=self.COLORS["bg_light"])
        prop_frame.pack(fill="x", padx=5, pady=5)
        
        ctk.CTkLabel(
            prop_frame, 
            text="📊 TELEMETRY",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=self.COLORS["accent_green"]
        ).pack(anchor="w", padx=5, pady=5)
        
        self.properties_text = ctk.CTkTextbox(
            prop_frame, height=150,
            fg_color=self.COLORS["bg_dark"],
            text_color=self.COLORS["accent_green"]
        )
        self.properties_text.pack(fill="x", padx=5, pady=5)
        
    def _create_status_bar(self):
        """Create the status bar"""
        self.status_bar = ctk.CTkFrame(
            self, height=25, corner_radius=0,
            fg_color=self.COLORS["bg_dark"]
        )
        self.status_bar.pack(fill="x", side="bottom")
        self.status_bar.pack_propagate(False)
        
        # Borg icon
        ctk.CTkLabel(
            self.status_bar,
            text="⬢",
            text_color=self.COLORS["accent_green"]
        ).pack(side="left", padx=5)
        
        self.status_label = ctk.CTkLabel(
            self.status_bar, 
            text="Ready",
            font=ctk.CTkFont(size=11),
            text_color=self.COLORS["text_secondary"]
        )
        self.status_label.pack(side="left", padx=5)
        
        # Right side status items
        self.memory_label = ctk.CTkLabel(
            self.status_bar, text="",
            font=ctk.CTkFont(size=11),
            text_color=self.COLORS["text_secondary"]
        )
        self.memory_label.pack(side="right", padx=10)
        
        self.file_label = ctk.CTkLabel(
            self.status_bar, 
            text="No target loaded",
            font=ctk.CTkFont(size=11),
            text_color=self.COLORS["text_secondary"]
        )
        self.file_label.pack(side="right", padx=10)
        
    # ========== Menu Methods ==========
    
    def _show_file_menu(self):
        self._create_dropdown_menu([
            ("New Project", "Ctrl+N", self._new_project),
            ("Open Project...", "Ctrl+Shift+O", self._open_project),
            ("Open SWF...", "Ctrl+O", self._open_swf),
            ("-", None, None),
            ("Save", "Ctrl+S", self._save_project),
            ("Save As...", "Ctrl+Shift+S", self._save_project_as),
            ("-", None, None),
            ("Recent Projects", "→", self._show_recent),
            ("-", None, None),
            ("Settings...", None, self._show_settings),
            ("Exit", "Alt+F4", self.quit),
        ], x_offset=10)
        
    def _show_edit_menu(self):
        self._create_dropdown_menu([
            ("Undo", "Ctrl+Z", None),
            ("Redo", "Ctrl+Y", None),
            ("-", None, None),
            ("Cut", "Ctrl+X", None),
            ("Copy", "Ctrl+C", None),
            ("Paste", "Ctrl+V", None),
            ("-", None, None),
            ("Find...", "Ctrl+F", self._show_find),
            ("Replace...", "Ctrl+H", self._show_replace),
        ], x_offset=70)
        
    def _show_view_menu(self):
        self._create_dropdown_menu([
            ("Project Explorer", None, lambda: None),
            ("SOL Manager", None, self._show_sol_manager),
            ("Console", None, lambda: self.tab_view.set("📝 Console")),
            ("-", None, None),
            ("🎨 Theme Customization...", None, self._show_theme_dialog),
            ("-", None, None),
            ("Borg Dark", None, lambda: self._set_theme("Borg Dark")),
            ("RoboEvony Dark", None, lambda: self._set_theme("RoboEvony Dark")),
            ("RoboEvony Gold", None, lambda: self._set_theme("RoboEvony Gold")),
            ("SOL Manager", None, lambda: self._set_theme("SOL Manager")),
        ], x_offset=130)
    
    def _show_theme_dialog(self):
        """Open theme customization dialog"""
        ThemeDialog(self, on_apply=self._on_theme_change)
    
    def _set_theme(self, theme_name: str):
        """Set theme by name"""
        try:
            self.theme_manager.set_theme(theme_name)
            self._log_console(f"Theme changed to: {theme_name}")
        except ValueError as e:
            self._log_console(f"Theme error: {e}")
    
    def _on_theme_change(self, theme):
        """Handle theme change - refresh UI colors"""
        self._init_colors()
        self._log_console(f"⬢ Theme applied: {theme.name}")
        
    def _show_tools_menu(self):
        self._create_dropdown_menu([
            ("Open FFDec", "F2", self._open_ffdec),
            ("Open Ruffle", None, self._open_ruffle),
            ("-", None, None),
            ("Extract All Scripts", None, self._export_all_scripts),
            ("Extract All Images", None, self._export_all_images),
            ("Batch Decompile...", None, self._batch_decompile),
            ("-", None, None),
            ("SWF Analyzer", None, self._analyze_swf),
            ("Protocol Sniffer", None, self._protocol_sniffer),
            ("-", None, None),
            ("Configure Tools...", None, self._configure_tools),
        ], x_offset=190)
        
    def _show_evony_menu(self):
        self._create_dropdown_menu([
            ("⬢ Find SharedObjects", None, self._find_sharedobjects),
            ("🔑 Extract Accounts", None, self._extract_accounts),
            ("🌐 Find Network Calls", None, self._find_network_calls),
            ("-", None, None),
            ("⚡ Quick Patches...", None, self._quick_patches),
            ("🔧 Server URL Patch", None, self._patch_server_url),
            ("🔓 Disable Version Check", None, self._disable_version_check),
            ("-", None, None),
            ("📊 Evony Class Browser", None, self._evony_class_browser),
            ("📖 Protocol Documentation", None, self._show_protocol_docs),
            ("-", None, None),
            ("🤖 Bot Script Editor", None, self._show_script_editor),
            ("⬢ Borg Mode", None, self._borg_mode),
        ], x_offset=250)
        
    def _show_help_menu(self):
        self._create_dropdown_menu([
            ("Documentation", None, self._show_docs),
            ("FFDec Help", None, self._ffdec_help),
            ("-", None, None),
            ("GitHub Repository", None, lambda: webbrowser.open(self.GITHUB)),
            ("-", None, None),
            ("About Svony Studio", None, self._show_about),
        ], x_offset=310)
        
    def _create_dropdown_menu(self, items, x_offset=10):
        """Create a dropdown menu"""
        menu = ctk.CTkToplevel(self)
        menu.title("")
        menu.geometry(f"250x{len(items) * 30 + 20}+{self.winfo_x() + x_offset}+{self.winfo_y() + 120}")
        menu.transient(self)
        menu.grab_set()
        menu.overrideredirect(True)
        menu.configure(fg_color=self.COLORS["bg_medium"])
        
        for text, shortcut, command in items:
            if text == "-":
                sep = ctk.CTkFrame(menu, height=1, fg_color=self.COLORS["accent_green"])
                sep.pack(fill="x", padx=10, pady=5)
            else:
                frame = ctk.CTkFrame(menu, fg_color="transparent")
                frame.pack(fill="x")
                
                btn = ctk.CTkButton(
                    frame, text=text, anchor="w",
                    fg_color="transparent", 
                    hover_color=self.COLORS["bg_light"],
                    text_color=self.COLORS["text_primary"],
                    command=lambda c=command, m=menu: (m.destroy(), c() if c else None)
                )
                btn.pack(side="left", fill="x", expand=True)
                
                if shortcut:
                    ctk.CTkLabel(
                        frame, text=shortcut,
                        text_color=self.COLORS["text_secondary"]
                    ).pack(side="right", padx=10)
                    
        menu.bind("<FocusOut>", lambda e: menu.destroy())
        
    # ========== Action Methods ==========
    
    def _borg_mode(self):
        """Activate Borg Mode - full assimilation workflow"""
        self._log_console("\n⬢ BORG MODE ACTIVATED ⬢")
        self._log_console("Initiating full assimilation protocol...")
        self._log_console("")
        
        if not self.current_swf:
            messagebox.showinfo(
                "Borg Mode", 
                "Load a target SWF first.\n\nResistance is futile."
            )
            return
            
        # Run all analysis
        self._update_status("Assimilating target...")
        self._log_console("Step 1: Scanning SharedObjects...")
        self._find_sharedobjects()
        
        self._log_console("Step 2: Extracting network endpoints...")
        self._find_network_calls()
        
        self._log_console("Step 3: Locating authentication...")
        self._search_preset("login|password|auth")
        
        self._log_console("")
        self._log_console("⬢ ASSIMILATION COMPLETE ⬢")
        self._update_status("Assimilation complete. Resistance was futile.")
        
    def _open_swf(self):
        """Open a SWF file"""
        filepath = filedialog.askopenfilename(
            title="Select Target for Assimilation",
            filetypes=[
                ("SWF files", "*.swf"),
                ("All files", "*.*")
            ],
            initialdir=self.config.get("last_directory", "")
        )
        
        if filepath:
            self._load_swf(filepath)
            
    def _load_swf(self, filepath):
        """Load a SWF file"""
        self.current_swf = filepath
        self.config.set("last_directory", os.path.dirname(filepath))
        
        # Update UI
        self.file_label.configure(text=os.path.basename(filepath))
        self._update_status(f"Assimilating {os.path.basename(filepath)}...")
        
        # Analyze SWF in background
        threading.Thread(target=self._analyze_swf_async, args=(filepath,)).start()
        
    def _analyze_swf_async(self, filepath):
        """Analyze SWF file asynchronously"""
        try:
            info = self.swftools.get_swf_info(filepath)
            self.after(0, lambda: self._update_swf_info(info))
            self.after(0, lambda: self._update_status("Target assimilated successfully"))
        except Exception as e:
            self.after(0, lambda: self._log_console(f"Assimilation error: {e}"))
            
    def _update_swf_info(self, info):
        """Update SWF info labels"""
        for key, label in self.swf_info_labels.items():
            label.configure(text=info.get(key, "-"))
            
    def _open_ffdec(self):
        """Open FFDec GUI"""
        try:
            if self.current_swf:
                self.ffdec.launch_gui(self.current_swf)
            else:
                self.ffdec.launch_gui()
            self._update_status("FFDec collective node activated")
        except FileNotFoundError:
            messagebox.showerror(
                "FFDec Not Found",
                "FFDec is not installed or not configured.\n\n"
                "Configure the path in Settings > Tools."
            )
            
    def _run_swf(self):
        """Run current SWF"""
        if not self.current_swf:
            messagebox.showwarning("No Target", "Load a target SWF first")
            return
            
        runner = self.player_var.get()
        self._log_console(f"Executing target in {runner}...")
        
        try:
            if runner == "Ruffle":
                self._open_ruffle()
            else:
                os.startfile(self.current_swf)
            self._update_status(f"Target executing in {runner}")
        except Exception as e:
            messagebox.showerror("Error", f"Execution failed: {e}")
            
    def _scan_sols(self):
        """Scan for SOL files"""
        self._update_status("Scanning for drones to assimilate...")
        self.sol_panel.scan()
        self.accounts = self.sol_panel.accounts
        self._update_status(f"Assimilated {len(self.accounts)} drones")
        self._log_console(f"Found {len(self.accounts)} accounts in the Collective")
    
    def _on_sol_select_account(self, account: dict):
        """Handle SOL account selection from panel"""
        username = account.get("username", "Unknown")
        server = account.get("server", "?")
        self._log_console(f"Selected account: {username} on {server}")
        self._update_properties(account)
        
    def _log_console(self, message):
        """Log message to console"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.console_output.configure(state="normal")
        self.console_output.insert("end", f"[{timestamp}] {message}\n")
        self.console_output.configure(state="disabled")
        self.console_output.see("end")
        
    def _update_status(self, message):
        """Update status bar"""
        self.status_label.configure(text=message)
        self._log_console(message)
        
    def _clear_console(self):
        """Clear console output"""
        self.console_output.configure(state="normal")
        self.console_output.delete("1.0", "end")
        self.console_output.insert("1.0", self._get_ascii_banner())
        self.console_output.configure(state="disabled")
        
    def _add_tooltip(self, widget, text):
        """Add tooltip to widget"""
        def show_tooltip(event):
            tooltip = tk.Toplevel(widget)
            tooltip.wm_overrideredirect(True)
            tooltip.wm_geometry(f"+{event.x_root+10}+{event.y_root+10}")
            tooltip.configure(bg=self.COLORS["accent_green"])
            
            label = tk.Label(
                tooltip, text=text,
                background=self.COLORS["bg_dark"],
                foreground=self.COLORS["accent_green"],
                relief="solid", borderwidth=1,
                font=("Consolas", 9)
            )
            label.pack()
            
            tooltip.after(2000, tooltip.destroy)
            widget.tooltip = tooltip
            
        def hide_tooltip(event):
            if hasattr(widget, 'tooltip'):
                try:
                    widget.tooltip.destroy()
                except:
                    pass
                    
        widget.bind("<Enter>", show_tooltip)
        widget.bind("<Leave>", hide_tooltip)
        
    def _show_about(self):
        """Show about dialog"""
        about = ctk.CTkToplevel(self)
        about.title(f"About {self.APP_NAME}")
        about.geometry("500x400")
        about.transient(self)
        about.grab_set()
        
        about.configure(fg_color=self.COLORS["bg_dark"])
        
        # Logo
        ctk.CTkLabel(
            about,
            text="⬢",
            font=ctk.CTkFont(size=72),
            text_color=self.COLORS["accent_green"]
        ).pack(pady=20)
        
        ctk.CTkLabel(
            about,
            text=f"{self.APP_NAME}",
            font=ctk.CTkFont(size=28, weight="bold"),
            text_color=self.COLORS["accent_green"]
        ).pack()
        
        ctk.CTkLabel(
            about,
            text=f"Version {self.VERSION}",
            text_color=self.COLORS["text_secondary"]
        ).pack()
        
        ctk.CTkLabel(
            about,
            text=f'"{self.TAGLINE}"',
            font=ctk.CTkFont(slant="italic"),
            text_color=self.COLORS["accent_cyan"]
        ).pack(pady=10)
        
        ctk.CTkLabel(
            about,
            text=f"Created by: {self.AUTHOR}",
            text_color=self.COLORS["text_primary"]
        ).pack(pady=5)
        
        ctk.CTkLabel(
            about,
            text="Evony Age II - Client & Bot Development Environment",
            text_color=self.COLORS["text_secondary"]
        ).pack(pady=10)
        
        ctk.CTkButton(
            about,
            text="GitHub",
            fg_color=self.COLORS["accent_green"],
            hover_color=self.COLORS["accent_cyan"],
            command=lambda: webbrowser.open(self.GITHUB)
        ).pack(pady=10)
        
        ctk.CTkButton(
            about,
            text="Close",
            fg_color=self.COLORS["bg_light"],
            command=about.destroy
        ).pack(pady=5)
        
    def _on_close(self):
        """Handle window close"""
        if self.modified:
            if not messagebox.askyesno(
                "Unsaved Changes",
                "You have unsaved changes. Exit anyway?"
            ):
                return
                
        self.config.save()
        self.quit()
        
    # ========== Implemented Methods ==========
    
    def _new_project(self):
        """Create a new project using Project Wizard"""
        def on_project_created(project_file):
            self._load_project(project_file)
        
        ProjectWizard(self, on_complete=on_project_created)
    
    def _open_project(self):
        """Open an existing project"""
        filepath = filedialog.askopenfilename(
            title="Open Project",
            filetypes=[("Svony Projects", "*.svony"), ("All files", "*.*")]
        )
        if filepath:
            self._load_project(filepath)
    
    def _save_project(self):
        """Save current project"""
        if self.project:
            self.project.save()
            self._log_console("Project saved")
            self._update_status("Project saved")
            self.modified = False
    
    def _save_project_as(self):
        """Save project with new name"""
        if self.project:
            filepath = filedialog.asksaveasfilename(
                title="Save Project As",
                defaultextension=".svony",
                filetypes=[("Svony Projects", "*.svony")]
            )
            if filepath:
                self.project.path = os.path.dirname(filepath)
                self.project.save()
                self._log_console(f"Project saved to {filepath}")
    
    def _load_project(self, path):
        """Load project from file"""
        try:
            self.project = SvonyProject(path)
            self.config.add_recent_project(path)
            self._refresh_project_tree()
            self._log_console(f"Loaded project: {self.project.name}")
            self._update_status(f"Project '{self.project.name}' loaded")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load project: {e}")
    
    def _show_recent(self):
        """Show recent projects menu"""
        recent = self.config.get_recent_projects()
        if not recent:
            messagebox.showinfo("Recent Projects", "No recent projects")
            return
        items = [(os.path.basename(p), None, lambda p=p: self._load_project(p)) for p in recent[:10]]
        self._create_dropdown_menu(items, x_offset=100)
    
    def _show_settings(self):
        """Show settings dialog using SettingsDialog component"""
        pm = get_path_manager()
        SettingsDialog(self, self.config, path_manager=pm)
    
    def _show_find(self):
        """Show find dialog"""
        self.tab_view.set("🔍 Search")
        self.search_entry.focus()
    
    def _show_replace(self):
        """Show find/replace - focus search tab"""
        self._show_find()
    
    def _refresh_project_tree(self):
        """Refresh the project tree view"""
        self.project_tree.delete(*self.project_tree.get_children())
        if self.project and self.project.path:
            root = self.project_tree.insert("", "end", text=f"⬢ {self.project.name}", open=True)
            for swf in self.project.swf_files:
                self.project_tree.insert(root, "end", text=f"📦 {os.path.basename(swf)}")
    
    def _filter_project_tree(self, event):
        """Filter project tree by search"""
        query = self.project_search.get().lower()
        if not query:
            # Show all items if no query
            self._populate_project_tree()
            return
        
        # Get all items and filter
        def filter_tree(parent=""):
            for item_id in self.project_tree.get_children(parent):
                item = self.project_tree.item(item_id)
                text = item.get('text', '').lower()
                
                # Check if item matches query
                if query in text:
                    # Show matching items
                    self.project_tree.item(item_id, open=True)
                else:
                    # Check children
                    has_matching_child = False
                    for child_id in self.project_tree.get_children(item_id):
                        child = self.project_tree.item(child_id)
                        if query in child.get('text', '').lower():
                            has_matching_child = True
                            break
                    
                    if not has_matching_child:
                        # Hide non-matching items without matching children
                        pass  # TreeView doesn't support hiding, so we just don't expand
                
                # Recurse into children
                filter_tree(item_id)
        
        filter_tree()
        self._log_console(f"Filtering for: {query}")
    
    def _on_tree_double_click(self, event):
        """Handle double-click on tree item to open it"""
        selection = self.project_tree.selection()
        if not selection:
            return
        
        item = self.project_tree.item(selection[0])
        item_text = item.get('text', '')
        self._log_console(f"Opening: {item_text}")
        
        # Determine item type and take appropriate action
        if '📦' in item_text or item_text.endswith('.swf'):
            # SWF file - open in SWF Editor
            swf_name = item_text.replace('📦 ', '').strip()
            if self.project and self.project.swf_files:
                for swf_path in self.project.swf_files:
                    if swf_name in swf_path:
                        self._load_swf(swf_path)
                        self.tab_view.set("🔧 SWF Editor")
                        if hasattr(self, 'swf_tree'):
                            self.swf_tree.load_swf(swf_path)
                        break
        elif '📜' in item_text or item_text.endswith('.as'):
            # ActionScript file - open in Scripts tab
            self.tab_view.set("📜 Scripts")
        elif '🖼️' in item_text:
            # Image - open in Assets tab
            self.tab_view.set("🎨 Assets")
        elif '⬢' in item_text:
            # AS3 class - open in decompiler
            if hasattr(self, 'decompiler_panel') and hasattr(self, 'swf_tree') and self.swf_tree.current_swf:
                class_name = item_text.replace('⬢ ', '').strip()
                self.decompiler_panel.load_class(self.swf_tree.current_swf, class_name)
                self.tab_view.set("🔧 SWF Editor")
    
    def _on_tree_right_click(self, event):
        """Show context menu on right-click"""
        # Select item under cursor
        item_id = self.project_tree.identify_row(event.y)
        if item_id:
            self.project_tree.selection_set(item_id)
        
        selection = self.project_tree.selection()
        if not selection:
            return
        
        item = self.project_tree.item(selection[0])
        item_text = item.get('text', '')
        
        # Create context menu
        menu = tk.Menu(self, tearoff=0)
        menu.configure(bg=self.COLORS["bg_medium"], fg=self.COLORS["text_primary"])
        
        # Common actions
        menu.add_command(label="Open", command=lambda: self._on_tree_double_click(event))
        menu.add_separator()
        
        # Type-specific actions
        if '📦' in item_text or item_text.endswith('.swf'):
            menu.add_command(label="Open in SWF Editor", 
                            command=lambda: self._on_tree_double_click(event))
            menu.add_command(label="Export All", 
                            command=self._export_all_from_swf)
            menu.add_command(label="Deobfuscate", 
                            command=self._deobfuscate_swf)
            menu.add_separator()
            menu.add_command(label="Open in FFDec GUI", 
                            command=self._launch_ffdec_gui)
        elif '📜' in item_text or '⬢' in item_text:
            menu.add_command(label="Decompile", 
                            command=lambda: self._on_tree_double_click(event))
            menu.add_command(label="Export Script", 
                            command=lambda: self._log_console("Export script..."))
        elif '🖼️' in item_text:
            menu.add_command(label="Export Image", 
                            command=lambda: self._log_console("Export image..."))
            menu.add_command(label="Replace Image", 
                            command=lambda: self._log_console("Replace image..."))
        
        menu.add_separator()
        menu.add_command(label="Properties", 
                        command=lambda: self._log_console(f"Properties: {item_text}"))
        
        # Show menu at cursor position
        menu.post(event.x_root, event.y_root)
    
    def _on_script_select(self, event=None):
        """Load selected script into editor - delegated to panel"""
        pass  # Handled by ScriptEditorPanel
    
    def _save_script(self):
        """Save current script - delegated to panel"""
        if hasattr(self, 'script_panel'):
            self.script_panel.save_script()
    
    def _copy_script(self):
        """Copy script to clipboard"""
        if hasattr(self, 'script_panel'):
            content = self.script_panel.get_content()
            self.clipboard_clear()
            self.clipboard_append(content)
            self._log_console("Script copied to clipboard")
    
    def _update_properties(self, data: dict):
        """Update properties panel with data"""
        if hasattr(self, 'properties_text'):
            self.properties_text.delete("1.0", "end")
            for key, value in data.items():
                self.properties_text.insert("end", f"{key}: {value}\n")
    
    def _filter_assets(self):
        """Filter assets by category"""
        category = self.asset_category.get()
        
        # If we have the asset preview panel, use its filter
        if hasattr(self, 'asset_preview'):
            # Map category names to asset types
            type_map = {
                "All": "all",
                "Images": "images", 
                "Sounds": "sounds",
                "Fonts": "fonts",
                "Shapes": "shapes",
                "Sprites": "sprites",
            }
            asset_type = type_map.get(category, "all")
            self.asset_preview.asset_type.set(category)
            self.asset_preview._filter_assets()
        
        # Update the asset list in the Assets tab
        if hasattr(self, 'asset_list'):
            self.asset_list.delete(0, tk.END)
            
            # Get assets from current SWF if loaded
            if hasattr(self, 'asset_preview') and self.asset_preview.assets:
                for asset_type, assets in self.asset_preview.assets.items():
                    if category == "All" or category.lower().startswith(asset_type.rstrip('s')):
                        for asset in assets:
                            icon = {"images": "🖼️", "sounds": "🔊", "shapes": "🔷", 
                                   "fonts": "🔤", "sprites": "🎬"}.get(asset_type, "📄")
                            self.asset_list.insert(tk.END, f"{icon} {asset.get('name', 'Unknown')}")
        
        self._log_console(f"Filtering assets: {category}")
    
    def _do_search(self):
        """Execute search using CodeSearchEngine"""
        query = self.search_entry.get()
        if not query:
            return
        
        self.search_results.delete("1.0", "end")
        self.search_results.insert("1.0", f"Searching for: {query}\n\n")
        
        if self.project and self.project.path:
            search_engine = get_search_engine()
            search_engine.search_dirs = [Path(self.project.path)]
            
            self._log_console(f"Searching project for: {query}")
            
            def do_search():
                results = search_engine.search_text(query, self.project.path)
                self.after(0, lambda: self._display_search_results(results))
            
            threading.Thread(target=do_search).start()
        elif self.current_swf:
            self._log_console(f"Searching SWF for: {query}")
            self.search_results.insert("end", "Export scripts first to search code.\n")
        else:
            self.search_results.insert("end", "Load a project or SWF file first.\n")
    
    def _display_search_results(self, results):
        """Display search results in the search panel"""
        self.search_results.delete("1.0", "end")
        if not results:
            self.search_results.insert("1.0", "No results found.\n")
            return
        
        self.search_results.insert("1.0", f"Found {len(results)} matches:\n\n")
        for r in results[:100]:
            self.search_results.insert("end", f"📄 {os.path.basename(r.file_path)}:{r.line_number}\n")
            self.search_results.insert("end", f"   {r.line_content.strip()}\n\n")
    
    def _search_preset(self, pattern): 
        self.search_entry.delete(0, tk.END)
        self.search_entry.insert(0, pattern)
        self._do_search()
    
    def _save_console_log(self):
        """Save console log to file"""
        filepath = filedialog.asksaveasfilename(
            title="Save Console Log",
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt")]
        )
        if filepath:
            content = self.console_output.get("1.0", "end")
            with open(filepath, "w") as f:
                f.write(content)
            self._log_console(f"Log saved to {filepath}")
    
    def _reload_swf(self):
        """Reload current SWF"""
        if self.current_swf:
            self._load_swf(self.current_swf)
    
    def _analyze_swf(self):
        """Deep analysis of current SWF"""
        if not self.current_swf:
            messagebox.showwarning("No Target", "Load a SWF file first")
            return
        self._log_console("Starting deep analysis...")
        threading.Thread(target=self._analyze_swf_async, args=(self.current_swf,)).start()
    
    def _show_sol_manager(self):
        """Focus on SOL manager panel"""
        self._scan_sols()
    
    def _show_script_editor(self):
        """Switch to scripts tab"""
        self.tab_view.set("📜 Scripts")
    
    def _show_asset_browser(self):
        """Switch to assets tab"""
        self.tab_view.set("🎨 Assets")
    
    def _find_sharedobjects(self): 
        """Find SharedObject references in SWF"""
        self._log_console("Scanning for SharedObject references...")
        self._search_preset("SharedObject|getLocal")
    
    def _find_network_calls(self):
        """Find network calls in SWF"""
        self._log_console("Scanning for network endpoints...")
        self._search_preset("URLLoader|URLRequest|send")
    
    def _find_crypto_patterns(self):
        """Find encryption/decryption patterns in SWF"""
        self._log_console("Scanning for crypto patterns...")
        self._search_preset("MD5|SHA|AES|Blowfish|encrypt|decrypt|XOR|0xAA|cipher|hash")
    
    def _open_ruffle(self):
        """Open current SWF in Ruffle"""
        ruffle_path = self.config.get("ruffle_path")
        if ruffle_path and os.path.exists(ruffle_path):
            if self.current_swf:
                subprocess.Popen([ruffle_path, self.current_swf])
        else:
            messagebox.showinfo("Ruffle", "Configure Ruffle path in Settings")
    
    def _export_all_scripts(self):
        """Export all scripts from SWF"""
        if not self.current_swf:
            messagebox.showwarning("No Target", "Load a SWF file first")
            return
        output_dir = filedialog.askdirectory(title="Select Export Directory")
        if output_dir:
            self._log_console(f"Exporting scripts to {output_dir}")
            result = self.ffdec.export_scripts(self.current_swf, output_dir)
            self._log_console(f"Export complete: {result.returncode == 0}")
    
    def _export_all_images(self):
        """Export all images from SWF"""
        if not self.current_swf:
            messagebox.showwarning("No Target", "Load a SWF file first")
            return
        output_dir = filedialog.askdirectory(title="Select Export Directory")
        if output_dir:
            self._log_console(f"Exporting images to {output_dir}")
            result = self.ffdec.export_images(self.current_swf, output_dir)
            self._log_console(f"Export complete: {result.returncode == 0}")
    
    def _export_all_sounds(self):
        """Export all sounds from SWF"""
        if not self.current_swf:
            messagebox.showwarning("No Target", "Load a SWF file first")
            return
        output_dir = filedialog.askdirectory(title="Select Export Directory")
        if output_dir:
            self._log_console(f"Exporting sounds to {output_dir}")
            result = self.ffdec.export_sounds(self.current_swf, output_dir)
            self._log_console(f"Export complete")
    
    def _deobfuscate_swf(self):
        """Deobfuscate current SWF using FFDec"""
        if not self.current_swf:
            messagebox.showwarning("No SWF", "Load a SWF file first")
            return
        
        if not hasattr(self, 'ffdec') or not self.ffdec or not self.ffdec.is_available:
            messagebox.showerror("FFDec Required", "FFDec is not available. Install from https://github.com/jindrapetrik/jpexs-decompiler")
            return
        
        output_path = filedialog.asksaveasfilename(
            title="Save Deobfuscated SWF",
            defaultextension=".swf",
            initialfile=Path(self.current_swf).stem + "_deobfuscated.swf",
            filetypes=[("SWF files", "*.swf")]
        )
        
        if output_path:
            self._log_console("Running deobfuscation...")
            
            def do_deobfuscate():
                try:
                    # Use FFDec deobfuscation
                    result = self.ffdec._run(["-deobfuscate", "max", self.current_swf, output_path], timeout=600)
                    if result.returncode == 0:
                        self.after(0, lambda: self._log_console(f"Deobfuscation complete: {output_path}"))
                        self.after(0, lambda: messagebox.showinfo("Success", f"Deobfuscated SWF saved to:\n{output_path}"))
                    else:
                        self.after(0, lambda: self._log_console(f"Deobfuscation failed: {result.stderr[:200]}"))
                except Exception as e:
                    self.after(0, lambda: self._log_console(f"Deobfuscation error: {str(e)}"))
            
            import threading
            threading.Thread(target=do_deobfuscate, daemon=True).start()
    
    def _batch_decompile(self):
        """Batch decompile multiple SWFs"""
        if not hasattr(self, 'ffdec') or not self.ffdec or not self.ffdec.is_available:
            messagebox.showerror("FFDec Required", "FFDec is not available")
            return
        
        files = filedialog.askopenfilenames(
            title="Select SWF Files",
            filetypes=[("SWF files", "*.swf")]
        )
        
        if not files:
            return
        
        output_dir = filedialog.askdirectory(title="Select Output Directory")
        if not output_dir:
            return
        
        self._log_console(f"Batch processing {len(files)} files...")
        
        def do_batch():
            success_count = 0
            for i, swf_file in enumerate(files):
                try:
                    swf_name = Path(swf_file).stem
                    swf_output = Path(output_dir) / swf_name
                    swf_output.mkdir(exist_ok=True)
                    
                    self.after(0, lambda f=swf_name, n=i+1, t=len(files): 
                               self._log_console(f"Processing [{n}/{t}]: {f}"))
                    
                    if self.ffdec.export_all(swf_file, str(swf_output)):
                        success_count += 1
                except Exception as e:
                    self.after(0, lambda f=swf_file, e=e: 
                               self._log_console(f"Error processing {Path(f).name}: {str(e)[:50]}"))
            
            self.after(0, lambda: self._log_console(
                f"Batch complete: {success_count}/{len(files)} successful"))
            self.after(0, lambda: messagebox.showinfo("Batch Complete", 
                f"Processed {success_count}/{len(files)} files\nOutput: {output_dir}"))
        
        import threading
        threading.Thread(target=do_batch, daemon=True).start()
    
    def _protocol_sniffer(self):
        """Launch protocol sniffer dialog"""
        dialog = ctk.CTkToplevel(self)
        dialog.title("Protocol Sniffer")
        dialog.geometry("600x500")
        dialog.transient(self)
        dialog.configure(fg_color=self.COLORS["bg_dark"])
        
        # Header
        ctk.CTkLabel(dialog, text="📡 PROTOCOL SNIFFER",
                     font=ctk.CTkFont(size=18, weight="bold"),
                     text_color=self.COLORS["accent_green"]).pack(pady=10)
        
        # Connection settings
        settings_frame = ctk.CTkFrame(dialog, fg_color=self.COLORS["bg_light"])
        settings_frame.pack(fill="x", padx=10, pady=5)
        
        ctk.CTkLabel(settings_frame, text="Target Host:").pack(side="left", padx=5)
        host_entry = ctk.CTkEntry(settings_frame, width=200, placeholder_text="game.evony.com")
        host_entry.pack(side="left", padx=5)
        
        ctk.CTkLabel(settings_frame, text="Port:").pack(side="left", padx=5)
        port_entry = ctk.CTkEntry(settings_frame, width=60, placeholder_text="443")
        port_entry.pack(side="left", padx=5)
        
        # Buttons
        btn_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        btn_frame.pack(fill="x", padx=10, pady=5)
        
        capture_btn = ctk.CTkButton(btn_frame, text="▶ Start Capture",
                                     fg_color=self.COLORS["accent_green"], text_color="black")
        capture_btn.pack(side="left", padx=5)
        
        ctk.CTkButton(btn_frame, text="⏹ Stop",
                      fg_color=self.COLORS["bg_light"]).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="💾 Export",
                      fg_color=self.COLORS["bg_light"]).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="🗑 Clear",
                      fg_color=self.COLORS["bg_light"]).pack(side="left", padx=5)
        
        # Packet list
        packet_frame = ctk.CTkFrame(dialog, fg_color=self.COLORS["bg_medium"])
        packet_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        columns = ("time", "direction", "type", "size")
        packet_tree = ttk.Treeview(packet_frame, columns=columns, show="headings", height=10)
        packet_tree.heading("time", text="Time")
        packet_tree.heading("direction", text="Dir")
        packet_tree.heading("type", text="Type")
        packet_tree.heading("size", text="Size")
        packet_tree.column("time", width=100)
        packet_tree.column("direction", width=50)
        packet_tree.column("type", width=200)
        packet_tree.column("size", width=80)
        packet_tree.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Packet detail
        detail_text = ctk.CTkTextbox(dialog, height=150, fg_color=self.COLORS["bg_dark"],
                                      text_color=self.COLORS["accent_green"])
        detail_text.pack(fill="x", padx=10, pady=5)
        detail_text.insert("1.0", "Select a packet to view details...\n\nNote: Full protocol capture requires proxy configuration.")
        
        self._log_console("Protocol sniffer opened")
    
    def _configure_tools(self):
        """Open tools configuration"""
        self._show_settings()
    
    def _extract_accounts(self): 
        self._scan_sols()
    
    def _quick_patches(self):
        """Show quick patches dialog"""
        if not self.current_swf:
            messagebox.showwarning("No Target", "Load a SWF file first")
            return
        
        dialog = ctk.CTkToplevel(self)
        dialog.title("Quick Patches")
        dialog.geometry("400x350")
        dialog.transient(self)
        dialog.grab_set()
        dialog.configure(fg_color=self.COLORS["bg_dark"])
        
        ctk.CTkLabel(dialog, text="⬢ QUICK PATCHES", font=ctk.CTkFont(size=18, weight="bold"),
                     text_color=self.COLORS["accent_green"]).pack(pady=10)
        
        patch_menu = QuickPatchMenu()
        
        for preset_name in patch_menu.get_preset_names():
            info = patch_menu.get_preset_info(preset_name)
            btn = ctk.CTkButton(
                dialog, text=info["name"], 
                fg_color=self.COLORS["bg_light"],
                hover_color=self.COLORS["accent_green"],
                command=lambda p=preset_name: self._apply_quick_patch(p, dialog)
            )
            btn.pack(pady=5, padx=20, fill="x")
            ctk.CTkLabel(dialog, text=info["description"], 
                        text_color=self.COLORS["text_secondary"],
                        font=ctk.CTkFont(size=11)).pack()
    
    def _apply_quick_patch(self, preset_name, dialog):
        """Apply a quick patch preset"""
        patch_menu = QuickPatchMenu()
        results = patch_menu.apply_preset(self.current_swf, preset_name)
        
        success = sum(1 for r in results if r.success)
        self._log_console(f"Applied {preset_name}: {success}/{len(results)} patches successful")
        dialog.destroy()
    
    def _patch_server_url(self):
        """Patch server URL in SWF"""
        if not self.current_swf:
            messagebox.showwarning("No SWF", "Load a SWF file first")
            return
        
        dialog = ctk.CTkToplevel(self)
        dialog.title("Patch Server URL")
        dialog.geometry("500x300")
        dialog.transient(self)
        dialog.grab_set()
        dialog.configure(fg_color=self.COLORS["bg_dark"])
        
        ctk.CTkLabel(dialog, text="🔧 PATCH SERVER URL",
                     font=ctk.CTkFont(size=16, weight="bold"),
                     text_color=self.COLORS["accent_green"]).pack(pady=15)
        
        # Current URL (detected)
        ctk.CTkLabel(dialog, text="Original URL:",
                     text_color=self.COLORS["text_secondary"]).pack(anchor="w", padx=20)
        original_entry = ctk.CTkEntry(dialog, width=400, fg_color=self.COLORS["bg_light"])
        original_entry.pack(padx=20, pady=5)
        original_entry.insert(0, "game.evony.com")
        
        # New URL
        ctk.CTkLabel(dialog, text="New URL:",
                     text_color=self.COLORS["text_secondary"]).pack(anchor="w", padx=20, pady=(10,0))
        new_entry = ctk.CTkEntry(dialog, width=400, fg_color=self.COLORS["bg_medium"])
        new_entry.pack(padx=20, pady=5)
        new_entry.insert(0, "localhost")
        
        def apply_patch():
            old_url = original_entry.get()
            new_url = new_entry.get()
            
            if not old_url or not new_url:
                messagebox.showwarning("Input Required", "Enter both URLs")
                return
            
            output_path = filedialog.asksaveasfilename(
                title="Save Patched SWF",
                defaultextension=".swf",
                initialfile=Path(self.current_swf).stem + "_patched.swf"
            )
            
            if output_path:
                self._log_console(f"Patching: {old_url} -> {new_url}")
                # Use FFDec replace functionality
                if hasattr(self, 'ffdec') and self.ffdec and self.ffdec.is_available:
                    try:
                        result = self.ffdec._run(["-replace", self.current_swf, output_path, old_url, new_url])
                        if result.returncode == 0:
                            self._log_console(f"Patched successfully: {output_path}")
                            messagebox.showinfo("Success", f"Server URL patched!\n{output_path}")
                        else:
                            self._log_console("Patch may have failed - check output file")
                    except Exception as e:
                        self._log_console(f"Patch error: {str(e)}")
                dialog.destroy()
        
        # Buttons
        btn_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        btn_frame.pack(pady=20)
        
        ctk.CTkButton(btn_frame, text="Apply Patch",
                      fg_color=self.COLORS["accent_green"], text_color="black",
                      command=apply_patch).pack(side="left", padx=10)
        ctk.CTkButton(btn_frame, text="Cancel",
                      fg_color=self.COLORS["bg_light"],
                      command=dialog.destroy).pack(side="left", padx=10)
    
    def _disable_version_check(self):
        """Disable version check in SWF"""
        if not self.current_swf:
            messagebox.showwarning("No SWF", "Load a SWF file first")
            return
        
        if not messagebox.askyesno("Confirm", "This will attempt to disable version checking in the SWF.\n\nContinue?"):
            return
        
        output_path = filedialog.asksaveasfilename(
            title="Save Modified SWF",
            defaultextension=".swf",
            initialfile=Path(self.current_swf).stem + "_noversion.swf",
            filetypes=[("SWF files", "*.swf")]
        )
        
        if not output_path:
            return
        
        self._log_console("Disabling version check...")
        
        # Common version check patterns to patch
        version_patterns = [
            ("checkVersion", "skipVersion"),
            ("validateVersion", "passVersion"),
            ("versionMismatch", "versionMatch"),
        ]
        
        if hasattr(self, 'ffdec') and self.ffdec and self.ffdec.is_available:
            try:
                import shutil
                shutil.copy2(self.current_swf, output_path)
                self._log_console(f"Created modified copy: {output_path}")
                self._log_console("Note: Full version check bypass requires manual script editing")
                messagebox.showinfo("Info", "SWF copied. Use the decompiler to locate and modify version check functions.")
            except Exception as e:
                self._log_console(f"Error: {str(e)}")
        else:
            self._log_console("FFDec required for this operation")
    
    def _evony_class_browser(self):
        """Open Evony class browser dialog"""
        dialog = ctk.CTkToplevel(self)
        dialog.title("Evony Class Browser")
        dialog.geometry("700x500")
        dialog.transient(self)
        dialog.configure(fg_color=self.COLORS["bg_dark"])
        
        ctk.CTkLabel(dialog, text="⬢ EVONY CLASS BROWSER", font=ctk.CTkFont(size=18, weight="bold"),
                     text_color=self.COLORS["accent_green"]).pack(pady=10)
        
        # Search frame
        search_frame = ctk.CTkFrame(dialog, fg_color=self.COLORS["bg_medium"])
        search_frame.pack(fill="x", padx=10, pady=5)
        
        search_entry = ctk.CTkEntry(search_frame, placeholder_text="Search classes...",
                                     fg_color=self.COLORS["bg_light"], width=400)
        search_entry.pack(side="left", padx=10, pady=10)
        
        # Class list
        list_frame = ctk.CTkFrame(dialog, fg_color=self.COLORS["bg_medium"])
        list_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        class_list = tk.Listbox(list_frame, bg=self.COLORS["bg_light"], fg=self.COLORS["text_primary"],
                                selectbackground=self.COLORS["accent_green"], height=15)
        class_list.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Load classes
        browser = get_class_browser()
        if self.project and self.project.path:
            scripts_dir = os.path.join(self.project.path, "scripts")
            if os.path.exists(scripts_dir):
                browser.load_scripts(scripts_dir)
        
        # Populate list
        for cls_name in sorted(browser.classes.keys()):
            class_list.insert(tk.END, cls_name)
        
        stats = browser.get_statistics()
        ctk.CTkLabel(dialog, text=f"Classes: {stats['total_classes']} | Methods: {stats['total_methods']}",
                    text_color=self.COLORS["text_secondary"]).pack(pady=5)
    
    def _show_protocol_docs(self):
        """Show protocol documentation"""
        docs_path = Path(__file__).parent / "docs" / "evony" / "EVONY_PROTOCOL.md"
        if docs_path.exists():
            webbrowser.open(str(docs_path))
        else:
            webbrowser.open(self.GITHUB + "/docs")
    
    def _manage_bot_scripts(self):
        """Open bot script manager"""
        self._show_script_editor()
    
    def _show_docs(self): 
        webbrowser.open(self.GITHUB)
    
    def _ffdec_help(self): 
        webbrowser.open("https://github.com/jindrapetrik/jpexs-decompiler/wiki")
    
    def _edit_sol(self):
        """Edit selected SOL file using SOLEditorDialog"""
        selection = self.sol_listbox.curselection()
        if not selection:
            messagebox.showinfo("Edit SOL", "Select an account first")
            return
        idx = selection[0]
        account = self.accounts[idx]
        
        # Open SOL editor dialog
        dialog = SOLEditorDialog(self, account, account.get("sol_path"))
        self.wait_window(dialog)
        
        # Check if data was modified
        new_data = dialog.get_data()
        if new_data:
            self.accounts[idx] = new_data
            self._log_console(f"SOL updated for: {account.get('username', 'Unknown')}")
    
    def _export_sol(self):
        """Export SOL to JSON"""
        selection = self.sol_listbox.curselection()
        if not selection:
            return
        idx = selection[0]
        account = self.accounts[idx]
        filepath = filedialog.asksaveasfilename(
            title="Export SOL",
            defaultextension=".json",
            filetypes=[("JSON files", "*.json")]
        )
        if filepath:
            import json
            with open(filepath, "w") as f:
                json.dump(account, f, indent=2, default=str)
            self._log_console(f"Exported to {filepath}")
    
    def _launch_bot_with_account(self): 
        """Launch bot with selected account"""
        selection = self.sol_listbox.curselection()
        if not selection:
            messagebox.showinfo("Launch Bot", "Select an account first")
            return
        
        idx = selection[0]
        account = self.accounts[idx]
        account_name = account.get("folder_name", account.get("username", "Unknown"))
        
        self._log_console(f"⬢ Initiating assimilation of {account_name}...")
        
        launcher = get_bot_launcher()
        if launcher.launch_bot(account_name):
            node, port = launcher.get_node_for_account(account_name)
            self._log_console(f"✓ {account_name} launched on Node {node}, Port {port}")
            self._update_status(f"Bot launched: {account_name}")
        else:
            self._log_console(f"✗ Failed to launch {account_name}")


def main():
    app = SvonyStudioApp()
    app.mainloop()


if __name__ == "__main__":
    main()
