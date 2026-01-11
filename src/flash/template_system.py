"""
Flash Template System

Templates for creating new UI components, buttons, menus, and features
that can be injected into AutoEvony or other SWF files.
"""

import logging
import json
import os
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import List, Dict, Optional, Any, Callable
from string import Template
import threading

logger = logging.getLogger(__name__)


class TemplateType(Enum):
    """Types of feature templates"""
    BUTTON = "button"
    MENU = "menu"
    PANEL = "panel"
    TAB = "tab"
    DIALOG = "dialog"
    DROPDOWN = "dropdown"
    TOOLBAR = "toolbar"
    SCRIPT = "script"
    HANDLER = "handler"
    COMPONENT = "component"


class ButtonStyle(Enum):
    """Predefined button styles matching AutoEvony"""
    ORANGE = "orange"      # Standard orange button
    BLUE = "blue"          # Blue accent button
    GREEN = "green"        # Green action button
    RED = "red"            # Red/danger button
    GRAY = "gray"          # Disabled/inactive style
    GOLD = "gold"          # Premium/special button
    TRANSPARENT = "transparent"


@dataclass
class TemplateParameter:
    """Parameter definition for a template"""
    name: str
    param_type: str  # string, int, bool, color, asset
    default: Any
    description: str = ""
    required: bool = False
    options: List[Any] = field(default_factory=list)  # For dropdown selection


@dataclass
class FeatureTemplate:
    """Template for creating new features"""
    template_id: str
    name: str
    template_type: TemplateType
    description: str
    parameters: List[TemplateParameter] = field(default_factory=list)
    actionscript_code: str = ""
    mxml_code: str = ""
    preview_image: str = ""
    category: str = ""
    tags: List[str] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)
    
    def render(self, params: Dict[str, Any]) -> Dict[str, str]:
        """Render the template with given parameters"""
        # Apply defaults for missing params
        for param in self.parameters:
            if param.name not in params:
                params[param.name] = param.default
                
        result = {}
        
        if self.actionscript_code:
            result["actionscript"] = Template(self.actionscript_code).safe_substitute(params)
            
        if self.mxml_code:
            result["mxml"] = Template(self.mxml_code).safe_substitute(params)
            
        return result
        
    def to_dict(self) -> Dict:
        return {
            "template_id": self.template_id,
            "name": self.name,
            "template_type": self.template_type.value,
            "description": self.description,
            "parameters": [
                {
                    "name": p.name,
                    "param_type": p.param_type,
                    "default": p.default,
                    "description": p.description,
                    "required": p.required,
                }
                for p in self.parameters
            ],
            "category": self.category,
            "tags": self.tags,
        }


