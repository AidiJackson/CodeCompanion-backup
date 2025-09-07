import os
import sys
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List
from dataclasses import dataclass
from enum import Enum

class EnvironmentType(Enum):
    LOCAL = "local"
    REPLIT = "replit" 
    DOCKER = "docker"
    UNKNOWN = "unknown"

@dataclass
class EnvironmentCapabilities:
    environment_type: EnvironmentType
    can_write_files: bool
    can_execute_commands: bool
    can_install_packages: bool
    workspace_directory: str
    python_executable: str
    max_file_size_bytes: int
    restrictions: List[str]
    
    def to_dict(self) -> Dict:
        return {
            'environment': self.environment_type.value,
            'capabilities': {
                'write_files': self.can_write_files,
                'execute_commands': self.can_execute_commands,
                'install_packages': self.can_install_packages,
            },
            'limits': {'max_file_size': self.max_file_size_bytes},
            'restrictions': self.restrictions,
        }

def detect_environment() -> EnvironmentType:
    if any(key in os.environ for key in ['REPL_ID', 'REPLIT_DB_URL']):
        return EnvironmentType.REPLIT
    if Path('/.dockerenv').exists():
        return EnvironmentType.DOCKER
    return EnvironmentType.LOCAL

def test_capability(capability: str) -> bool:
    if capability == 'write_files':
        try:
            test_file = Path(tempfile.gettempdir()) / '.test'
            test_file.write_text('test')
            test_file.unlink()
            return True
        except Exception:
            return False
    elif capability == 'execute_commands':
        try:
            result = subprocess.run(['echo', 'test'], capture_output=True, timeout=5)
            return result.returncode == 0
        except Exception:
            return False
    return False

def get_environment_capabilities() -> EnvironmentCapabilities:
    env_type = detect_environment()
    can_write = test_capability('write_files')
    can_execute = test_capability('execute_commands')
    
    return EnvironmentCapabilities(
        environment_type=env_type,
        can_write_files=can_write,
        can_execute_commands=can_execute,
        can_install_packages=can_execute,
        workspace_directory=os.getcwd(),
        python_executable=sys.executable,
        max_file_size_bytes=10 * 1024 * 1024,
        restrictions=[] if can_write and can_execute else ['limited_access'],
    )

def is_environment_safe_for_operation(operation: str) -> bool:
    caps = get_environment_capabilities()
    if operation == 'file_write':
        return caps.can_write_files
    elif operation == 'command_execution':
        return caps.can_execute_commands
    return False