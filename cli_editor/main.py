#!/usr/bin/env python3
"""
Main entry point for CodeCompanion CLI Code Editor.
"""

import argparse
import sys
from pathlib import Path

def main():
    parser = argparse.ArgumentParser(
        description="CodeCompanion CLI Code Editor - AI-powered terminal code editing",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Start interactive mode in current directory
  python -m cli_editor
  
  # Start in specific directory
  python -m cli_editor /path/to/project
  
  # Disable git integration
  python -m cli_editor --no-git
  
  # Quick file operations
  python -m cli_editor read myfile.py
  python -m cli_editor list "*.py"
  python -m cli_editor git status
        """
    )
    
    parser.add_argument(
        "workspace",
        nargs="?",
        default=".",
        help="Workspace directory (default: current directory)"
    )
    
    parser.add_argument(
        "--no-git",
        action="store_true",
        help="Disable git integration"
    )
    
    parser.add_argument(
        "command",
        nargs="*",
        help="Command to execute (if not provided, starts interactive mode)"
    )
    
    args = parser.parse_args()
    
    workspace = Path(args.workspace).resolve()
    
    if not workspace.exists():
        print(f"Error: Workspace directory not found: {workspace}", file=sys.stderr)
        sys.exit(1)
    
    # Check if we have a command to execute
    if args.command:
        # Execute single command and exit
        from .interactive import InteractiveCLI
        
        cli = InteractiveCLI(str(workspace), use_git=not args.no_git)
        
        # Parse command
        command = args.command[0].lower()
        cmd_args = args.command[1:] if len(args.command) > 1 else []
        
        # Execute command
        cli._process_command(command, cmd_args)
    else:
        # Start interactive mode
        from .interactive import start_interactive_cli
        
        start_interactive_cli(str(workspace), use_git=not args.no_git)


if __name__ == "__main__":
    main()