class TemplateManager:
    """
    Manages feature templates for creating new UI components.
    
    Features:
    - Built-in templates for common UI patterns
    - Custom template creation
    - Template rendering with parameters
    - Code generation for ActionScript/MXML
    """
    
    def __init__(self, templates_dir: Optional[str] = None):
        self.templates_dir = Path(templates_dir) if templates_dir else Path("templates")
        
        # Template storage
        self._templates: Dict[str, FeatureTemplate] = {}
        self._by_type: Dict[TemplateType, List[str]] = {}
        
        # Thread safety
        self._lock = threading.RLock()
        
        # Initialize built-in templates
        self._init_builtin_templates()
        
        # Load custom templates
        self._load_custom_templates()
        
    def get_template(self, template_id: str) -> Optional[FeatureTemplate]:
        """Get a template by ID"""
        return self._templates.get(template_id)
        
    def get_templates_by_type(self, template_type: TemplateType) -> List[FeatureTemplate]:
        """Get all templates of a type"""
        with self._lock:
            template_ids = self._by_type.get(template_type, [])
            return [self._templates[tid] for tid in template_ids if tid in self._templates]
            
    def get_all_templates(self) -> List[FeatureTemplate]:
        """Get all templates"""
        return list(self._templates.values())
        
    def add_template(self, template: FeatureTemplate) -> bool:
        """Add a template to the manager"""
        with self._lock:
            self._templates[template.template_id] = template
            
            if template.template_type not in self._by_type:
                self._by_type[template.template_type] = []
            self._by_type[template.template_type].append(template.template_id)
            
        return True
        
    def create_feature(self, template_id: str, params: Dict[str, Any]) -> Optional[Dict[str, str]]:
        """Create a new feature from a template"""
        template = self.get_template(template_id)
        if not template:
            logger.error(f"Template not found: {template_id}")
            return None
            
        # Validate required parameters
        for param in template.parameters:
            if param.required and param.name not in params:
                logger.error(f"Missing required parameter: {param.name}")
                return None
                
        return template.render(params)
        
    def generate_button(self, name: str, label: str, 
                        style: ButtonStyle = ButtonStyle.ORANGE,
                        handler: str = "",
                        x: int = 0, y: int = 0,
                        width: int = 100, height: int = 30) -> Dict[str, str]:
        """Generate a button with the standard AutoEvony style"""
        params = {
            "name": name,
            "label": label,
            "style": style.value,
            "handler": handler or f"on{name.title()}Click",
            "x": x,
            "y": y,
            "width": width,
            "height": height,
        }
        return self.create_feature("button_standard", params)
        
    def generate_tab(self, name: str, label: str,
                     panel_class: str = "",
                     icon: str = "") -> Dict[str, str]:
        """Generate a tab for the tab bar"""
        params = {
            "name": name,
            "label": label,
            "panel_class": panel_class or f"{name.title()}Panel",
            "icon": icon,
        }
        return self.create_feature("tab_standard", params)
        
    def generate_menu(self, name: str, items: List[Dict[str, str]]) -> Dict[str, str]:
        """Generate a dropdown menu"""
        params = {
            "name": name,
            "items": items,
        }
        return self.create_feature("menu_dropdown", params)
        
    def save_custom_template(self, template: FeatureTemplate) -> bool:
        """Save a custom template to disk"""
        try:
            self.templates_dir.mkdir(parents=True, exist_ok=True)
            
            file_path = self.templates_dir / f"{template.template_id}.json"
            
            data = template.to_dict()
            data["actionscript_code"] = template.actionscript_code
            data["mxml_code"] = template.mxml_code
            
            with open(file_path, "w") as f:
                json.dump(data, f, indent=2)
                
            self.add_template(template)
            return True
            
        except Exception as e:
            logger.error(f"Failed to save template: {e}")
            return False
            
    def _init_builtin_templates(self):
        """Initialize built-in templates"""
        
        # Standard Button Template
        button_template = FeatureTemplate(
            template_id="button_standard",
            name="Standard Button",
            template_type=TemplateType.BUTTON,
            description="Standard AutoEvony-style button with configurable appearance",
            category="UI",
            tags=["button", "ui", "basic"],
            parameters=[
                TemplateParameter("name", "string", "myButton", "Button variable name", True),
                TemplateParameter("label", "string", "Click Me", "Button label text", True),
                TemplateParameter("style", "string", "orange", "Button style"),
                TemplateParameter("handler", "string", "onButtonClick", "Click handler function"),
                TemplateParameter("x", "int", 0, "X position"),
                TemplateParameter("y", "int", 0, "Y position"),
                TemplateParameter("width", "int", 100, "Button width"),
                TemplateParameter("height", "int", 30, "Button height"),
            ],
            actionscript_code='''
// Button: $name
private var $name:Button;

private function create${name}Button():void {
    $name = new Button();
    $name.label = "$label";
    $name.x = $x;
    $name.y = $y;
    $name.width = $width;
    $name.height = $height;
    $name.styleName = "btn_$style";
    $name.addEventListener(MouseEvent.CLICK, $handler);
    addChild($name);
}

private function $handler(event:MouseEvent):void {
    trace("Button clicked: $name");
    // Add your handler code here
}
''',
        )
        self.add_template(button_template)
        
        # Tab Template
        tab_template = FeatureTemplate(
            template_id="tab_standard",
            name="Tab Item",
            template_type=TemplateType.TAB,
            description="Add a new tab to the AutoEvony tab bar",
            category="Navigation",
            tags=["tab", "navigation", "panel"],
            parameters=[
                TemplateParameter("name", "string", "myTab", "Tab identifier", True),
                TemplateParameter("label", "string", "New Tab", "Tab label", True),
                TemplateParameter("panel_class", "string", "MyPanel", "Panel class to show"),
                TemplateParameter("icon", "string", "", "Optional icon asset"),
            ],
            actionscript_code='''
// Tab: $name
private function addTab_$name():void {
    var tab:TabButton = new TabButton();
    tab.label = "$label";
    tab.data = "$panel_class";
    tab.name = "tab_$name";
    tabBar.addTab(tab);
    
    // Register panel
    panelRegistry["$name"] = $panel_class;
}

private function showPanel_$name():void {
    var panel:$panel_class = new $panel_class();
    contentArea.removeAllChildren();
    contentArea.addChild(panel);
}
''',
        )
        self.add_template(tab_template)
        
        # Dropdown Menu Template
        menu_template = FeatureTemplate(
            template_id="menu_dropdown",
            name="Dropdown Menu",
            template_type=TemplateType.DROPDOWN,
            description="Dropdown menu with configurable items",
            category="Navigation",
            tags=["menu", "dropdown", "navigation"],
            parameters=[
                TemplateParameter("name", "string", "myMenu", "Menu identifier", True),
                TemplateParameter("items", "array", [], "Menu items"),
            ],
            actionscript_code='''
// Dropdown Menu: $name
private var $name:ComboBox;

private function create${name}Menu():void {
    $name = new ComboBox();
    $name.dataProvider = new ArrayCollection([
        // Add menu items here
        {label: "Option 1", value: "opt1"},
        {label: "Option 2", value: "opt2"},
    ]);
    $name.addEventListener(Event.CHANGE, on${name}Change);
    addChild($name);
}

private function on${name}Change(event:Event):void {
    var selected:Object = $name.selectedItem;
    trace("Selected: " + selected.label);
}
''',
        )
        self.add_template(menu_template)
        
        # Panel Template
        panel_template = FeatureTemplate(
            template_id="panel_basic",
            name="Basic Panel",
            template_type=TemplateType.PANEL,
            description="Basic panel container for content",
            category="Container",
            tags=["panel", "container", "layout"],
            parameters=[
                TemplateParameter("name", "string", "MyPanel", "Panel class name", True),
                TemplateParameter("title", "string", "Panel Title", "Panel title"),
                TemplateParameter("width", "int", 400, "Panel width"),
                TemplateParameter("height", "int", 300, "Panel height"),
            ],
            actionscript_code='''
package autoevony.gui.panels {
    import flash.display.Sprite;
    import flash.text.TextField;
    
    public class $name extends Sprite {
        
        private var titleText:TextField;
        
        public function $name() {
            init();
        }
        
        private function init():void {
            // Background
            graphics.beginFill(0x1a1a2e, 0.95);
            graphics.drawRect(0, 0, $width, $height);
            graphics.endFill();
            
            // Title bar
            graphics.beginFill(0x16213e, 1);
            graphics.drawRect(0, 0, $width, 30);
            graphics.endFill();
            
            // Title text
            titleText = new TextField();
            titleText.text = "$title";
            titleText.x = 10;
            titleText.y = 5;
            addChild(titleText);
        }
    }
}
''',
        )
        self.add_template(panel_template)
        
        # WebView Button Template (for the user's request)
        webview_template = FeatureTemplate(
            template_id="button_webview",
            name="WebView Button",
            template_type=TemplateType.BUTTON,
            description="Button that opens a web view panel (like in the screenshot)",
            category="Special",
            tags=["button", "webview", "browser"],
            parameters=[
                TemplateParameter("name", "string", "webViewBtn", "Button name", True),
                TemplateParameter("url", "string", "https://evony.com", "Default URL"),
                TemplateParameter("width", "int", 800, "WebView width"),
                TemplateParameter("height", "int", 600, "WebView height"),
            ],
            actionscript_code='''
// WebView Button: $name
private var $name:Button;
private var webViewPanel:WebViewPanel;

private function create${name}Button():void {
    $name = new Button();
    $name.label = "Web";
    $name.styleName = "btn_orange";
    $name.addEventListener(MouseEvent.CLICK, on${name}Click);
    tabBar.addChild($name);
}

private function on${name}Click(event:MouseEvent):void {
    if (!webViewPanel) {
        webViewPanel = new WebViewPanel("$url", $width, $height);
    }
    webViewPanel.visible = !webViewPanel.visible;
    if (webViewPanel.visible) {
        addChild(webViewPanel);
    }
}

// WebViewPanel class
class WebViewPanel extends Sprite {
    private var urlField:TextField;
    private var htmlLoader:HTMLLoader;
    
    public function WebViewPanel(url:String, w:int, h:int) {
        // Create browser panel
        graphics.beginFill(0x202124);
        graphics.drawRect(0, 0, w, h);
        graphics.endFill();
        
        // URL bar
        urlField = new TextField();
        urlField.type = TextFieldType.INPUT;
        urlField.text = url;
        urlField.x = 10;
        urlField.y = 10;
        urlField.width = w - 80;
        addChild(urlField);
        
        // Load initial URL
        loadURL(url);
    }
    
    public function loadURL(url:String):void {
        // Implementation depends on Flash/AIR runtime
        trace("Loading URL: " + url);
    }
}
''',
        )
        self.add_template(webview_template)
        
        # Event Handler Template
        handler_template = FeatureTemplate(
            template_id="handler_event",
            name="Event Handler",
            template_type=TemplateType.HANDLER,
            description="Standard event handler function",
            category="Script",
            tags=["handler", "event", "script"],
            parameters=[
                TemplateParameter("name", "string", "onAction", "Handler name", True),
                TemplateParameter("event_type", "string", "MouseEvent", "Event class"),
                TemplateParameter("description", "string", "", "Handler description"),
            ],
            actionscript_code='''
/**
 * $description
 */
private function $name(event:$event_type):void {
    trace("Handler: $name");
    // Add your code here
}
''',
        )
        self.add_template(handler_template)
        
        logger.info(f"Initialized {len(self._templates)} built-in templates")
        
    def _load_custom_templates(self):
        """Load custom templates from disk"""
        if not self.templates_dir.exists():
            return
            
        for file_path in self.templates_dir.glob("*.json"):
            try:
                with open(file_path, "r") as f:
                    data = json.load(f)
                    
                params = [
                    TemplateParameter(
                        name=p["name"],
                        param_type=p["param_type"],
                        default=p["default"],
                        description=p.get("description", ""),
                        required=p.get("required", False),
                    )
                    for p in data.get("parameters", [])
                ]
                
                template = FeatureTemplate(
                    template_id=data["template_id"],
                    name=data["name"],
                    template_type=TemplateType(data["template_type"]),
                    description=data.get("description", ""),
                    parameters=params,
                    actionscript_code=data.get("actionscript_code", ""),
                    mxml_code=data.get("mxml_code", ""),
                    category=data.get("category", ""),
                    tags=data.get("tags", []),
                )
                
                self.add_template(template)
                
            except Exception as e:
                logger.warning(f"Failed to load template {file_path}: {e}")


# Singleton
_manager: Optional[TemplateManager] = None

def get_template_manager() -> TemplateManager:
    """Get singleton template manager instance"""
    global _manager
    if _manager is None:
        _manager = TemplateManager()
    return _manager
