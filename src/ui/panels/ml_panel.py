"""
ML Analysis Panel for Svony Studio

Provides UI for:
- Code pattern detection
- Security analysis
- Anomaly detection
- Code similarity search
"""

import logging
from typing import Optional, List, Dict, Any, Callable
from pathlib import Path

try:
    import customtkinter as ctk
    from tkinter import filedialog, messagebox
    HAS_CTK = True
except ImportError:
    HAS_CTK = False
    ctk = None

from src.ml.pattern_engine import PatternEngine, PatternMatch, PatternCategory, get_pattern_engine
from src.ml.code_analyzer import CodeAnalyzer, AnalysisResult, get_code_analyzer
from src.ml.anomaly_detector import AnomalyDetector, AnomalyReport, AnomalyLevel, get_anomaly_detector
from src.ml.suggestion_engine import SuggestionEngine, Suggestion, get_suggestion_engine
from src.ml.embeddings import EmbeddingModel, get_embedding_model

logger = logging.getLogger(__name__)


class MLAnalysisPanel:
    """
    Panel for ML-powered code analysis features.
    """
    
    COLORS = {
        "bg_dark": "#0a0a0a",
        "bg_medium": "#1a1a1a",
        "bg_light": "#2a2a2a",
        "accent_green": "#00ff00",
        "accent_orange": "#ff9900",
        "accent_red": "#ff3333",
        "accent_blue": "#3399ff",
        "text_primary": "#e0e0e0",
        "text_secondary": "#808080",
        "critical": "#ff0000",
        "warning": "#ffaa00",
        "info": "#00aaff",
    }
    
    def __init__(self, parent, on_file_select: Optional[Callable] = None):
        """
        Initialize ML Analysis Panel.
        
        Args:
            parent: Parent widget
            on_file_select: Callback when file is selected for analysis
        """
        if not HAS_CTK:
            raise ImportError("customtkinter required for MLAnalysisPanel")
            
        self.parent = parent
        self.on_file_select = on_file_select
        
        # ML engines
        self.pattern_engine = get_pattern_engine()
        self.code_analyzer = get_code_analyzer()
        self.anomaly_detector = get_anomaly_detector()
        self.suggestion_engine = get_suggestion_engine()
        self.embedding_model = get_embedding_model()
        
        # Current analysis results
        self.current_file: Optional[str] = None
        self.current_code: Optional[str] = None
        self.pattern_matches: List[PatternMatch] = []
        self.analysis_result: Optional[AnalysisResult] = None
        self.anomaly_report: Optional[AnomalyReport] = None
        
        self._create_ui()
        
    def _create_ui(self):
        """Create the panel UI"""
        self.frame = ctk.CTkFrame(self.parent, fg_color=self.COLORS["bg_medium"])
        self.frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Header
        header = ctk.CTkFrame(self.frame, fg_color=self.COLORS["bg_dark"], height=40)
        header.pack(fill="x", padx=5, pady=5)
        header.pack_propagate(False)
        
        ctk.CTkLabel(
            header,
            text="🤖 ML Code Analysis",
            font=("Consolas", 14, "bold"),
            text_color=self.COLORS["accent_green"]
        ).pack(side="left", padx=10, pady=5)
        
        # Load file button
        ctk.CTkButton(
            header,
            text="Load File",
            command=self._load_file,
            width=80,
            fg_color=self.COLORS["bg_light"],
            hover_color=self.COLORS["accent_blue"]
        ).pack(side="right", padx=5, pady=5)
        
        # Analyze button
        self.analyze_btn = ctk.CTkButton(
            header,
            text="Analyze",
            command=self._run_analysis,
            width=80,
            fg_color=self.COLORS["accent_green"],
            text_color=self.COLORS["bg_dark"],
            hover_color="#00cc00"
        )
        self.analyze_btn.pack(side="right", padx=5, pady=5)
        
        # Tabview for different analyses
        self.tabview = ctk.CTkTabview(
            self.frame,
            fg_color=self.COLORS["bg_light"],
            segmented_button_fg_color=self.COLORS["bg_dark"],
            segmented_button_selected_color=self.COLORS["accent_green"],
            segmented_button_selected_hover_color="#00cc00"
        )
        self.tabview.pack(fill="both", expand=True, padx=5, pady=5)
        
        # Create tabs
        self.tab_patterns = self.tabview.add("Patterns")
        self.tab_security = self.tabview.add("Security")
        self.tab_anomalies = self.tabview.add("Anomalies")
        self.tab_metrics = self.tabview.add("Metrics")
        self.tab_similar = self.tabview.add("Similar")
        
        self._create_patterns_tab()
        self._create_security_tab()
        self._create_anomalies_tab()
        self._create_metrics_tab()
        self._create_similar_tab()
        
        # Status bar
        self.status_var = ctk.StringVar(value="Ready - Load a file to analyze")
        status_bar = ctk.CTkLabel(
            self.frame,
            textvariable=self.status_var,
            font=("Consolas", 10),
            text_color=self.COLORS["text_secondary"],
            anchor="w"
        )
        status_bar.pack(fill="x", padx=10, pady=2)
        
    def _create_patterns_tab(self):
        """Create patterns detection tab"""
        # Category filter
        filter_frame = ctk.CTkFrame(self.tab_patterns, fg_color="transparent")
        filter_frame.pack(fill="x", padx=5, pady=5)
        
        ctk.CTkLabel(
            filter_frame,
            text="Category:",
            font=("Consolas", 10),
            text_color=self.COLORS["text_secondary"]
        ).pack(side="left", padx=5)
        
        self.pattern_category = ctk.CTkComboBox(
            filter_frame,
            values=["All"] + [c.value for c in PatternCategory],
            command=self._filter_patterns,
            width=150
        )
        self.pattern_category.pack(side="left", padx=5)
        self.pattern_category.set("All")
        
        # Results list
        self.patterns_text = ctk.CTkTextbox(
            self.tab_patterns,
            font=("Consolas", 10),
            fg_color=self.COLORS["bg_dark"],
            text_color=self.COLORS["text_primary"]
        )
        self.patterns_text.pack(fill="both", expand=True, padx=5, pady=5)
        
    def _create_security_tab(self):
        """Create security analysis tab"""
        # Risk score display
        score_frame = ctk.CTkFrame(self.tab_security, fg_color=self.COLORS["bg_dark"], height=60)
        score_frame.pack(fill="x", padx=5, pady=5)
        score_frame.pack_propagate(False)
        
        ctk.CTkLabel(
            score_frame,
            text="Security Risk Score:",
            font=("Consolas", 12),
            text_color=self.COLORS["text_secondary"]
        ).pack(side="left", padx=10, pady=10)
        
        self.risk_score_label = ctk.CTkLabel(
            score_frame,
            text="--",
            font=("Consolas", 24, "bold"),
            text_color=self.COLORS["accent_green"]
        )
        self.risk_score_label.pack(side="left", padx=10, pady=10)
        
        self.risk_level_label = ctk.CTkLabel(
            score_frame,
            text="",
            font=("Consolas", 12),
            text_color=self.COLORS["text_secondary"]
        )
        self.risk_level_label.pack(side="left", padx=10, pady=10)
        
        # Issues list
        self.security_text = ctk.CTkTextbox(
            self.tab_security,
            font=("Consolas", 10),
            fg_color=self.COLORS["bg_dark"],
            text_color=self.COLORS["text_primary"]
        )
        self.security_text.pack(fill="both", expand=True, padx=5, pady=5)
        
    def _create_anomalies_tab(self):
        """Create anomaly detection tab"""
        # Sensitivity slider
        sens_frame = ctk.CTkFrame(self.tab_anomalies, fg_color="transparent")
        sens_frame.pack(fill="x", padx=5, pady=5)
        
        ctk.CTkLabel(
            sens_frame,
            text="Detection Sensitivity:",
            font=("Consolas", 10),
            text_color=self.COLORS["text_secondary"]
        ).pack(side="left", padx=5)
        
        self.sensitivity_slider = ctk.CTkSlider(
            sens_frame,
            from_=0.1,
            to=1.0,
            number_of_steps=9,
            command=self._update_sensitivity,
            width=150
        )
        self.sensitivity_slider.pack(side="left", padx=5)
        self.sensitivity_slider.set(0.7)
        
        self.sens_label = ctk.CTkLabel(
            sens_frame,
            text="0.7",
            font=("Consolas", 10),
            text_color=self.COLORS["text_primary"]
        )
        self.sens_label.pack(side="left", padx=5)
        
        # Anomalies list
        self.anomalies_text = ctk.CTkTextbox(
            self.tab_anomalies,
            font=("Consolas", 10),
            fg_color=self.COLORS["bg_dark"],
            text_color=self.COLORS["text_primary"]
        )
        self.anomalies_text.pack(fill="both", expand=True, padx=5, pady=5)
        
    def _create_metrics_tab(self):
        """Create code metrics tab"""
        self.metrics_text = ctk.CTkTextbox(
            self.tab_metrics,
            font=("Consolas", 10),
            fg_color=self.COLORS["bg_dark"],
            text_color=self.COLORS["text_primary"]
        )
        self.metrics_text.pack(fill="both", expand=True, padx=5, pady=5)
        
    def _create_similar_tab(self):
        """Create code similarity tab"""
        # Search controls
        search_frame = ctk.CTkFrame(self.tab_similar, fg_color="transparent")
        search_frame.pack(fill="x", padx=5, pady=5)
        
        ctk.CTkButton(
            search_frame,
            text="Find Similar Code",
            command=self._find_similar,
            width=120,
            fg_color=self.COLORS["accent_blue"]
        ).pack(side="left", padx=5)
        
        ctk.CTkButton(
            search_frame,
            text="Index Directory",
            command=self._index_directory,
            width=120,
            fg_color=self.COLORS["bg_light"]
        ).pack(side="left", padx=5)
        
        # Results
        self.similar_text = ctk.CTkTextbox(
            self.tab_similar,
            font=("Consolas", 10),
            fg_color=self.COLORS["bg_dark"],
            text_color=self.COLORS["text_primary"]
        )
        self.similar_text.pack(fill="both", expand=True, padx=5, pady=5)
        
    def _load_file(self):
        """Load file for analysis"""
        file_path = filedialog.askopenfilename(
            title="Select ActionScript File",
            filetypes=[
                ("ActionScript", "*.as"),
                ("All Files", "*.*")
            ]
        )
        
        if file_path:
            try:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    self.current_code = f.read()
                self.current_file = file_path
                self.status_var.set(f"Loaded: {Path(file_path).name}")
                
                if self.on_file_select:
                    self.on_file_select(file_path)
                    
            except Exception as e:
                messagebox.showerror("Error", f"Failed to load file: {e}")
                
    def _run_analysis(self):
        """Run full analysis on current code"""
        if not self.current_code:
            messagebox.showwarning("Warning", "No file loaded")
            return
            
        self.status_var.set("Analyzing...")
        self.frame.update()
        
        try:
            # Pattern detection
            self.pattern_matches = self.pattern_engine.analyze_code(
                self.current_code, self.current_file or ""
            )
            self._display_patterns()
            
            # Code analysis
            self.analysis_result = self.code_analyzer.analyze(
                self.current_code, self.current_file or ""
            )
            self._display_security()
            self._display_metrics()
            
            # Anomaly detection
            self.anomaly_report = self.anomaly_detector.detect(
                self.current_code, self.current_file or ""
            )
            self._display_anomalies()
            
            # Index for similarity
            self.embedding_model.embed(self.current_code, self.current_file or "")
            
            self.status_var.set(
                f"Analysis complete - {len(self.pattern_matches)} patterns, "
                f"{len(self.analysis_result.security_issues)} security issues, "
                f"{self.anomaly_report.total_anomalies} anomalies"
            )
            
        except Exception as e:
            logger.exception("Analysis failed")
            messagebox.showerror("Error", f"Analysis failed: {e}")
            self.status_var.set("Analysis failed")
            
    def _display_patterns(self):
        """Display pattern detection results"""
        self.patterns_text.delete("1.0", "end")
        
        if not self.pattern_matches:
            self.patterns_text.insert("end", "No patterns detected\n")
            return
            
        for match in self.pattern_matches:
            cat_color = self._get_category_color(match.pattern.category)
            
            self.patterns_text.insert("end", f"{'='*60}\n")
            self.patterns_text.insert("end", f"[{match.pattern.category.value.upper()}] ")
            self.patterns_text.insert("end", f"{match.pattern.name}\n")
            self.patterns_text.insert("end", f"Line {match.line_number} | ")
            self.patterns_text.insert("end", f"Confidence: {match.confidence:.0%}\n")
            self.patterns_text.insert("end", f"Description: {match.pattern.description}\n")
            self.patterns_text.insert("end", f"Code: {match.matched_text[:100]}...\n\n")
            
    def _display_security(self):
        """Display security analysis results"""
        self.security_text.delete("1.0", "end")
        
        if not self.analysis_result:
            return
            
        # Update risk score display
        score = self.analysis_result.quality_score
        risk = 100 - score
        
        self.risk_score_label.configure(text=f"{risk:.0f}")
        
        if risk < 20:
            self.risk_score_label.configure(text_color=self.COLORS["accent_green"])
            self.risk_level_label.configure(text="LOW RISK", text_color=self.COLORS["accent_green"])
        elif risk < 50:
            self.risk_score_label.configure(text_color=self.COLORS["accent_orange"])
            self.risk_level_label.configure(text="MEDIUM RISK", text_color=self.COLORS["accent_orange"])
        else:
            self.risk_score_label.configure(text_color=self.COLORS["accent_red"])
            self.risk_level_label.configure(text="HIGH RISK", text_color=self.COLORS["accent_red"])
            
        # Display issues
        if not self.analysis_result.security_issues:
            self.security_text.insert("end", "✅ No security issues detected\n")
            return
            
        for issue in self.analysis_result.security_issues:
            level_icon = {
                "none": "✅",
                "low": "ℹ️",
                "medium": "⚠️",
                "high": "🔴",
                "critical": "🚨",
            }.get(issue.risk_level.value, "❓")
            
            self.security_text.insert("end", f"{level_icon} {issue.name}\n")
            self.security_text.insert("end", f"   Line: {issue.line_number}\n")
            self.security_text.insert("end", f"   Risk: {issue.risk_level.value.upper()}\n")
            self.security_text.insert("end", f"   {issue.description}\n")
            self.security_text.insert("end", f"   💡 {issue.recommendation}\n\n")
            
    def _display_anomalies(self):
        """Display anomaly detection results"""
        self.anomalies_text.delete("1.0", "end")
        
        if not self.anomaly_report:
            return
            
        # Summary
        self.anomalies_text.insert("end", f"📊 {self.anomaly_report.summary}\n\n")
        
        if not self.anomaly_report.anomalies:
            self.anomalies_text.insert("end", "✅ No anomalies detected\n")
            return
            
        for anomaly in self.anomaly_report.anomalies:
            level_icon = {
                AnomalyLevel.INFO: "ℹ️",
                AnomalyLevel.WARNING: "⚠️",
                AnomalyLevel.SUSPICIOUS: "🔍",
                AnomalyLevel.CRITICAL: "🚨",
            }.get(anomaly.level, "❓")
            
            self.anomalies_text.insert("end", f"{level_icon} {anomaly.title}\n")
            self.anomalies_text.insert("end", f"   Type: {anomaly.type.value}\n")
            self.anomalies_text.insert("end", f"   Line: {anomaly.line_number}\n")
            self.anomalies_text.insert("end", f"   Confidence: {anomaly.confidence:.0%}\n")
            self.anomalies_text.insert("end", f"   {anomaly.description}\n")
            if anomaly.code_snippet:
                self.anomalies_text.insert("end", f"   Code: {anomaly.code_snippet[:80]}...\n")
            self.anomalies_text.insert("end", "\n")
            
    def _display_metrics(self):
        """Display code metrics"""
        self.metrics_text.delete("1.0", "end")
        
        if not self.analysis_result:
            return
            
        m = self.analysis_result.metrics
        
        self.metrics_text.insert("end", "📏 CODE METRICS\n")
        self.metrics_text.insert("end", "=" * 40 + "\n\n")
        
        self.metrics_text.insert("end", "📊 Size Metrics\n")
        self.metrics_text.insert("end", f"   Lines of Code: {m.lines_of_code}\n")
        self.metrics_text.insert("end", f"   Comment Lines: {m.lines_of_comments}\n")
        self.metrics_text.insert("end", f"   Blank Lines: {m.blank_lines}\n\n")
        
        self.metrics_text.insert("end", "🔧 Structure\n")
        self.metrics_text.insert("end", f"   Classes: {m.num_classes}\n")
        self.metrics_text.insert("end", f"   Functions: {m.num_functions}\n")
        self.metrics_text.insert("end", f"   Imports: {m.num_imports}\n")
        self.metrics_text.insert("end", f"   Variables: {m.num_variables}\n\n")
        
        self.metrics_text.insert("end", "📈 Complexity\n")
        complexity_icon = "🟢" if m.cyclomatic_complexity <= 10 else "🟡" if m.cyclomatic_complexity <= 20 else "🔴"
        self.metrics_text.insert("end", f"   {complexity_icon} Cyclomatic: {m.cyclomatic_complexity} ({m.complexity_level.value})\n")
        self.metrics_text.insert("end", f"   Max Nesting: {m.max_nesting_depth}\n")
        self.metrics_text.insert("end", f"   Avg Function Length: {m.avg_function_length:.1f} lines\n\n")
        
        self.metrics_text.insert("end", "🎯 Quality Score\n")
        score = self.analysis_result.quality_score
        score_icon = "🟢" if score >= 80 else "🟡" if score >= 60 else "🔴"
        self.metrics_text.insert("end", f"   {score_icon} {score:.0f}/100\n\n")
        
        # URLs found
        if self.analysis_result.urls:
            self.metrics_text.insert("end", "🌐 URLs Found\n")
            for url in self.analysis_result.urls[:10]:
                self.metrics_text.insert("end", f"   • {url}\n")
                
    def _filter_patterns(self, category: str):
        """Filter displayed patterns by category"""
        self._display_patterns()  # Re-display with filter applied
        
    def _update_sensitivity(self, value: float):
        """Update anomaly detection sensitivity"""
        self.sens_label.configure(text=f"{value:.1f}")
        self.anomaly_detector.set_sensitivity(value)
        
    def _find_similar(self):
        """Find similar code in indexed files"""
        if not self.current_code:
            messagebox.showwarning("Warning", "No file loaded")
            return
            
        self.similar_text.delete("1.0", "end")
        
        results = self.embedding_model.find_similar(self.current_code, top_k=10)
        
        if not results:
            self.similar_text.insert("end", "No similar files found.\n")
            self.similar_text.insert("end", "Index more files using 'Index Directory' button.\n")
            return
            
        self.similar_text.insert("end", f"📊 Top {len(results)} Similar Files\n")
        self.similar_text.insert("end", "=" * 40 + "\n\n")
        
        for i, result in enumerate(results, 1):
            sim_pct = result.similarity * 100
            icon = "🟢" if sim_pct >= 80 else "🟡" if sim_pct >= 50 else "⚪"
            
            self.similar_text.insert("end", f"{icon} #{i}: {Path(result.match_path).name}\n")
            self.similar_text.insert("end", f"   Similarity: {sim_pct:.1f}%\n")
            self.similar_text.insert("end", f"   {result.analysis}\n")
            if result.common_tokens:
                self.similar_text.insert("end", f"   Common: {', '.join(result.common_tokens[:10])}\n")
            self.similar_text.insert("end", "\n")
            
    def _index_directory(self):
        """Index all AS files in a directory"""
        dir_path = filedialog.askdirectory(title="Select Directory to Index")
        
        if not dir_path:
            return
            
        self.status_var.set("Indexing...")
        self.frame.update()
        
        count = 0
        for path in Path(dir_path).rglob("*.as"):
            try:
                with open(path, 'r', encoding='utf-8', errors='ignore') as f:
                    code = f.read()
                self.embedding_model.embed(code, str(path))
                count += 1
            except Exception as e:
                logger.warning(f"Failed to index {path}: {e}")
                
        self.status_var.set(f"Indexed {count} files")
        messagebox.showinfo("Indexing Complete", f"Indexed {count} ActionScript files")
        
    def _get_category_color(self, category: PatternCategory) -> str:
        """Get color for pattern category"""
        colors = {
            PatternCategory.PROTOCOL: self.COLORS["accent_blue"],
            PatternCategory.ENCRYPTION: self.COLORS["accent_orange"],
            PatternCategory.NETWORK: self.COLORS["accent_blue"],
            PatternCategory.OBFUSCATION: self.COLORS["accent_red"],
            PatternCategory.AUTHENTICATION: self.COLORS["critical"],
            PatternCategory.COMBAT: self.COLORS["accent_green"],
        }
        return colors.get(category, self.COLORS["text_primary"])
        
    def analyze_code(self, code: str, file_path: str = ""):
        """Analyze code programmatically"""
        self.current_code = code
        self.current_file = file_path
        self._run_analysis()
        
    def get_widget(self):
        """Get the main frame widget"""
        return self.frame


def get_ml_panel(parent, **kwargs) -> MLAnalysisPanel:
    """Factory function for MLAnalysisPanel"""
    return MLAnalysisPanel(parent, **kwargs)
