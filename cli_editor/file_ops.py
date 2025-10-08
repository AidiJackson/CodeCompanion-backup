"""
Real file operations for CLI code editor with safety checks and backups.
"""

import os
import shutil
from pathlib import Path
from typing import Optional, List, Dict, Any, Tuple
from datetime import datetime
import json
import difflib

class FileOperationError(Exception):
    """Exception raised for file operation errors"""
    pass

class FileOps:
    """Safe file operations with backup and rollback support"""
    
    def __init__(self, workspace: str = ".", backup_dir: str = ".codecompanion/backups"):
        self.workspace = Path(workspace).resolve()
        self.backup_dir = self.workspace / backup_dir
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        self.operation_log: List[Dict[str, Any]] = []
    
    def _validate_path(self, file_path: str) -> Path:
        """Validate and sanitize path to prevent traversal attacks"""
        # Resolve the full path
        full_path = (self.workspace / file_path).resolve()
        
        # Check if path is within workspace using is_relative_to (Python 3.9+)
        try:
            full_path.relative_to(self.workspace)
        except ValueError:
            raise FileOperationError(
                f"Access denied: Path '{file_path}' is outside workspace"
            )
        
        return full_path
    
    def _create_backup(self, file_path: Path) -> Optional[Path]:
        """Create a timestamped backup of a file"""
        if not file_path.exists():
            return None
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        rel_path = file_path.relative_to(self.workspace)
        backup_path = self.backup_dir / f"{rel_path.parent / rel_path.stem}_{timestamp}{rel_path.suffix}"
        backup_path.parent.mkdir(parents=True, exist_ok=True)
        
        shutil.copy2(file_path, backup_path)
        return backup_path
    
    def _log_operation(self, op_type: str, file_path: Path, success: bool, 
                       backup_path: Optional[Path] = None, error: Optional[str] = None):
        """Log file operation for audit trail"""
        self.operation_log.append({
            "timestamp": datetime.now().isoformat(),
            "operation": op_type,
            "file": str(file_path.relative_to(self.workspace)),
            "success": success,
            "backup": str(backup_path) if backup_path else None,
            "error": error
        })
    
    def read_file(self, file_path: str, offset: Optional[int] = None, 
                  limit: Optional[int] = None) -> str:
        """Read file contents with optional line range"""
        path = self._validate_path(file_path)
        
        if not path.exists():
            raise FileOperationError(f"File not found: {file_path}")
        
        if not path.is_file():
            raise FileOperationError(f"Not a file: {file_path}")
        
        try:
            with open(path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            if offset is not None or limit is not None:
                start = (offset or 1) - 1  # Convert to 0-indexed
                end = start + (limit if limit else len(lines))
                lines = lines[start:end]
            
            content = ''.join(lines)
            self._log_operation("read", path, True)
            return content
        
        except Exception as e:
            self._log_operation("read", path, False, error=str(e))
            raise FileOperationError(f"Error reading {file_path}: {e}")
    
    def write_file(self, file_path: str, content: str, create_backup: bool = True) -> Dict[str, Any]:
        """Write content to file with optional backup"""
        path = self._validate_path(file_path)
        backup_path = None
        
        try:
            # Create backup if file exists
            if create_backup and path.exists():
                backup_path = self._create_backup(path)
            
            # Ensure parent directory exists
            path.parent.mkdir(parents=True, exist_ok=True)
            
            # Write content
            with open(path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            self._log_operation("write", path, True, backup_path)
            
            return {
                "success": True,
                "file": str(path.relative_to(self.workspace)),
                "size": len(content),
                "backup": str(backup_path) if backup_path else None
            }
        
        except Exception as e:
            self._log_operation("write", path, False, error=str(e))
            raise FileOperationError(f"Error writing {file_path}: {e}")
    
    def edit_file(self, file_path: str, old_string: str, new_string: str, 
                  replace_all: bool = False) -> Dict[str, Any]:
        """Edit file by replacing old_string with new_string"""
        path = self._validate_path(file_path)
        
        if not path.exists():
            raise FileOperationError(f"File not found: {file_path}")
        
        try:
            # Create backup
            backup_path = self._create_backup(path)
            
            # Read current content
            with open(path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Perform replacement
            if replace_all:
                new_content = content.replace(old_string, new_string)
                count = content.count(old_string)
            else:
                new_content = content.replace(old_string, new_string, 1)
                count = 1 if old_string in content else 0
            
            if count == 0:
                raise FileOperationError(f"String not found in {file_path}")
            
            # Write new content
            with open(path, 'w', encoding='utf-8') as f:
                f.write(new_content)
            
            self._log_operation("edit", path, True, backup_path)
            
            return {
                "success": True,
                "file": str(path.relative_to(self.workspace)),
                "replacements": count,
                "backup": str(backup_path)
            }
        
        except Exception as e:
            self._log_operation("edit", path, False, error=str(e))
            raise FileOperationError(f"Error editing {file_path}: {e}")
    
    def create_file(self, file_path: str, content: str = "") -> Dict[str, Any]:
        """Create a new file"""
        path = self.workspace / file_path
        
        if path.exists():
            raise FileOperationError(f"File already exists: {file_path}")
        
        return self.write_file(file_path, content, create_backup=False)
    
    def delete_file(self, file_path: str, create_backup: bool = True) -> Dict[str, Any]:
        """Delete a file with optional backup"""
        path = self._validate_path(file_path)
        
        if not path.exists():
            raise FileOperationError(f"File not found: {file_path}")
        
        try:
            backup_path = None
            if create_backup:
                backup_path = self._create_backup(path)
            
            path.unlink()
            
            self._log_operation("delete", path, True, backup_path)
            
            return {
                "success": True,
                "file": str(path.relative_to(self.workspace)),
                "backup": str(backup_path) if backup_path else None
            }
        
        except Exception as e:
            self._log_operation("delete", path, False, error=str(e))
            raise FileOperationError(f"Error deleting {file_path}: {e}")
    
    def move_file(self, source: str, destination: str) -> Dict[str, Any]:
        """Move/rename a file"""
        src_path = self._validate_path(source)
        dst_path = self._validate_path(destination)
        
        if not src_path.exists():
            raise FileOperationError(f"Source file not found: {source}")
        
        if dst_path.exists():
            raise FileOperationError(f"Destination already exists: {destination}")
        
        try:
            dst_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(src_path), str(dst_path))
            
            self._log_operation("move", src_path, True)
            
            return {
                "success": True,
                "from": str(src_path.relative_to(self.workspace)),
                "to": str(dst_path.relative_to(self.workspace))
            }
        
        except Exception as e:
            self._log_operation("move", src_path, False, error=str(e))
            raise FileOperationError(f"Error moving {source} to {destination}: {e}")
    
    def list_files(self, directory: str = ".", pattern: str = "*", recursive: bool = False) -> List[str]:
        """List files in directory matching pattern"""
        dir_path = self._validate_path(directory)
        
        if not dir_path.exists():
            raise FileOperationError(f"Directory not found: {directory}")
        
        try:
            if recursive:
                files = list(dir_path.rglob(pattern))
            else:
                files = list(dir_path.glob(pattern))
            
            # Return relative paths
            return [str(f.relative_to(self.workspace)) for f in files if f.is_file()]
        
        except Exception as e:
            raise FileOperationError(f"Error listing files in {directory}: {e}")
    
    def get_diff(self, file_path: str, new_content: str) -> str:
        """Generate diff between current file and new content"""
        path = self._validate_path(file_path)
        
        if not path.exists():
            # New file
            return f"+++ New file: {file_path}\n" + "\n".join(f"+ {line}" for line in new_content.splitlines())
        
        with open(path, 'r', encoding='utf-8') as f:
            old_content = f.read()
        
        diff = difflib.unified_diff(
            old_content.splitlines(keepends=True),
            new_content.splitlines(keepends=True),
            fromfile=f"a/{file_path}",
            tofile=f"b/{file_path}"
        )
        
        return ''.join(diff)
    
    def rollback(self, file_path: str, backup_time: Optional[str] = None) -> Dict[str, Any]:
        """Rollback file to a previous backup"""
        path = self._validate_path(file_path)
        rel_path = path.relative_to(self.workspace)
        
        # Find backups for this file
        backup_pattern = f"{rel_path.parent / rel_path.stem}_*{rel_path.suffix}"
        backups = sorted(self.backup_dir.glob(str(backup_pattern)), reverse=True)
        
        if not backups:
            raise FileOperationError(f"No backups found for {file_path}")
        
        # Use latest backup or specific one
        if backup_time:
            backup = next((b for b in backups if backup_time in str(b)), None)
            if not backup:
                raise FileOperationError(f"Backup not found for time: {backup_time}")
        else:
            backup = backups[0]
        
        try:
            shutil.copy2(backup, path)
            self._log_operation("rollback", path, True, backup)
            
            return {
                "success": True,
                "file": str(path.relative_to(self.workspace)),
                "restored_from": str(backup)
            }
        
        except Exception as e:
            self._log_operation("rollback", path, False, error=str(e))
            raise FileOperationError(f"Error rolling back {file_path}: {e}")
    
    def save_operation_log(self) -> str:
        """Save operation log to file"""
        log_path = self.backup_dir / "operations.jsonl"
        
        with open(log_path, 'a', encoding='utf-8') as f:
            for op in self.operation_log:
                f.write(json.dumps(op) + '\n')
        
        self.operation_log.clear()
        return str(log_path)
