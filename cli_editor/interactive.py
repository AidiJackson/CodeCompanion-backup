"""
Interactive CLI mode with AI-powered code editing.
"""

import asyncio
from typing import Optional, List, Dict, Any
from pathlib import Path
import sys

from rich.console import Console
from rich.prompt import Prompt, Confirm
from rich.panel import Panel
from rich.syntax import Syntax
from rich.table import Table
from rich import print as rprint

from .file_ops import FileOps, FileOperationError
from .git_ops import GitOps, GitOperationError

class InteractiveCLI:
    """Interactive CLI for AI-powered code editing"""
    
    def __init__(self, workspace: str = ".", use_git: bool = True):
        self.console = Console()
        self.file_ops = FileOps(workspace)
        self.git_ops = GitOps(workspace) if use_git else None
        self.workspace = Path(workspace).resolve()
        self.running = True
        self.context = {
            "current_file": None,
            "last_edit": None,
            "session_edits": []
        }
    
    def _print_header(self):
        """Print CLI header"""
        self.console.print(Panel.fit(
            "[bold cyan]CodeCompanion CLI Code Editor[/bold cyan]\n"
            "AI-powered terminal code editing tool",
            border_style="cyan"
        ))
    
    def _print_help(self):
        """Print available commands"""
        table = Table(title="Available Commands", show_header=True)
        table.add_column("Command", style="cyan", width=20)
        table.add_column("Description", style="white")
        
        commands = [
            ("read <file>", "Read and display file contents"),
            ("write <file>", "Write/create a new file"),
            ("edit <file>", "Edit an existing file"),
            ("delete <file>", "Delete a file (with backup)"),
            ("move <src> <dst>", "Move/rename a file"),
            ("list [dir]", "List files in directory"),
            ("diff <file>", "Show changes to a file"),
            ("git status", "Show git status"),
            ("git commit <msg>", "Commit changes"),
            ("git branch <name>", "Create a new branch"),
            ("git log", "Show commit history"),
            ("rollback <file>", "Rollback file to previous version"),
            ("help", "Show this help message"),
            ("exit / quit", "Exit the CLI"),
        ]
        
        for cmd, desc in commands:
            table.add_row(cmd, desc)
        
        self.console.print(table)
    
    def _handle_read(self, args: List[str]):
        """Handle read command"""
        if not args:
            self.console.print("[red]Usage: read <file>[/red]")
            return
        
        file_path = args[0]
        
        try:
            content = self.file_ops.read_file(file_path)
            self.context["current_file"] = file_path
            
            # Detect language for syntax highlighting
            ext = Path(file_path).suffix.lstrip('.')
            lang_map = {
                'py': 'python', 'js': 'javascript', 'ts': 'typescript',
                'java': 'java', 'cpp': 'cpp', 'c': 'c', 'rs': 'rust',
                'go': 'go', 'rb': 'ruby', 'php': 'php', 'html': 'html',
                'css': 'css', 'json': 'json', 'yaml': 'yaml', 'yml': 'yaml',
                'md': 'markdown', 'sh': 'bash', 'sql': 'sql'
            }
            
            lang = lang_map.get(ext, 'text')
            
            syntax = Syntax(content, lang, theme="monokai", line_numbers=True)
            self.console.print(Panel(syntax, title=f"[cyan]{file_path}[/cyan]", border_style="blue"))
            
        except FileOperationError as e:
            self.console.print(f"[red]Error: {e}[/red]")
    
    def _handle_write(self, args: List[str]):
        """Handle write command"""
        if not args:
            self.console.print("[red]Usage: write <file>[/red]")
            return
        
        file_path = args[0]
        
        self.console.print("[yellow]Enter file content (Ctrl+D or type '---END---' on a new line to finish):[/yellow]")
        
        lines = []
        try:
            while True:
                line = input()
                if line == "---END---":
                    break
                lines.append(line)
        except EOFError:
            pass
        
        content = '\n'.join(lines)
        
        try:
            result = self.file_ops.write_file(file_path, content)
            self.context["last_edit"] = {"type": "write", "file": file_path}
            self.context["session_edits"].append(result)
            
            self.console.print(f"[green]✓ Written {result['size']} bytes to {file_path}[/green]")
            
            if result.get('backup'):
                self.console.print(f"[dim]Backup created: {result['backup']}[/dim]")
        
        except FileOperationError as e:
            self.console.print(f"[red]Error: {e}[/red]")
    
    def _handle_edit(self, args: List[str]):
        """Handle edit command"""
        if not args:
            self.console.print("[red]Usage: edit <file>[/red]")
            return
        
        file_path = args[0]
        
        try:
            # First show the file
            content = self.file_ops.read_file(file_path)
            self.console.print(f"[cyan]Current content of {file_path}:[/cyan]")
            self.console.print(content[:500] + ("..." if len(content) > 500 else ""))
            
            old_str = Prompt.ask("\n[yellow]String to replace[/yellow]")
            new_str = Prompt.ask("[yellow]Replace with[/yellow]")
            replace_all = Confirm.ask("Replace all occurrences?", default=False)
            
            result = self.file_ops.edit_file(file_path, old_str, new_str, replace_all)
            self.context["last_edit"] = {"type": "edit", "file": file_path}
            self.context["session_edits"].append(result)
            
            self.console.print(f"[green]✓ Made {result['replacements']} replacement(s) in {file_path}[/green]")
            
            if result.get('backup'):
                self.console.print(f"[dim]Backup: {result['backup']}[/dim]")
        
        except FileOperationError as e:
            self.console.print(f"[red]Error: {e}[/red]")
    
    def _handle_delete(self, args: List[str]):
        """Handle delete command"""
        if not args:
            self.console.print("[red]Usage: delete <file>[/red]")
            return
        
        file_path = args[0]
        
        if not Confirm.ask(f"[yellow]Delete {file_path}?[/yellow]", default=False):
            self.console.print("[dim]Cancelled[/dim]")
            return
        
        try:
            result = self.file_ops.delete_file(file_path)
            self.context["last_edit"] = {"type": "delete", "file": file_path}
            
            self.console.print(f"[green]✓ Deleted {file_path}[/green]")
            
            if result.get('backup'):
                self.console.print(f"[dim]Backup: {result['backup']}[/dim]")
        
        except FileOperationError as e:
            self.console.print(f"[red]Error: {e}[/red]")
    
    def _handle_list(self, args: List[str]):
        """Handle list command"""
        directory = args[0] if args else "."
        pattern = args[1] if len(args) > 1 else "*"
        
        try:
            files = self.file_ops.list_files(directory, pattern)
            
            if not files:
                self.console.print(f"[dim]No files found in {directory}[/dim]")
                return
            
            table = Table(title=f"Files in {directory}")
            table.add_column("File", style="cyan")
            table.add_column("Type", style="yellow")
            
            for f in sorted(files):
                ext = Path(f).suffix or "no extension"
                table.add_row(f, ext)
            
            self.console.print(table)
        
        except FileOperationError as e:
            self.console.print(f"[red]Error: {e}[/red]")
    
    def _handle_git_status(self):
        """Handle git status command"""
        if not self.git_ops:
            self.console.print("[red]Git integration not enabled[/red]")
            return
        
        try:
            status = self.git_ops.status()
            
            if status["clean"]:
                self.console.print("[green]✓ Working tree clean[/green]")
                return
            
            table = Table(title="Git Status")
            table.add_column("Status", style="yellow")
            table.add_column("Files", style="white")
            
            if status["modified"]:
                table.add_row("Modified", "\n".join(status["modified"]))
            if status["added"]:
                table.add_row("Added", "\n".join(status["added"]))
            if status["deleted"]:
                table.add_row("Deleted", "\n".join(status["deleted"]))
            if status["untracked"]:
                table.add_row("Untracked", "\n".join(status["untracked"]))
            
            self.console.print(table)
        
        except GitOperationError as e:
            self.console.print(f"[red]Git error: {e}[/red]")
    
    def _handle_git_commit(self, args: List[str]):
        """Handle git commit command"""
        if not self.git_ops:
            self.console.print("[red]Git integration not enabled[/red]")
            return
        
        if not args:
            self.console.print("[red]Usage: git commit <message>[/red]")
            return
        
        message = ' '.join(args)
        
        try:
            # Stage all changes
            self.git_ops.add()
            
            # Commit
            result = self.git_ops.commit(message)
            
            self.console.print(f"[green]✓ Committed: {result['commit']} - {message}[/green]")
        
        except GitOperationError as e:
            self.console.print(f"[red]Git error: {e}[/red]")
    
    def _handle_git_log(self):
        """Handle git log command"""
        if not self.git_ops:
            self.console.print("[red]Git integration not enabled[/red]")
            return
        
        try:
            commits = self.git_ops.log(limit=10)
            
            table = Table(title="Recent Commits")
            table.add_column("Hash", style="yellow")
            table.add_column("Author", style="cyan")
            table.add_column("Date", style="dim")
            table.add_column("Message", style="white")
            
            for commit in commits:
                table.add_row(
                    commit["hash"],
                    commit["author"],
                    commit["date"],
                    commit["message"]
                )
            
            self.console.print(table)
        
        except GitOperationError as e:
            self.console.print(f"[red]Git error: {e}[/red]")
    
    def _handle_rollback(self, args: List[str]):
        """Handle rollback command"""
        if not args:
            self.console.print("[red]Usage: rollback <file>[/red]")
            return
        
        file_path = args[0]
        
        try:
            result = self.file_ops.rollback(file_path)
            
            self.console.print(f"[green]✓ Rolled back {file_path}[/green]")
            self.console.print(f"[dim]Restored from: {result['restored_from']}[/dim]")
        
        except FileOperationError as e:
            self.console.print(f"[red]Error: {e}[/red]")
    
    def _process_command(self, command: str, args: List[str]):
        """Process a command"""
        if command == "read":
            self._handle_read(args)
        elif command == "write":
            self._handle_write(args)
        elif command == "edit":
            self._handle_edit(args)
        elif command == "delete":
            self._handle_delete(args)
        elif command == "move" and len(args) >= 2:
            try:
                result = self.file_ops.move_file(args[0], args[1])
                self.console.print(f"[green]✓ Moved {args[0]} to {args[1]}[/green]")
            except FileOperationError as e:
                self.console.print(f"[red]Error: {e}[/red]")
        elif command == "list":
            self._handle_list(args)
        elif command == "git":
            if not self.git_ops:
                self.console.print("[red]Git integration disabled. Start with --no-git flag to disable.[/red]")
                return
            
            if not args:
                self.console.print("[red]Usage: git <subcommand>[/red]")
                return
            
            subcmd = args[0]
            if subcmd == "status":
                self._handle_git_status()
            elif subcmd == "commit":
                self._handle_git_commit(args[1:])
            elif subcmd == "log":
                self._handle_git_log()
            elif subcmd == "branch" and len(args) > 1:
                try:
                    result = self.git_ops.create_branch(args[1])
                    self.console.print(f"[green]✓ Created branch: {args[1]}[/green]")
                except GitOperationError as e:
                    self.console.print(f"[red]Git error: {e}[/red]")
            else:
                self.console.print(f"[red]Unknown git command: {subcmd}[/red]")
        elif command == "rollback":
            self._handle_rollback(args)
        elif command == "help":
            self._print_help()
        elif command in ["exit", "quit"]:
            self.running = False
        else:
            self.console.print(f"[red]Unknown command: {command}. Type 'help' for available commands.[/red]")
    
    def run(self):
        """Run interactive CLI loop"""
        self._print_header()
        self.console.print("\n[dim]Type 'help' for available commands, 'exit' to quit[/dim]\n")
        
        while self.running:
            try:
                # Get user input
                user_input = Prompt.ask("\n[bold cyan]codecompanion[/bold cyan]")
                
                if not user_input.strip():
                    continue
                
                # Parse command and arguments
                parts = user_input.strip().split()
                command = parts[0].lower()
                args = parts[1:] if len(parts) > 1 else []
                
                # Process command
                self._process_command(command, args)
            
            except KeyboardInterrupt:
                self.console.print("\n[yellow]Use 'exit' to quit[/yellow]")
                continue
            except EOFError:
                break
            except Exception as e:
                self.console.print(f"[red]Error: {e}[/red]")
        
        # Save operation log
        if self.context["session_edits"]:
            log_path = self.file_ops.save_operation_log()
            self.console.print(f"\n[dim]Session log saved to: {log_path}[/dim]")
        
        self.console.print("\n[cyan]Goodbye! 👋[/cyan]")


def start_interactive_cli(workspace: str = ".", use_git: bool = True):
    """Start the interactive CLI"""
    cli = InteractiveCLI(workspace, use_git)
    cli.run()


if __name__ == "__main__":
    import sys
    workspace = sys.argv[1] if len(sys.argv) > 1 else "."
    start_interactive_cli(workspace)
