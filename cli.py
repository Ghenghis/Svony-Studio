#!/usr/bin/env python3
"""
Svony Studio - Command Line Interface

Full CLI access for Windsurf, Claude Desktop, LM Studio, and other AI assistants.
All GUI features available via command line with JSON output support.

Usage:
    python cli.py [command] [subcommand] [options]
    
Examples:
    python cli.py tools list
    python cli.py tools launch flashbrowser
    python cli.py swf info client.swf
    python cli.py sol read account.sol
"""

import argparse
import json
import sys
import os
from pathlib import Path
from typing import Optional, Dict, Any, List

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.core.tool_launcher import get_tool_launcher, ToolStatus
from src.core.swf_tools import FFDecWrapper, SWFToolsWrapper, RABCDAsmWrapper
from src.core.sol_manager import SOLManager
from src.core.config import Config
from src.core.search import get_search_engine


class CLIOutput:
    """Handles CLI output formatting"""
    
    def __init__(self, json_output: bool = False, quiet: bool = False):
        self.json_output = json_output
        self.quiet = quiet
        self._results = []
    
    def success(self, message: str, data: Any = None):
        """Output success message"""
        if self.json_output:
            self._results.append({"status": "success", "message": message, "data": data})
        elif not self.quiet:
            print(f"✅ {message}")
            if data:
                self._print_data(data)
    
    def error(self, message: str, code: int = 1):
        """Output error message"""
        if self.json_output:
            self._results.append({"status": "error", "message": message, "code": code})
        else:
            print(f"❌ {message}", file=sys.stderr)
        return code
    
    def info(self, message: str):
        """Output info message"""
        if not self.json_output and not self.quiet:
            print(f"ℹ️  {message}")
    
    def warning(self, message: str):
        """Output warning message"""
        if self.json_output:
            self._results.append({"status": "warning", "message": message})
        elif not self.quiet:
            print(f"⚠️  {message}")
    
    def data(self, data: Any):
        """Output data"""
        if self.json_output:
            self._results.append({"status": "success", "data": data})
        else:
            self._print_data(data)
    
    def _print_data(self, data: Any):
        """Print data in human-readable format"""
        if isinstance(data, dict):
            for key, value in data.items():
                print(f"  {key}: {value}")
        elif isinstance(data, list):
            for item in data:
                if isinstance(item, dict):
                    print(f"  - {item.get('name', item)}")
                else:
                    print(f"  - {item}")
        else:
            print(f"  {data}")
    
    def table(self, headers: List[str], rows: List[List[str]]):
        """Output data as table"""
        if self.json_output:
            self._results.append({
                "status": "success",
                "data": [dict(zip(headers, row)) for row in rows]
            })
        else:
            # Calculate column widths
            widths = [len(h) for h in headers]
            for row in rows:
                for i, cell in enumerate(row):
                    if i < len(widths):
                        widths[i] = max(widths[i], len(str(cell)))
            
            # Print header
            header_line = " | ".join(h.ljust(widths[i]) for i, h in enumerate(headers))
            print(header_line)
            print("-" * len(header_line))
            
            # Print rows
            for row in rows:
                print(" | ".join(str(cell).ljust(widths[i]) for i, cell in enumerate(row)))
    
    def finalize(self) -> int:
        """Finalize output and return exit code"""
        if self.json_output and self._results:
            if len(self._results) == 1:
                print(json.dumps(self._results[0], indent=2))
            else:
                print(json.dumps({"results": self._results}, indent=2))
        
        # Return error code if any errors
        for result in self._results:
            if result.get("status") == "error":
                return result.get("code", 1)
        return 0


