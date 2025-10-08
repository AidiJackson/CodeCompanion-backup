"""
Core artifact schemas for multi-agent AI development.

Defines structured data types for all artifacts that agents produce and consume,
ensuring type safety and consistent interfaces across the system.
"""

from datetime import datetime
from enum import Enum
from typing import Dict, List, Any, Literal, Optional
from pydantic import BaseModel, Field, field_validator, validator, ConfigDict


class ArtifactType(str, Enum):
    CODE = "code"
    DOCUMENTATION = "documentation"
    TEST = "test"
    ARCHITECTURE_PLAN = "architecture_plan"
    CODE_REVIEW = "code_review"
    DEBUG_REPORT = "debug_report"
    SPEC_DOC = "spec_doc"
    DESIGN_DOC = "design_doc"
    CODE_PATCH = "code_patch"
    TEST_PLAN = "test_plan"
    EVAL_REPORT = "eval_report"
    RUNBOOK = "runbook"


class AgentInput(BaseModel):
    model_config = ConfigDict(
        extra='allow',
        validate_assignment=True,
        str_strip_whitespace=True
    )
    
    task_description: str = Field(..., min_length=1, max_length=10000)
    correlation_id: str = Field(..., min_length=1)
    priority: Optional[str] = Field(default="normal", pattern="^(low|normal|high|urgent)$")
    context: Optional[Dict[str, Any]] = Field(default_factory=dict)
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)
    timestamp: Optional[datetime] = Field(default_factory=datetime.now)
    
    @field_validator('task_description')
    @classmethod
    def validate_task_description_security(cls, v: str) -> str:
        """Validate task description for security threats"""
        try:
            from security.input_validator import InputValidator, SecurityError
            
            validator = InputValidator(strict_mode=True)
            is_valid, security_error = validator.validate_task_description(v)
            
            if not is_valid:
                raise ValueError(f"Security validation failed: {security_error}")
            
            return v
        except ImportError:
            # Security module not available - fall back to basic validation
            import re
            
            # Basic security checks if security module unavailable
            dangerous_patterns = [
                r'<script.*?>',           # Script tags
                r'javascript:',           # JavaScript protocol  
                r'\.\./',                # Path traversal
                r'[\'";]\s*;\s*--',      # SQL injection patterns
                r'\$\(.*\)',             # Command substitution
                r'`.*`',                 # Backtick substitution
            ]
            
            for pattern in dangerous_patterns:
                if re.search(pattern, v, re.IGNORECASE):
                    raise ValueError(f"Potentially malicious content detected in task description")
            
            return v
    
    @field_validator('correlation_id')
    @classmethod 
    def validate_correlation_id_security(cls, v: str) -> str:
        """Validate correlation ID for security"""
        import re
        
        # Only allow alphanumeric, hyphens, and underscores
        if not re.match(r'^[a-zA-Z0-9_-]+$', v):
            raise ValueError("Correlation ID contains invalid characters")
        
        return v
    
    def to_dict(self) -> Dict[str, Any]:
        return self.model_dump()

class AgentOutput(BaseModel):
    model_config = ConfigDict(
        extra='allow',
        validate_assignment=True
    )
    
    success: bool
    content: str
    agent_id: str
    correlation_id: str
    execution_time_seconds: float = 0.0
    error_message: Optional[str] = None
    artifacts: Optional[List[Dict[str, Any]]] = Field(default_factory=list)
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)
    timestamp: Optional[datetime] = Field(default_factory=datetime.now)
    
    @validator('execution_time_seconds')
    def validate_execution_time(cls, v):
        if v < 0:
            raise ValueError('Execution time cannot be negative')
        return v
    
    def to_dict(self) -> Dict[str, Any]:
        return self.model_dump()

class ArtifactSchema(BaseModel):
    model_config = ConfigDict(
        extra='forbid',
        validate_assignment=True
    )
    
    artifact_id: str = Field(..., min_length=1)
    artifact_type: ArtifactType
    content: str = Field(..., min_length=1)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    created_by: str = Field(..., min_length=1)
    created_at: datetime = Field(default_factory=datetime.now)
    version: int = Field(default=1, ge=1)
    
    def to_dict(self) -> Dict[str, Any]:
        return self.model_dump()


class SpecDoc(BaseModel):
    """Specification document artifact"""
    model_config = ConfigDict(extra='allow', validate_assignment=True)
    
    artifact_id: str = Field(..., min_length=1)
    created_by: str = Field(..., min_length=1)
    title: str = Field(..., min_length=1)
    objective: str = Field(..., min_length=1)
    requirements: List[Dict[str, Any]] = Field(default_factory=list)
    acceptance_criteria: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.now)
    version: int = Field(default=1, ge=1)
    metadata: Dict[str, Any] = Field(default_factory=dict)

class DesignDoc(BaseModel):
    """Design document artifact"""
    model_config = ConfigDict(extra='allow', validate_assignment=True)
    
    artifact_id: str = Field(..., min_length=1)
    created_by: str = Field(..., min_length=1)
    dependencies: List[str] = Field(default_factory=list)
    title: str = Field(..., min_length=1)
    overview: str = Field(..., min_length=1)
    components: List[Dict[str, Any]] = Field(default_factory=list)
    design_decisions: List[Dict[str, Any]] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.now)
    version: int = Field(default=1, ge=1)
    metadata: Dict[str, Any] = Field(default_factory=dict)
