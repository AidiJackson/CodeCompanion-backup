import asyncio
import subprocess
import tempfile
import shutil
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime

from .environment_detection import get_environment_capabilities

@dataclass
class CommandResult:
    success: bool
    return_code: int
    stdout: str
    stderr: str
    command: str
    working_directory: str
    execution_time_seconds: float
    timestamp: datetime
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'success': self.success,
            'return_code': self.return_code,
            'stdout': self.stdout,
            'stderr': self.stderr,
            'command': self.command,
            'execution_time': self.execution_time_seconds,
            'timestamp': self.timestamp.isoformat(),
        }

@dataclass
class FileOperation:
    operation_type: str
    file_path: str
    success: bool
    file_size: int = 0
    backup_created: bool = False
    backup_path: Optional[str] = None
    error_message: Optional[str] = None
    timestamp: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'operation': self.operation_type,
            'file_path': self.file_path,
            'success': self.success,
            'file_size': self.file_size,
            'error_message': self.error_message,
            'timestamp': self.timestamp.isoformat(),
        }

class SafeShellExecutor:
    def __init__(self, workspace_directory: Optional[str] = None):
        self.capabilities = get_environment_capabilities()
        self.workspace = Path(workspace_directory) if workspace_directory else Path(self.capabilities.workspace_directory)
        self.temp_workspace: Optional[Path] = None
        self.command_history: List[CommandResult] = []
        self.file_operations: List[FileOperation] = []
        self._setup_workspace()
    
    def _setup_workspace(self):
        if self.capabilities.can_write_files:
            try:
                self.workspace.mkdir(parents=True, exist_ok=True)
                return
            except PermissionError:
                pass
        
        try:
            self.temp_workspace = Path(tempfile.mkdtemp(prefix='codecompanion_'))
        except Exception:
            raise RuntimeError("No writable workspace available")
    
    @property
    def effective_workspace(self) -> Path:
        return self.temp_workspace if self.temp_workspace else self.workspace
    
    def _is_command_safe(self, command: str) -> bool:
        dangerous = ['rm -rf /', 'format', 'shutdown', 'reboot', 'mkfs']
        return not any(danger in command.lower() for danger in dangerous)
    
    async def execute_command(self, command: str, timeout: int = 30) -> CommandResult:
        start_time = datetime.now()
        work_dir = self.effective_workspace
        
        if not self.capabilities.can_execute_commands:
            return CommandResult(
                success=False, return_code=-1, stdout="", 
                stderr="Command execution not allowed",
                command=command, working_directory=str(work_dir),
                execution_time_seconds=0.0, timestamp=start_time,
            )
        
        if not self._is_command_safe(command):
            return CommandResult(
                success=False, return_code=-1, stdout="",
                stderr="Command blocked for safety",
                command=command, working_directory=str(work_dir),
                execution_time_seconds=0.0, timestamp=start_time,
            )
        
        try:
            # Use create_subprocess_exec instead of create_subprocess_shell to prevent injection
            import shlex
            cmd_parts = shlex.split(command)
            process = await asyncio.create_subprocess_exec(
                *cmd_parts, cwd=work_dir,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            
            stdout, stderr = await asyncio.wait_for(
                process.communicate(), timeout=timeout
            )
            
            execution_time = (datetime.now() - start_time).total_seconds()
            
            result = CommandResult(
                success=process.returncode == 0,
                return_code=process.returncode,
                stdout=stdout.decode() if stdout else "",
                stderr=stderr.decode() if stderr else "",
                command=command,
                working_directory=str(work_dir),
                execution_time_seconds=execution_time,
                timestamp=start_time,
            )
            
        except Exception as e:
            result = CommandResult(
                success=False, return_code=-1, stdout="",
                stderr=f"Execution error: {str(e)}",
                command=command, working_directory=str(work_dir),
                execution_time_seconds=(datetime.now() - start_time).total_seconds(),
                timestamp=start_time,
            )
        
        self.command_history.append(result)
        return result
    
    async def read_file(self, file_path: str) -> Tuple[bool, str, Optional[str]]:
        path = Path(file_path)
        operation = FileOperation('read', str(path), False)
        
        try:
            if not path.exists():
                operation.error_message = f"File not found: {file_path}"
                self.file_operations.append(operation)
                return False, "", operation.error_message
            
            content = path.read_text()
            operation.success = True
            operation.file_size = len(content)
            self.file_operations.append(operation)
            return True, content, None
            
        except Exception as e:
            operation.error_message = str(e)
            self.file_operations.append(operation)
            return False, "", str(e)
    
    async def write_file(self, file_path: str, content: str, create_backup: bool = True) -> FileOperation:
        path = Path(file_path)
        operation = FileOperation('write', str(path), False, len(content))
        
        if not self.capabilities.can_write_files:
            operation.error_message = "File writing not allowed"
            self.file_operations.append(operation)
            return operation
        
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            
            if create_backup and path.exists():
                backup_path = path.with_suffix(path.suffix + '.bak')
                shutil.copy2(path, backup_path)
                operation.backup_created = True
                operation.backup_path = str(backup_path)
            
            path.write_text(content)
            operation.success = True
            self.file_operations.append(operation)
            return operation
            
        except Exception as e:
            operation.error_message = str(e)
            self.file_operations.append(operation)
            return operation
    
    async def get_project_structure(self, max_depth: int = 3) -> Dict[str, Any]:
        """Get project directory structure safely"""
        try:
            structure = {}
            workspace = self.effective_workspace
            
            def scan_directory(path: Path, current_depth: int = 0) -> Dict[str, Any]:
                if current_depth > max_depth:
                    return {"truncated": True}
                
                items = {}
                try:
                    for item in path.iterdir():
                        if item.name.startswith('.'):
                            continue  # Skip hidden files
                        
                        if item.is_file():
                            items[item.name] = {
                                "type": "file",
                                "size": item.stat().st_size,
                                "extension": item.suffix,
                            }
                        elif item.is_dir():
                            items[item.name] = {
                                "type": "directory",
                                "contents": scan_directory(item, current_depth + 1)
                            }
                except PermissionError:
                    items["permission_denied"] = True
                
                return items
            
            structure = {
                "workspace": str(workspace),
                "environment": self.capabilities.environment_type.value,
                "structure": scan_directory(workspace),
                "scan_timestamp": datetime.now().isoformat(),
            }
            
            return structure
            
        except Exception as e:
            return {
                "error": str(e),
                "workspace": str(self.effective_workspace),
                "environment": self.capabilities.environment_type.value,
            }

_shell_executor: Optional[SafeShellExecutor] = None

def get_shell_executor(workspace: Optional[str] = None) -> SafeShellExecutor:
    global _shell_executor
    if _shell_executor is None or workspace is not None:
        _shell_executor = SafeShellExecutor(workspace)
    return _shell_executor

async def safe_execute(command: str, **kwargs) -> CommandResult:
    return await get_shell_executor().execute_command(command, **kwargs)

async def safe_read_file(file_path: str) -> Tuple[bool, str, Optional[str]]:
    return await get_shell_executor().read_file(file_path)

async def safe_write_file(file_path: str, content: str, **kwargs) -> FileOperation:
    return await get_shell_executor().write_file(file_path, content, **kwargs)