class SvonyCLI:
    """Main CLI handler"""
    
    def __init__(self):
        self.config = Config()
        self.output: Optional[CLIOutput] = None
        
    def run(self, args: Optional[List[str]] = None) -> int:
        """Run CLI with given arguments"""
        parser = self._create_parser()
        parsed = parser.parse_args(args)
        
        # Set up output handler
        self.output = CLIOutput(
            json_output=getattr(parsed, 'json', False),
            quiet=getattr(parsed, 'quiet', False)
        )
        
        # Handle version
        if getattr(parsed, 'version', False):
            self.output.data({"name": "Svony Studio", "version": "1.0.0"})
            return self.output.finalize()
        
        # Handle command
        if hasattr(parsed, 'func'):
            try:
                parsed.func(parsed)
            except Exception as e:
                return self.output.error(str(e))
        else:
            parser.print_help()
            
        return self.output.finalize()
    
    def _create_parser(self) -> argparse.ArgumentParser:
        """Create argument parser"""
        parser = argparse.ArgumentParser(
            prog="svony-cli",
            description="Svony Studio Command Line Interface",
            epilog="Use 'svony-cli <command> --help' for command-specific help"
        )
        
        # Global options
        parser.add_argument('-v', '--version', action='store_true', help='Show version')
        parser.add_argument('-j', '--json', action='store_true', help='JSON output')
        parser.add_argument('-q', '--quiet', action='store_true', help='Quiet mode')
        parser.add_argument('-V', '--verbose', action='store_true', help='Verbose output')
        
        # Subcommands
        subparsers = parser.add_subparsers(dest='command', help='Available commands')
        
        # Tools command
        self._add_tools_parser(subparsers)
        
        # SWF command
        self._add_swf_parser(subparsers)
        
        # SOL command
        self._add_sol_parser(subparsers)
        
        # Search command
        self._add_search_parser(subparsers)
        
        # FFDec command
        self._add_ffdec_parser(subparsers)
        
        # Project command
        self._add_project_parser(subparsers)
        
        # Flash version command
        self._add_flash_parser(subparsers)
        
        return parser
    
    def _add_tools_parser(self, subparsers):
        """Add tools subcommand"""
        tools_parser = subparsers.add_parser('tools', help='External tool management')
        tools_sub = tools_parser.add_subparsers(dest='tools_command')
        
        # tools list
        list_parser = tools_sub.add_parser('list', help='List available tools')
        list_parser.add_argument('--category', help='Filter by category')
        list_parser.add_argument('--available', action='store_true', help='Only show available tools')
        list_parser.set_defaults(func=self._cmd_tools_list)
        
        # tools launch
        launch_parser = tools_sub.add_parser('launch', help='Launch a tool')
        launch_parser.add_argument('tool', help='Tool ID to launch')
        launch_parser.add_argument('args', nargs='*', help='Arguments to pass to tool')
        launch_parser.add_argument('--wait', action='store_true', help='Wait for tool to exit')
        launch_parser.set_defaults(func=self._cmd_tools_launch)
        
        # tools stop
        stop_parser = tools_sub.add_parser('stop', help='Stop a running tool')
        stop_parser.add_argument('tool', help='Tool ID to stop')
        stop_parser.add_argument('--force', action='store_true', help='Force kill')
        stop_parser.set_defaults(func=self._cmd_tools_stop)
        
        # tools status
        status_parser = tools_sub.add_parser('status', help='Get tool status')
        status_parser.add_argument('tool', nargs='?', help='Tool ID (all if not specified)')
        status_parser.set_defaults(func=self._cmd_tools_status)
        
        # tools info
        info_parser = tools_sub.add_parser('info', help='Get detailed tool info')
        info_parser.add_argument('tool', help='Tool ID')
        info_parser.set_defaults(func=self._cmd_tools_info)
    
    def _add_swf_parser(self, subparsers):
        """Add SWF subcommand"""
        swf_parser = subparsers.add_parser('swf', help='SWF file operations')
        swf_sub = swf_parser.add_subparsers(dest='swf_command')
        
        # swf info
        info_parser = swf_sub.add_parser('info', help='Display SWF information')
        info_parser.add_argument('file', help='SWF file path')
        info_parser.set_defaults(func=self._cmd_swf_info)
        
        # swf decompile
        decompile_parser = swf_sub.add_parser('decompile', help='Decompile SWF')
        decompile_parser.add_argument('file', help='SWF file path')
        decompile_parser.add_argument('-o', '--output', help='Output directory')
        decompile_parser.add_argument('--format', choices=['as', 'pcode'], default='as')
        decompile_parser.set_defaults(func=self._cmd_swf_decompile)
        
        # swf export
        export_parser = swf_sub.add_parser('export', help='Export assets from SWF')
        export_parser.add_argument('file', help='SWF file path')
        export_parser.add_argument('-o', '--output', required=True, help='Output directory')
        export_parser.add_argument('--type', choices=['scripts', 'images', 'sounds', 'all'], default='all')
        export_parser.set_defaults(func=self._cmd_swf_export)
        
        # swf strings
        strings_parser = swf_sub.add_parser('strings', help='Extract strings from SWF')
        strings_parser.add_argument('file', help='SWF file path')
        strings_parser.add_argument('--filter', help='Filter pattern')
        strings_parser.set_defaults(func=self._cmd_swf_strings)
        
        # swf dump
        dump_parser = swf_sub.add_parser('dump', help='Dump SWF structure')
        dump_parser.add_argument('file', help='SWF file path')
        dump_parser.add_argument('-o', '--output', help='Output file')
        dump_parser.set_defaults(func=self._cmd_swf_dump)
    
    def _add_sol_parser(self, subparsers):
        """Add SOL subcommand"""
        sol_parser = subparsers.add_parser('sol', help='SOL file operations')
        sol_sub = sol_parser.add_subparsers(dest='sol_command')
        
        # sol read
        read_parser = sol_sub.add_parser('read', help='Read SOL file')
        read_parser.add_argument('file', help='SOL file path')
        read_parser.add_argument('--key', help='Specific key to read')
        read_parser.set_defaults(func=self._cmd_sol_read)
        
        # sol write
        write_parser = sol_sub.add_parser('write', help='Write SOL file')
        write_parser.add_argument('file', help='SOL file path')
        write_parser.add_argument('--key', required=True, help='Key to write')
        write_parser.add_argument('--value', required=True, help='Value to write')
        write_parser.set_defaults(func=self._cmd_sol_write)
        
        # sol find
        find_parser = sol_sub.add_parser('find', help='Find SOL files')
        find_parser.add_argument('--pattern', default='*.sol', help='Search pattern')
        find_parser.set_defaults(func=self._cmd_sol_find)
        
        # sol export
        export_parser = sol_sub.add_parser('export', help='Export SOL to JSON')
        export_parser.add_argument('file', help='SOL file path')
        export_parser.add_argument('-o', '--output', help='Output JSON file')
        export_parser.set_defaults(func=self._cmd_sol_export)
    
    def _add_search_parser(self, subparsers):
        """Add search subcommand"""
        search_parser = subparsers.add_parser('search', help='Code search')
        search_parser.add_argument('query', help='Search query')
        search_parser.add_argument('--path', help='Search path')
        search_parser.add_argument('--type', choices=['text', 'regex', 'class', 'function'])
        search_parser.add_argument('--limit', type=int, default=50, help='Max results')
        search_parser.set_defaults(func=self._cmd_search)
    
    def _add_ffdec_parser(self, subparsers):
        """Add FFDec subcommand - pass-through to FFDec CLI"""
        ffdec_parser = subparsers.add_parser('ffdec', help='FFDec CLI commands')
        ffdec_parser.add_argument('ffdec_args', nargs='*', help='FFDec arguments')
        ffdec_parser.set_defaults(func=self._cmd_ffdec)
    
    def _add_project_parser(self, subparsers):
        """Add project subcommand"""
        project_parser = subparsers.add_parser('project', help='Project management')
        project_sub = project_parser.add_subparsers(dest='project_command')
        
        # project new
        new_parser = project_sub.add_parser('new', help='Create new project')
        new_parser.add_argument('name', help='Project name')
        new_parser.add_argument('--template', default='default', help='Project template')
        new_parser.add_argument('--path', help='Project location')
        new_parser.set_defaults(func=self._cmd_project_new)
        
        # project list
        list_parser = project_sub.add_parser('list', help='List recent projects')
        list_parser.add_argument('--count', type=int, default=10, help='Number to list')
        list_parser.set_defaults(func=self._cmd_project_list)
    
    def _add_flash_parser(self, subparsers):
        """Add flash version subcommand"""
        flash_parser = subparsers.add_parser('flash', help='Flash version management')
        flash_sub = flash_parser.add_subparsers(dest='flash_command')
        
        # flash versions
        versions_parser = flash_sub.add_parser('versions', help='List available Flash versions')
        versions_parser.set_defaults(func=self._cmd_flash_versions)
        
        # flash set
        set_parser = flash_sub.add_parser('set', help='Set target Flash version')
        set_parser.add_argument('version', help='Flash version (e.g., 32)')
        set_parser.set_defaults(func=self._cmd_flash_set)
    
    # Command implementations
    
    def _cmd_tools_list(self, args):
        """List available tools"""
        launcher = get_tool_launcher(str(PROJECT_ROOT))
        tools_info = launcher.get_tool_info()
        
        if args.category:
            tools_info = {k: v for k, v in tools_info.items() if v['category'] == args.category}
        
        if args.available:
            tools_info = {k: v for k, v in tools_info.items() if v['available']}
        
        if self.output.json_output:
            self.output.data(tools_info)
        else:
            headers = ["ID", "Name", "Category", "Status", "CLI"]
            rows = [
                [tid, info['name'], info['category'], info['status'], "✓" if info['supports_cli'] else ""]
                for tid, info in tools_info.items()
            ]
            self.output.table(headers, rows)
    
    def _cmd_tools_launch(self, args):
        """Launch a tool"""
        launcher = get_tool_launcher(str(PROJECT_ROOT))
        
        try:
            if args.wait:
                result = launcher.launch(args.tool, args.args, wait=True, capture_output=True)
                self.output.success(f"Tool {args.tool} completed", {
                    "returncode": result.returncode,
                    "stdout": result.stdout[:1000] if result.stdout else None,
                    "stderr": result.stderr[:1000] if result.stderr else None
                })
            else:
                launcher.launch(args.tool, args.args)
                self.output.success(f"Launched {args.tool}")
        except FileNotFoundError as e:
            self.output.error(f"Tool not found: {e}")
        except Exception as e:
            self.output.error(f"Failed to launch: {e}")
    
    def _cmd_tools_stop(self, args):
        """Stop a running tool"""
        launcher = get_tool_launcher(str(PROJECT_ROOT))
        if launcher.stop(args.tool, force=args.force):
            self.output.success(f"Stopped {args.tool}")
        else:
            self.output.error(f"Tool {args.tool} is not running")
    
    def _cmd_tools_status(self, args):
        """Get tool status"""
        launcher = get_tool_launcher(str(PROJECT_ROOT))
        
        if args.tool:
            status = launcher.get_tool_status(args.tool)
            self.output.data({"tool": args.tool, "status": status.value})
        else:
            running = launcher.get_running_tools()
            self.output.data({
                "running_count": len(running),
                "tools": [{"id": tid, "pid": proc.pid} for tid, proc in running.items()]
            })
    
    def _cmd_tools_info(self, args):
        """Get detailed tool info"""
        launcher = get_tool_launcher(str(PROJECT_ROOT))
        tools_info = launcher.get_tool_info()
        
        if args.tool in tools_info:
            self.output.data(tools_info[args.tool])
        else:
            self.output.error(f"Unknown tool: {args.tool}")
    
    def _cmd_swf_info(self, args):
        """Display SWF information"""
        swftools = SWFToolsWrapper()
        
        if not os.path.exists(args.file):
            self.output.error(f"File not found: {args.file}")
            return
            
        info = swftools.get_swf_info(args.file)
        self.output.data(info)
    
    def _cmd_swf_decompile(self, args):
        """Decompile SWF"""
        ffdec = FFDecWrapper()
        
        if not ffdec.is_available:
            self.output.error("FFDec not available")
            return
            
        output_dir = args.output or os.path.splitext(args.file)[0] + "_decompiled"
        result = ffdec.export_scripts(args.file, output_dir, format=args.format)
        
        if result.returncode == 0:
            self.output.success(f"Decompiled to {output_dir}")
        else:
            self.output.error(f"Decompilation failed: {result.stderr}")
    
    def _cmd_swf_export(self, args):
        """Export assets from SWF"""
        ffdec = FFDecWrapper()
        
        if not ffdec.is_available:
            self.output.error("FFDec not available")
            return
        
        type_map = {
            'scripts': ffdec.export_scripts,
            'images': ffdec.export_images,
            'sounds': ffdec.export_sounds,
            'all': ffdec.export_all
        }
        
        export_func = type_map.get(args.type, ffdec.export_all)
        result = export_func(args.file, args.output)
        
        if result.returncode == 0:
            self.output.success(f"Exported {args.type} to {args.output}")
        else:
            self.output.error(f"Export failed: {result.stderr}")
    
    def _cmd_swf_strings(self, args):
        """Extract strings from SWF"""
        launcher = get_tool_launcher(str(PROJECT_ROOT))
        strings = launcher.run_swfstrings(args.file)
        
        if args.filter:
            strings = [s for s in strings if args.filter.lower() in s.lower()]
        
        self.output.data({"count": len(strings), "strings": strings[:100]})
    
    def _cmd_swf_dump(self, args):
        """Dump SWF structure"""
        launcher = get_tool_launcher(str(PROJECT_ROOT))
        result = launcher.run_swfdump(args.file, ["-t"])
        
        if result.returncode == 0:
            if args.output:
                with open(args.output, 'w') as f:
                    f.write(result.stdout)
                self.output.success(f"Dumped to {args.output}")
            else:
                self.output.data({"structure": result.stdout[:5000]})
        else:
            self.output.error(f"Dump failed: {result.stderr}")
    
    def _cmd_sol_read(self, args):
        """Read SOL file"""
        sol = SOLManager()
        
        try:
            data = sol.read_sol(args.file)
            if args.key:
                if args.key in data:
                    self.output.data({args.key: data[args.key]})
                else:
                    self.output.error(f"Key not found: {args.key}")
            else:
                self.output.data(data)
        except Exception as e:
            self.output.error(f"Failed to read SOL: {e}")
    
    def _cmd_sol_write(self, args):
        """Write SOL file"""
        sol = SOLManager()
        
        try:
            data = sol.read_sol(args.file) if os.path.exists(args.file) else {}
            data[args.key] = args.value
            sol.write_sol(args.file, data)
            self.output.success(f"Written {args.key} to {args.file}")
        except Exception as e:
            self.output.error(f"Failed to write SOL: {e}")
    
    def _cmd_sol_find(self, args):
        """Find SOL files"""
        sol = SOLManager()
        files = sol.find_sol_files(args.pattern)
        self.output.data({"count": len(files), "files": files[:50]})
    
    def _cmd_sol_export(self, args):
        """Export SOL to JSON"""
        sol = SOLManager()
        
        try:
            data = sol.read_sol(args.file)
            json_str = json.dumps(data, indent=2, default=str)
            
            if args.output:
                with open(args.output, 'w') as f:
                    f.write(json_str)
                self.output.success(f"Exported to {args.output}")
            else:
                print(json_str)
        except Exception as e:
            self.output.error(f"Failed to export: {e}")
    
    def _cmd_search(self, args):
        """Code search"""
        search = get_search_engine()
        
        search_path = args.path or str(PROJECT_ROOT / "swf")
        results = search.search(args.query, search_path, limit=args.limit)
        
        self.output.data({
            "query": args.query,
            "count": len(results),
            "results": results[:args.limit]
        })
    
    def _cmd_ffdec(self, args):
        """Pass-through to FFDec CLI"""
        launcher = get_tool_launcher(str(PROJECT_ROOT))
        
        try:
            result = launcher.run_ffdec_cli(args.ffdec_args)
            if result.returncode == 0:
                self.output.success("FFDec command completed", {"output": result.stdout})
            else:
                self.output.error(f"FFDec error: {result.stderr}")
        except Exception as e:
            self.output.error(f"FFDec failed: {e}")
    
    def _cmd_project_new(self, args):
        """Create new project"""
        from src.core.project import SvonyProject
        
        path = args.path or os.path.join(os.getcwd(), args.name)
        project = SvonyProject(args.name, path)
        project.create(template=args.template)
        
        self.output.success(f"Created project: {args.name}", {"path": path})
    
    def _cmd_project_list(self, args):
        """List recent projects"""
        recent = self.config.get("recent_projects", [])[:args.count]
        self.output.data({"projects": recent})
    
    def _cmd_flash_versions(self, args):
        """List available Flash versions"""
        flashlib_dir = PROJECT_ROOT / "resources" / "flashlib"
        versions = []
        
        if flashlib_dir.exists():
            for f in flashlib_dir.glob("playerglobal*.swc"):
                # Extract version from filename
                name = f.stem
                if name.startswith("playerglobal"):
                    ver = name.replace("playerglobal", "").replace("_", ".")
                    versions.append({"version": ver, "file": f.name, "size": f.stat().st_size})
        
        versions.sort(key=lambda x: x['version'])
        self.output.data({"versions": versions})
    
    def _cmd_flash_set(self, args):
        """Set target Flash version"""
        self.config.set("flash_version", args.version)
        self.output.success(f"Flash version set to {args.version}")


def main():
    """Main entry point"""
    cli = SvonyCLI()
    sys.exit(cli.run())


if __name__ == "__main__":
    main()
