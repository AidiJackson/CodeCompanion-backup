"""
Content sanitization and encoding for security.

Provides comprehensive content filtering and encoding to prevent:
- XSS attacks through content injection
- Script execution in outputs
- HTML/JS injection in generated content
- Command injection in tool outputs
"""

import html
import re
import json
import logging
from typing import Dict, List, Optional, Any
from urllib.parse import quote
from .input_validator import SecurityThreatLevel

logger = logging.getLogger(__name__)

class ContentSanitizer:
    """
    Comprehensive content sanitizer for secure output generation.
    
    Sanitizes content that will be:
    - Displayed to users
    - Included in generated files  
    - Passed to external tools
    - Stored in logs or databases
    """
    
    # HTML tags that are always stripped
    DANGEROUS_HTML_TAGS = [
        'script', 'object', 'embed', 'applet', 'iframe', 'frame', 'frameset',
        'meta', 'link', 'style', 'base', 'form', 'input', 'button', 'select',
        'textarea', 'option', 'audio', 'video', 'canvas'
    ]
    
    # HTML attributes that are always stripped  
    DANGEROUS_ATTRIBUTES = [
        'onabort', 'onactivate', 'onafterprint', 'onafterupdate', 'onbeforeactivate',
        'onbeforecopy', 'onbeforecut', 'onbeforedeactivate', 'onbeforeeditfocus',
        'onbeforepaste', 'onbeforeprint', 'onbeforeunload', 'onbeforeupdate',
        'onblur', 'onbounce', 'oncellchange', 'onchange', 'onclick', 'oncontextmenu',
        'oncontrolselect', 'oncopy', 'oncut', 'ondataavailable', 'ondatasetchanged',
        'ondatasetcomplete', 'ondblclick', 'ondeactivate', 'ondrag', 'ondragend',
        'ondragenter', 'ondragleave', 'ondragover', 'ondragstart', 'ondrop',
        'onerror', 'onerrorupdate', 'onfilterchange', 'onfinish', 'onfocus',
        'onfocusin', 'onfocusout', 'onhelp', 'onkeydown', 'onkeypress', 'onkeyup',
        'onlayoutcomplete', 'onload', 'onlosecapture', 'onmousedown', 'onmouseenter',
        'onmouseleave', 'onmousemove', 'onmouseout', 'onmouseover', 'onmouseup',
        'onmousewheel', 'onmove', 'onmoveend', 'onmovestart', 'onpaste', 'onpropertychange',
        'onreadystatechange', 'onreset', 'onresize', 'onresizeend', 'onresizestart',
        'onrowenter', 'onrowexit', 'onrowsdelete', 'onrowsinserted', 'onscroll',
        'onselect', 'onselectionchange', 'onselectstart', 'onstart', 'onstop',
        'onsubmit', 'onunload'
    ]
    
    # JavaScript protocols and dangerous patterns
    JS_PROTOCOLS = [
        'javascript:', 'vbscript:', 'data:', 'livescript:', 'mocha:', 'about:'
    ]
    
    def __init__(self, strict_mode: bool = True):
        """
        Initialize content sanitizer.
        
        Args:
            strict_mode: If True, applies strict sanitization rules
        """
        self.strict_mode = strict_mode
        self.sanitization_stats = {
            'content_processed': 0,
            'threats_removed': 0,
            'threat_types': {}
        }
    
    def sanitize_html(self, content: str) -> str:
        """
        Sanitize HTML content to prevent XSS.
        
        Args:
            content: HTML content to sanitize
            
        Returns:
            Sanitized HTML content
        """
        if not isinstance(content, str):
            content = str(content)
        
        self.sanitization_stats['content_processed'] += 1
        
        # Remove dangerous tags
        sanitized = self._remove_dangerous_tags(content)
        
        # Remove dangerous attributes
        sanitized = self._remove_dangerous_attributes(sanitized)
        
        # Remove javascript protocols
        sanitized = self._remove_js_protocols(sanitized)
        
        # HTML escape remaining content
        sanitized = html.escape(sanitized, quote=False)
        
        logger.debug(f"HTML content sanitized: {len(content)} -> {len(sanitized)} chars")
        return sanitized
    
    def sanitize_for_shell(self, content: str) -> str:
        """
        Sanitize content for safe shell usage.
        
        Args:
            content: Content that will be used in shell commands
            
        Returns:
            Shell-safe content
        """
        if not isinstance(content, str):
            content = str(content)
        
        self.sanitization_stats['content_processed'] += 1
        
        # Remove/escape shell metacharacters
        dangerous_chars = {
            '$': '\\$',         # Variable expansion
            '`': '\\`',         # Command substitution
            '\\': '\\\\',       # Escape character
            '"': '\\"',         # Quote character
            "'": "\\'",         # Quote character
            ';': '\\;',         # Command separator
            '&': '\\&',         # Background/conditional
            '|': '\\|',         # Pipe
            '<': '\\<',         # Redirection
            '>': '\\>',         # Redirection
            '(': '\\(',         # Subshell
            ')': '\\)',         # Subshell
            '{': '\\{',         # Brace expansion
            '}': '\\}',         # Brace expansion
            '*': '\\*',         # Wildcard
            '?': '\\?',         # Wildcard
            '[': '\\[',         # Character class
            ']': '\\]',         # Character class
            '!': '\\!',         # History expansion
            '#': '\\#',         # Comment
        }
        
        sanitized = content
        for char, escaped in dangerous_chars.items():
            if char in sanitized:
                sanitized = sanitized.replace(char, escaped)
                self._record_threat('shell_metachar')
        
        logger.debug(f"Shell content sanitized: {content[:50]}...")
        return sanitized
    
    def sanitize_json(self, data: Any) -> str:
        """
        Safely serialize data to JSON.
        
        Args:
            data: Data to serialize to JSON
            
        Returns:
            Safe JSON string
        """
        self.sanitization_stats['content_processed'] += 1
        
        try:
            # Recursively sanitize strings in the data structure
            sanitized_data = self._sanitize_json_recursive(data)
            
            # Use json.dumps with safe options
            json_str = json.dumps(
                sanitized_data,
                ensure_ascii=True,      # Escape non-ASCII characters
                separators=(',', ':'),  # No extra spaces
                sort_keys=True          # Consistent ordering
            )
            
            return json_str
            
        except (TypeError, ValueError) as e:
            logger.warning(f"JSON sanitization failed: {e}")
            # Return safe fallback
            return json.dumps({"error": "Content could not be safely serialized"})
    
    def sanitize_filename(self, filename: str) -> str:
        """
        Sanitize a filename for safe file operations.
        
        Args:
            filename: Original filename
            
        Returns:
            Safe filename
        """
        if not isinstance(filename, str):
            filename = str(filename)
        
        self.sanitization_stats['content_processed'] += 1
        
        # Remove path separators and dangerous characters
        sanitized = re.sub(r'[<>:"/\\|?*]', '_', filename)
        
        # Remove control characters
        sanitized = re.sub(r'[\\x00-\\x1f\\x7f]', '', sanitized)
        
        # Remove leading/trailing dots and spaces
        sanitized = sanitized.strip('. ')
        
        # Ensure it's not empty
        if not sanitized:
            sanitized = "sanitized_file"
        
        # Limit length (preserve extension if possible)
        if len(sanitized) > 100:
            parts = sanitized.rsplit('.', 1)
            if len(parts) == 2 and len(parts[1]) <= 10:  # Has reasonable extension
                max_name = 100 - len(parts[1]) - 1
                sanitized = parts[0][:max_name] + '.' + parts[1]
            else:
                sanitized = sanitized[:100]
        
        logger.debug(f"Filename sanitized: {filename} -> {sanitized}")
        return sanitized
    
    def sanitize_log_message(self, message: str) -> str:
        """
        Sanitize content for safe logging.
        
        Args:
            message: Log message content
            
        Returns:
            Safe log message
        """
        if not isinstance(message, str):
            message = str(message)
        
        self.sanitization_stats['content_processed'] += 1
        
        # Remove potential log injection characters
        sanitized = message.replace('\\n', ' ').replace('\\r', ' ').replace('\\t', ' ')
        
        # Remove ANSI escape codes
        sanitized = re.sub(r'\\x1b\\[[0-9;]*[mGKH]', '', sanitized)
        
        # Limit length
        if len(sanitized) > 1000:
            sanitized = sanitized[:997] + '...'
        
        # Remove null bytes
        sanitized = sanitized.replace('\\x00', '')
        
        return sanitized
    
    def sanitize_user_input(self, user_input: str) -> str:
        """
        General user input sanitization.
        
        Args:
            user_input: Raw user input
            
        Returns:
            Sanitized user input
        """
        if not isinstance(user_input, str):
            user_input = str(user_input)
        
        self.sanitization_stats['content_processed'] += 1
        
        # HTML escape
        sanitized = html.escape(user_input, quote=True)
        
        # Remove null bytes and control characters (except newlines/tabs)
        sanitized = re.sub(r'[\\x00-\\x08\\x0B\\x0C\\x0E-\\x1F\\x7F]', '', sanitized)
        
        # Limit length
        if len(sanitized) > 5000:
            sanitized = sanitized[:4997] + '...'
        
        return sanitized
    
    def _remove_dangerous_tags(self, content: str) -> str:
        """Remove dangerous HTML tags"""
        for tag in self.DANGEROUS_HTML_TAGS:
            # Remove opening and closing tags (case insensitive)
            pattern = f'<\\s*{tag}[^>]*>.*?<\\s*/\\s*{tag}\\s*>'
            content = re.sub(pattern, '', content, flags=re.IGNORECASE | re.DOTALL)
            
            # Remove self-closing tags
            pattern = f'<\\s*{tag}[^>]*/?\\s*>'
            content = re.sub(pattern, '', content, flags=re.IGNORECASE)
            
            if tag in content.lower():
                self._record_threat('dangerous_html_tag')
        
        return content
    
    def _remove_dangerous_attributes(self, content: str) -> str:
        """Remove dangerous HTML attributes"""
        for attr in self.DANGEROUS_ATTRIBUTES:
            # Remove attribute="value" patterns
            pattern = f'{attr}\\s*=\\s*["\'][^"\']*["\']'
            if re.search(pattern, content, re.IGNORECASE):
                content = re.sub(pattern, '', content, flags=re.IGNORECASE)
                self._record_threat('dangerous_html_attribute')
        
        return content
    
    def _remove_js_protocols(self, content: str) -> str:
        """Remove JavaScript protocols"""
        for protocol in self.JS_PROTOCOLS:
            if protocol in content.lower():
                # Remove the protocol
                content = re.sub(protocol, '', content, flags=re.IGNORECASE)
                self._record_threat('js_protocol')
        
        return content
    
    def _sanitize_json_recursive(self, obj: Any) -> Any:
        """Recursively sanitize strings in JSON data"""
        if isinstance(obj, str):
            return self.sanitize_user_input(obj)
        elif isinstance(obj, dict):
            return {key: self._sanitize_json_recursive(value) for key, value in obj.items()}
        elif isinstance(obj, list):
            return [self._sanitize_json_recursive(item) for item in obj]
        else:
            return obj
    
    def _record_threat(self, threat_type: str):
        """Record sanitization threat statistics"""
        self.sanitization_stats['threats_removed'] += 1
        self.sanitization_stats['threat_types'][threat_type] = (
            self.sanitization_stats['threat_types'].get(threat_type, 0) + 1
        )
    
    def get_sanitization_stats(self) -> dict:
        """Get sanitization statistics"""
        return self.sanitization_stats.copy()
    
    def reset_stats(self):
        """Reset sanitization statistics"""
        self.sanitization_stats = {
            'content_processed': 0,
            'threats_removed': 0,
            'threat_types': {}
        }