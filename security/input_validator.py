"""
Comprehensive input validation and sanitization for security.

This module provides robust validation against:
- Path traversal attacks
- XSS injection
- SQL injection  
- Command injection
- Buffer overflow attempts
- Malicious content patterns
"""

import re
import html
import logging
from typing import Dict, List, Optional, Tuple
from enum import Enum

logger = logging.getLogger(__name__)

class SecurityThreatLevel(Enum):
    LOW = "low"
    MEDIUM = "medium"  
    HIGH = "high"
    CRITICAL = "critical"

class SecurityError(Exception):
    """Exception raised when security validation fails"""
    def __init__(self, message: str, threat_level: SecurityThreatLevel, pattern_matched: str = None):
        self.threat_level = threat_level
        self.pattern_matched = pattern_matched
        super().__init__(message)

class InputValidator:
    """
    Comprehensive input validator that checks for security threats.
    
    Validates task descriptions, file paths, and other user inputs
    against known attack patterns and malicious content.
    """
    
    # Path traversal patterns
    PATH_TRAVERSAL_PATTERNS = [
        r'\.\./',           # ../
        r'\.\.\\',          # ..\
        r'\.\.%2F',         # ..%2F (URL encoded)
        r'\.\.%5C',         # ..%5C (URL encoded)
        r'%2E%2E%2F',       # %2E%2E%2F (double encoded)
        r'%252E%252E%252F', # Triple encoded
        r'/\.\.',           # /..
        r'\\\.\..'          # \..
    ]
    
    # XSS patterns  
    XSS_PATTERNS = [
        r'<script[^>]*>.*?</script>',  # Script tags
        r'javascript:',                 # JavaScript protocol
        r'on\w+\s*=',                  # Event handlers (onclick, onload, etc)
        r'<iframe[^>]*>',              # Iframes
        r'<object[^>]*>',              # Objects
        r'<embed[^>]*>',               # Embeds
        r'<link[^>]*>',                # Links
        r'<meta[^>]*>',                # Meta tags
        r'<style[^>]*>.*?</style>',    # Style tags
        r'expression\s*\(',            # CSS expressions
        r'vbscript:',                  # VBScript protocol
        r'data:text/html',             # Data URLs
    ]
    
    # SQL injection patterns
    SQL_INJECTION_PATTERNS = [
        r'(\bUNION\b|\bSELECT\b|\bINSERT\b|\bUPDATE\b|\bDELETE\b|\bDROP\b)',
        r'(\bOR\b|\bAND\b)\s+\d+\s*=\s*\d+',  # OR 1=1, AND 1=1
        r'[\'";]\s*;\s*--',                    # SQL comment injection  
        r'\bEXEC\b|\bEXECUTE\b',              # Execute commands
        r'\bSP_\w+',                          # Stored procedures
        r'xp_cmdshell',                       # Command shell
        r'@@version',                         # System functions
        r'\bCONCAT\b|\bSUBSTRING\b',          # String functions
        r'WAITFOR\s+DELAY',                   # Time delays
        r'BENCHMARK\s*\(',                    # MySQL benchmark
    ]
    
    # Command injection patterns
    COMMAND_INJECTION_PATTERNS = [
        r'[;&|`$()]',                   # Command separators and substitution
        r'\$\(.*\)',                    # Command substitution $()
        r'`.*`',                        # Backtick command substitution  
        r'\\x[0-9a-fA-F]{2}',           # Hex encoded characters
        r'%[0-9a-fA-F]{2}',             # URL encoded characters
        r'chmod\s+',                    # File permissions
        r'rm\s+.*-rf',                  # Dangerous remove commands
        r'dd\s+if=',                    # Disk operations
        r'/etc/passwd',                 # System files
        r'/proc/',                      # Process information
        r'sudo\s+',                     # Privilege escalation
        r'su\s+',                       # Switch user
        r'nc\s+.*\s+\d+',              # Netcat
        r'wget\s+|curl\s+',            # Download commands
    ]
    
    # Buffer overflow patterns
    BUFFER_OVERFLOW_PATTERNS = [
        r'A{100,}',                     # Long strings of A's
        r'(.)\1{100,}',                 # Repeating characters
        r'\\x90{10,}',                  # NOP sleds
        r'\\x41{100,}',                 # Hex encoded A's
    ]
    
    # Maximum lengths for different input types
    MAX_LENGTHS = {
        'task_description': 10000,
        'correlation_id': 100,
        'session_id': 100,
        'file_path': 500,
        'command': 1000,
        'url': 2000
    }
    
    def __init__(self, strict_mode: bool = True):
        """
        Initialize the input validator.
        
        Args:
            strict_mode: If True, applies stricter validation rules
        """
        self.strict_mode = strict_mode
        self.validation_stats = {
            'total_validations': 0,
            'blocked_inputs': 0,
            'threat_counts': {level.value: 0 for level in SecurityThreatLevel}
        }
    
    def validate_task_description(self, task_description: str) -> Tuple[bool, Optional[SecurityError]]:
        """
        Validate a task description for security threats.
        
        Args:
            task_description: The task description to validate
            
        Returns:
            Tuple of (is_valid, security_error)
        """
        self.validation_stats['total_validations'] += 1
        
        try:
            # Basic checks
            if not task_description or not isinstance(task_description, str):
                error = SecurityError("Task description must be a non-empty string", SecurityThreatLevel.LOW)
                self._record_threat(SecurityThreatLevel.LOW)
                return False, error
            
            # Length check
            if len(task_description) > self.MAX_LENGTHS['task_description']:
                error = SecurityError(
                    f"Task description exceeds maximum length of {self.MAX_LENGTHS['task_description']} characters",
                    SecurityThreatLevel.MEDIUM
                )
                self._record_threat(SecurityThreatLevel.MEDIUM)
                return False, error
            
            # Check for path traversal
            threat_level, pattern = self._check_patterns(task_description, self.PATH_TRAVERSAL_PATTERNS, "path traversal")
            if threat_level:
                error = SecurityError(f"Path traversal attack detected: {pattern}", threat_level, pattern)
                self._record_threat(threat_level)
                return False, error
            
            # Check for XSS
            threat_level, pattern = self._check_patterns(task_description, self.XSS_PATTERNS, "XSS", re.IGNORECASE)
            if threat_level:
                error = SecurityError(f"XSS injection detected: {pattern}", threat_level, pattern)
                self._record_threat(threat_level)
                return False, error
            
            # Check for SQL injection
            threat_level, pattern = self._check_patterns(task_description, self.SQL_INJECTION_PATTERNS, "SQL injection", re.IGNORECASE)
            if threat_level:
                error = SecurityError(f"SQL injection detected: {pattern}", threat_level, pattern)
                self._record_threat(threat_level)
                return False, error
            
            # Check for command injection
            threat_level, pattern = self._check_patterns(task_description, self.COMMAND_INJECTION_PATTERNS, "command injection")
            if threat_level:
                error = SecurityError(f"Command injection detected: {pattern}", threat_level, pattern)
                self._record_threat(threat_level)
                return False, error
            
            # Check for buffer overflow attempts
            threat_level, pattern = self._check_patterns(task_description, self.BUFFER_OVERFLOW_PATTERNS, "buffer overflow")
            if threat_level:
                error = SecurityError(f"Buffer overflow attempt detected: {pattern}", threat_level, pattern)
                self._record_threat(threat_level)
                return False, error
            
            # Check for suspicious binary content
            if self._contains_suspicious_binary(task_description):
                error = SecurityError("Suspicious binary content detected", SecurityThreatLevel.HIGH)
                self._record_threat(SecurityThreatLevel.HIGH)
                return False, error
            
            # All checks passed
            logger.debug(f"Task description validation passed: {task_description[:50]}...")
            return True, None
            
        except Exception as e:
            logger.error(f"Validation error: {e}")
            error = SecurityError(f"Validation failed: {str(e)}", SecurityThreatLevel.HIGH)
            self._record_threat(SecurityThreatLevel.HIGH)
            return False, error
    
    def validate_file_path(self, file_path: str) -> Tuple[bool, Optional[SecurityError]]:
        """
        Validate a file path for security issues.
        
        Args:
            file_path: The file path to validate
            
        Returns:
            Tuple of (is_valid, security_error)
        """
        if not file_path or not isinstance(file_path, str):
            error = SecurityError("File path must be a non-empty string", SecurityThreatLevel.LOW)
            return False, error
        
        # Length check
        if len(file_path) > self.MAX_LENGTHS['file_path']:
            error = SecurityError(f"File path exceeds maximum length", SecurityThreatLevel.MEDIUM)
            return False, error
        
        # Path traversal check
        threat_level, pattern = self._check_patterns(file_path, self.PATH_TRAVERSAL_PATTERNS, "path traversal")
        if threat_level:
            error = SecurityError(f"Path traversal in file path: {pattern}", threat_level, pattern)
            return False, error
        
        # Absolute path validation (should start with / or be relative without ..)
        if self.strict_mode:
            if file_path.startswith('/') and not self._is_safe_absolute_path(file_path):
                error = SecurityError("Unsafe absolute path", SecurityThreatLevel.HIGH)
                return False, error
        
        # Prohibited file extensions in strict mode
        if self.strict_mode:
            dangerous_extensions = ['.sh', '.bat', '.exe', '.com', '.cmd', '.scr', '.pif', '.vbs', '.js']
            if any(file_path.lower().endswith(ext) for ext in dangerous_extensions):
                error = SecurityError("Dangerous file extension detected", SecurityThreatLevel.HIGH)
                return False, error
        
        return True, None
    
    def sanitize_content(self, content: str) -> str:
        """
        Sanitize content by escaping dangerous characters.
        
        Args:
            content: Content to sanitize
            
        Returns:
            Sanitized content
        """
        if not isinstance(content, str):
            return str(content)
        
        # HTML escape
        sanitized = html.escape(content, quote=True)
        
        # Additional escaping for shell safety
        sanitized = sanitized.replace('$', '\\$')
        sanitized = sanitized.replace('`', '\\`')
        sanitized = sanitized.replace('\\', '\\\\')
        
        return sanitized
    
    def _check_patterns(self, text: str, patterns: List[str], attack_type: str, flags: int = 0) -> Tuple[Optional[SecurityThreatLevel], Optional[str]]:
        """Check text against a list of regex patterns"""
        for pattern in patterns:
            try:
                if re.search(pattern, text, flags):
                    logger.warning(f"Security threat detected - {attack_type}: {pattern} in text: {text[:100]}...")
                    # Determine threat level based on pattern severity
                    if 'DROP' in pattern.upper() or 'rm.*-rf' in pattern or 'xp_cmdshell' in pattern:
                        return SecurityThreatLevel.CRITICAL, pattern
                    elif 'script' in pattern.lower() or 'UNION' in pattern.upper():
                        return SecurityThreatLevel.HIGH, pattern  
                    else:
                        return SecurityThreatLevel.MEDIUM, pattern
            except re.error as e:
                logger.error(f"Regex error in pattern {pattern}: {e}")
                continue
        
        return None, None
    
    def _contains_suspicious_binary(self, text: str) -> bool:
        """Check for suspicious binary content"""
        # Check for null bytes
        if '\x00' in text:
            return True
        
        # Check for excessive control characters
        control_char_count = sum(1 for c in text if ord(c) < 32 and c not in '\t\n\r')
        if control_char_count > len(text) * 0.1:  # More than 10% control characters
            return True
        
        return False
    
    def _is_safe_absolute_path(self, path: str) -> bool:
        """Check if absolute path is safe"""
        # Only allow paths under certain safe directories
        safe_prefixes = ['/tmp/', '/home/', '/var/tmp/', '/workspace/']
        return any(path.startswith(prefix) for prefix in safe_prefixes)
    
    def _record_threat(self, threat_level: SecurityThreatLevel):
        """Record threat statistics"""
        self.validation_stats['blocked_inputs'] += 1
        self.validation_stats['threat_counts'][threat_level.value] += 1
    
    def get_validation_stats(self) -> Dict:
        """Get validation statistics"""
        stats = self.validation_stats.copy()
        if stats['total_validations'] > 0:
            stats['block_rate'] = stats['blocked_inputs'] / stats['total_validations']
        else:
            stats['block_rate'] = 0.0
        return stats
    
    def reset_stats(self):
        """Reset validation statistics"""
        self.validation_stats = {
            'total_validations': 0,
            'blocked_inputs': 0,
            'threat_counts': {level.value: 0 for level in SecurityThreatLevel}
        }