"""
Secure file path validation and normalization.

Provides comprehensive protection against path traversal attacks,
unsafe file operations, and malicious path manipulation.
"""

import os
import re
import logging
from pathlib import Path
from typing import Optional, List, Tuple
from .input_validator import SecurityError, SecurityThreatLevel

logger = logging.getLogger(__name__)

class PathValidator:
    """
    Validates and normalizes file paths for security.
    
    Protects against:
    - Path traversal attacks (../, ..\)
    - Absolute path access outside safe zones
    - Symbolic link attacks  
    - Special file access (/dev, /proc, etc.)
    - Dangerous file extensions
    """
    
    # Safe directory prefixes for absolute paths
    SAFE_ABSOLUTE_PREFIXES = [
        '/tmp/',
        '/var/tmp/', 
        '/workspace/',
        '/home/runner/workspace/',
        '/opt/workspace/',
        '/app/',
        './src/',
        './tests/',
        './docs/',
        './scripts/',
        'src/',
        'tests/',
        'docs/',
        'config.json'
    ]
    
    # Dangerous directories to block
    DANGEROUS_DIRECTORIES = [
        '/etc/',
        '/proc/',
        '/dev/',
        '/sys/',
        '/bin/',
        '/sbin/',
        '/usr/bin/',
        '/usr/sbin/',
        '/boot/',
        '/root/',
        '/.ssh/',
        '/var/log/',
        '/var/run/'
    ]
    
    # Dangerous file extensions 
    DANGEROUS_EXTENSIONS = [
        '.sh', '.bash', '.zsh', '.csh',          # Shell scripts
        '.bat', '.cmd', '.com', '.exe',          # Windows executables
        '.scr', '.pif', '.vbs', '.vbe',          # Windows scripts
        '.js', '.jse', '.jar',                   # Executable scripts
        '.app', '.deb', '.rpm',                  # Application packages
        '.dmg', '.pkg', '.msi',                  # Installers
        '.so', '.dll', '.dylib',                 # Libraries  
        '.bin', '.run'                           # Binary executables
    ]
    
    # File extensions that should only be read, never written
    READ_ONLY_EXTENSIONS = [
        '.conf', '.cfg', '.ini',                 # Config files
        '.passwd', '.shadow', '.group',          # System files
        '.key', '.pem', '.crt', '.cert',         # Security certificates
        '.db', '.sqlite', '.sqlite3'             # Database files
    ]
    
    def __init__(self, 
                 workspace_root: str = '.',
                 allow_absolute_paths: bool = False,
                 strict_extensions: bool = True):
        """
        Initialize the path validator.
        
        Args:
            workspace_root: Root directory for relative paths
            allow_absolute_paths: Whether to allow absolute paths
            strict_extensions: Whether to enforce extension restrictions
        """
        self.workspace_root = os.path.abspath(workspace_root)
        self.allow_absolute_paths = allow_absolute_paths
        self.strict_extensions = strict_extensions
        self.validation_stats = {
            'paths_validated': 0,
            'paths_blocked': 0,
            'threats_by_type': {}
        }
    
    def validate_path(self, file_path: str, operation: str = 'read') -> Tuple[bool, Optional[str], Optional[SecurityError]]:
        """
        Validate a file path for security.
        
        Args:
            file_path: Path to validate
            operation: Operation type ('read', 'write', 'execute')
            
        Returns:
            Tuple of (is_valid, normalized_path, error)
        """
        self.validation_stats['paths_validated'] += 1
        
        try:
            if not file_path or not isinstance(file_path, str):
                error = SecurityError("File path must be a non-empty string", SecurityThreatLevel.LOW)
                self._record_threat("empty_path")
                return False, None, error
            
            # Basic length check
            if len(file_path) > 500:
                error = SecurityError("File path exceeds maximum length", SecurityThreatLevel.MEDIUM)
                self._record_threat("long_path")
                return False, None, error
            
            # Check for null bytes and control characters
            if '\x00' in file_path or any(ord(c) < 32 and c not in '\t\n\r' for c in file_path):
                error = SecurityError("File path contains null bytes or control characters", SecurityThreatLevel.HIGH)
                self._record_threat("control_chars")
                return False, None, error
            
            # Normalize the path
            try:
                normalized_path = self._normalize_path(file_path)
            except Exception as e:
                error = SecurityError(f"Path normalization failed: {str(e)}", SecurityThreatLevel.MEDIUM)
                self._record_threat("normalization_error")
                return False, None, error
            
            # Check for path traversal
            if self._contains_path_traversal(file_path):
                error = SecurityError("Path traversal detected", SecurityThreatLevel.HIGH)
                self._record_threat("path_traversal")
                return False, None, error
            
            # Check if path is within allowed boundaries
            if not self._is_path_within_bounds(normalized_path):
                error = SecurityError("Path outside allowed boundaries", SecurityThreatLevel.HIGH)
                self._record_threat("boundary_violation")
                return False, None, error
            
            # Check for dangerous directories
            if self._is_dangerous_directory(normalized_path):
                error = SecurityError("Access to dangerous directory denied", SecurityThreatLevel.CRITICAL)
                self._record_threat("dangerous_directory")
                return False, None, error
            
            # Check file extension
            if self.strict_extensions:
                ext_validation, ext_error = self._validate_extension(normalized_path, operation)
                if not ext_validation:
                    self._record_threat("dangerous_extension")
                    return False, None, ext_error
            
            # Check for symbolic links (if path exists)
            if os.path.exists(normalized_path) and os.path.islink(normalized_path):
                if not self._is_safe_symlink(normalized_path):
                    error = SecurityError("Unsafe symbolic link detected", SecurityThreatLevel.HIGH)
                    self._record_threat("unsafe_symlink")
                    return False, None, error
            
            logger.debug(f"Path validation passed: {file_path} -> {normalized_path}")
            return True, normalized_path, None
            
        except Exception as e:
            logger.error(f"Path validation error: {e}")
            error = SecurityError(f"Path validation failed: {str(e)}", SecurityThreatLevel.HIGH)
            self._record_threat("validation_error")
            return False, None, error
    
    def _normalize_path(self, file_path: str) -> str:
        """Normalize a file path safely"""
        # Convert to Path object for safe handling
        path = Path(file_path)
        
        # Resolve to absolute path if relative
        if not path.is_absolute():
            path = Path(self.workspace_root) / path
        
        # Resolve any symbolic links and relative components
        try:
            normalized = path.resolve()
            return str(normalized)
        except (OSError, RuntimeError) as e:
            raise SecurityError(f"Path resolution failed: {e}", SecurityThreatLevel.MEDIUM)
    
    def _contains_path_traversal(self, file_path: str) -> bool:
        """Check for path traversal patterns"""
        traversal_patterns = [
            '../',          # Unix path traversal
            '..\\\\',       # Windows path traversal  
            '%2e%2e%2f',    # URL encoded ../
            '%2e%2e%5c',    # URL encoded ..\\
            '..%2f',        # Partial URL encoding
            '..%5c',        # Partial URL encoding
            '%252e%252e%252f',  # Double URL encoding
            '....//',       # Double dot bypass
            '....\\\\\\\\', # Double dot bypass (Windows)
        ]
        
        file_path_lower = file_path.lower()
        
        for pattern in traversal_patterns:
            if pattern in file_path_lower:
                logger.warning(f"Path traversal pattern detected: {pattern} in {file_path}")
                return True
        
        # Check for Unicode/UTF-8 encoded traversal
        try:
            decoded_path = file_path.encode().decode('unicode_escape')
            if decoded_path != file_path:
                for pattern in ['../', '..\\\\']:
                    if pattern in decoded_path:
                        return True
        except:
            pass
        
        return False
    
    def _is_path_within_bounds(self, normalized_path: str) -> bool:
        """Check if path is within allowed boundaries"""
        path_obj = Path(normalized_path)
        
        if path_obj.is_absolute():
            if not self.allow_absolute_paths:
                return False
            
            # Check if it's under a safe prefix
            return any(normalized_path.startswith(prefix) for prefix in self.SAFE_ABSOLUTE_PREFIXES)
        else:
            # Relative paths should be under workspace root
            workspace_path = Path(self.workspace_root).resolve()
            try:
                path_obj.resolve().relative_to(workspace_path)
                return True
            except ValueError:
                return False
    
    def _is_dangerous_directory(self, normalized_path: str) -> bool:
        """Check if path accesses dangerous system directories"""
        for dangerous_dir in self.DANGEROUS_DIRECTORIES:
            if normalized_path.startswith(dangerous_dir):
                logger.warning(f"Access denied to dangerous directory: {normalized_path}")
                return True
        return False
    
    def _validate_extension(self, file_path: str, operation: str) -> Tuple[bool, Optional[SecurityError]]:
        """Validate file extension based on operation"""
        file_ext = Path(file_path).suffix.lower()
        
        # Check for dangerous extensions
        if file_ext in self.DANGEROUS_EXTENSIONS:
            error = SecurityError(f"Dangerous file extension: {file_ext}", SecurityThreatLevel.HIGH)
            return False, error
        
        # Check for read-only extensions during write operations
        if operation in ['write', 'execute'] and file_ext in self.READ_ONLY_EXTENSIONS:
            error = SecurityError(f"Cannot {operation} read-only file type: {file_ext}", SecurityThreatLevel.MEDIUM)
            return False, error
        
        return True, None
    
    def _is_safe_symlink(self, symlink_path: str) -> bool:
        """Check if symbolic link points to safe location"""
        try:
            target = os.readlink(symlink_path)
            
            # Don't allow absolute symlinks unless explicitly allowed
            if os.path.isabs(target) and not self.allow_absolute_paths:
                return False
            
            # Validate the target path
            is_valid, _, _ = self.validate_path(target)
            return is_valid
            
        except OSError:
            return False
    
    def _record_threat(self, threat_type: str):
        """Record threat statistics"""
        self.validation_stats['paths_blocked'] += 1
        self.validation_stats['threats_by_type'][threat_type] = (
            self.validation_stats['threats_by_type'].get(threat_type, 0) + 1
        )
    
    def get_validation_stats(self) -> dict:
        """Get path validation statistics"""
        stats = self.validation_stats.copy()
        if stats['paths_validated'] > 0:
            stats['block_rate'] = stats['paths_blocked'] / stats['paths_validated']
        else:
            stats['block_rate'] = 0.0
        return stats
    
    def create_safe_path(self, filename: str, subdirectory: str = "") -> Tuple[bool, Optional[str], Optional[SecurityError]]:
        """
        Create a safe path within the workspace.
        
        Args:
            filename: Name of the file  
            subdirectory: Optional subdirectory within workspace
            
        Returns:
            Tuple of (success, safe_path, error)
        """
        try:
            # Sanitize filename
            safe_filename = self._sanitize_filename(filename)
            if not safe_filename:
                error = SecurityError("Invalid filename after sanitization", SecurityThreatLevel.MEDIUM)
                return False, None, error
            
            # Build path
            if subdirectory:
                safe_subdir = self._sanitize_filename(subdirectory)
                safe_path = os.path.join(self.workspace_root, safe_subdir, safe_filename)
            else:
                safe_path = os.path.join(self.workspace_root, safe_filename)
            
            # Validate the constructed path
            is_valid, normalized_path, error = self.validate_path(safe_path, 'write')
            return is_valid, normalized_path, error
            
        except Exception as e:
            error = SecurityError(f"Safe path creation failed: {str(e)}", SecurityThreatLevel.MEDIUM)
            return False, None, error
    
    def _sanitize_filename(self, filename: str) -> str:
        """Sanitize a filename by removing dangerous characters"""
        if not filename:
            return ""
        
        # Remove or replace dangerous characters
        # Keep only alphanumeric, dots, dashes, underscores
        safe_filename = re.sub(r'[^a-zA-Z0-9.\-_]', '_', filename)
        
        # Ensure it doesn't start with dot or dash
        safe_filename = re.sub(r'^[.\-]+', '', safe_filename)
        
        # Limit length
        if len(safe_filename) > 100:
            name_part = safe_filename[:80]
            ext_part = safe_filename[-20:] if '.' in safe_filename[-20:] else ''
            safe_filename = name_part + ext_part
        
        return safe_filename