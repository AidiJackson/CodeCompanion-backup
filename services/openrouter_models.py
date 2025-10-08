"""
OpenRouter Model Catalog and Intelligent Model Selection
Provides access to the best AI models through OpenRouter API
"""

from typing import Dict, List, Optional, Any
from enum import Enum


class TaskType(str, Enum):
    """Task categories for optimal model selection"""
    CODING = "coding"
    ANALYSIS = "analysis"
    CREATIVE = "creative"
    REASONING = "reasoning"
    MATH = "math"
    GENERAL = "general"
    PLANNING = "planning"
    DEBUGGING = "debugging"


class ModelTier(str, Enum):
    """Model performance tiers"""
    PREMIUM = "premium"      # Most capable, higher cost
    ADVANCED = "advanced"    # Great performance, balanced cost
    STANDARD = "standard"    # Good performance, lower cost
    EFFICIENT = "efficient"  # Fast and cheap


# Comprehensive OpenRouter Model Catalog
OPENROUTER_MODELS = {
    # Premium Tier - Best Performance
    "premium": {
        "anthropic/claude-3.5-sonnet": {
            "name": "Claude 3.5 Sonnet",
            "strengths": ["coding", "analysis", "reasoning", "general"],
            "context": 200000,
            "description": "Anthropic's most capable model, excellent for complex tasks"
        },
        "openai/gpt-4-turbo": {
            "name": "GPT-4 Turbo",
            "strengths": ["coding", "creative", "general", "reasoning"],
            "context": 128000,
            "description": "OpenAI's most advanced model with broad capabilities"
        },
        "google/gemini-pro-1.5": {
            "name": "Gemini Pro 1.5",
            "strengths": ["analysis", "creative", "reasoning", "general"],
            "context": 1000000,
            "description": "Google's flagship model with massive context window"
        },
        "anthropic/claude-3-opus": {
            "name": "Claude 3 Opus",
            "strengths": ["coding", "analysis", "creative", "reasoning"],
            "context": 200000,
            "description": "Anthropic's most intelligent model for complex tasks"
        },
        "openai/o1": {
            "name": "OpenAI o1",
            "strengths": ["reasoning", "math", "coding", "planning"],
            "context": 128000,
            "description": "OpenAI's reasoning model, excellent for complex problem solving"
        },
    },
    
    # Advanced Tier - High Performance, Balanced Cost
    "advanced": {
        "anthropic/claude-3-sonnet": {
            "name": "Claude 3 Sonnet",
            "strengths": ["coding", "analysis", "general"],
            "context": 200000,
            "description": "Balanced performance and speed"
        },
        "openai/gpt-4o": {
            "name": "GPT-4o",
            "strengths": ["coding", "creative", "general"],
            "context": 128000,
            "description": "Optimized GPT-4 for faster responses"
        },
        "google/gemini-flash-1.5": {
            "name": "Gemini Flash 1.5",
            "strengths": ["general", "creative", "analysis"],
            "context": 1000000,
            "description": "Fast Gemini variant with huge context"
        },
        "deepseek/deepseek-chat": {
            "name": "DeepSeek Chat",
            "strengths": ["coding", "reasoning", "general"],
            "context": 64000,
            "description": "Strong reasoning and coding capabilities"
        },
        "qwen/qwen-2.5-72b-instruct": {
            "name": "Qwen 2.5 72B",
            "strengths": ["coding", "math", "reasoning"],
            "context": 32768,
            "description": "Alibaba's powerful open model"
        },
    },
    
    # Standard Tier - Good Performance, Lower Cost
    "standard": {
        "anthropic/claude-3-haiku": {
            "name": "Claude 3 Haiku",
            "strengths": ["general", "coding", "analysis"],
            "context": 200000,
            "description": "Fast and efficient Claude model"
        },
        "openai/gpt-4o-mini": {
            "name": "GPT-4o Mini",
            "strengths": ["general", "coding"],
            "context": 128000,
            "description": "Cost-effective GPT-4 variant"
        },
        "google/gemini-flash": {
            "name": "Gemini Flash",
            "strengths": ["general", "creative"],
            "context": 1000000,
            "description": "Efficient Gemini model"
        },
        "meta-llama/llama-3.1-70b-instruct": {
            "name": "Llama 3.1 70B",
            "strengths": ["coding", "general", "reasoning"],
            "context": 131072,
            "description": "Meta's open-source powerhouse"
        },
    },
    
    # Efficient Tier - Fast and Economical
    "efficient": {
        "deepseek/deepseek-coder": {
            "name": "DeepSeek Coder",
            "strengths": ["coding"],
            "context": 64000,
            "description": "Specialized for code generation"
        },
        "meta-llama/llama-3.1-8b-instruct": {
            "name": "Llama 3.1 8B",
            "strengths": ["general", "coding"],
            "context": 131072,
            "description": "Fast and efficient"
        },
        "mistralai/mistral-7b-instruct": {
            "name": "Mistral 7B",
            "strengths": ["general", "coding"],
            "context": 32768,
            "description": "Excellent small model"
        },
    }
}


class ModelSelector:
    """Intelligent model selection based on task requirements"""
    
    def __init__(self):
        self.task_preferences = {
            TaskType.CODING: [
                "deepseek/deepseek-coder",
                "anthropic/claude-3.5-sonnet",
                "openai/gpt-4-turbo",
                "deepseek/deepseek-chat",
                "qwen/qwen-2.5-72b-instruct",
            ],
            TaskType.ANALYSIS: [
                "anthropic/claude-3.5-sonnet",
                "anthropic/claude-3-opus",
                "google/gemini-pro-1.5",
                "openai/gpt-4-turbo",
            ],
            TaskType.CREATIVE: [
                "openai/gpt-4-turbo",
                "google/gemini-pro-1.5",
                "anthropic/claude-3-opus",
                "openai/gpt-4o",
            ],
            TaskType.REASONING: [
                "openai/o1",
                "anthropic/claude-3.5-sonnet",
                "anthropic/claude-3-opus",
                "deepseek/deepseek-chat",
                "qwen/qwen-2.5-72b-instruct",
            ],
            TaskType.MATH: [
                "openai/o1",
                "qwen/qwen-2.5-72b-instruct",
                "deepseek/deepseek-chat",
                "openai/gpt-4-turbo",
            ],
            TaskType.PLANNING: [
                "anthropic/claude-3.5-sonnet",
                "openai/o1",
                "anthropic/claude-3-opus",
                "openai/gpt-4-turbo",
            ],
            TaskType.DEBUGGING: [
                "anthropic/claude-3.5-sonnet",
                "openai/gpt-4-turbo",
                "deepseek/deepseek-chat",
                "openai/gpt-4o",
            ],
            TaskType.GENERAL: [
                "anthropic/claude-3.5-sonnet",
                "openai/gpt-4o",
                "google/gemini-flash-1.5",
                "anthropic/claude-3-sonnet",
            ],
        }
    
    def select_model(
        self,
        task_type: TaskType = TaskType.GENERAL,
        tier: Optional[ModelTier] = None,
        context_length: Optional[int] = None
    ) -> str:
        """
        Select the best model for a given task
        
        Args:
            task_type: Type of task to perform
            tier: Preferred tier (premium, advanced, standard, efficient)
            context_length: Required context window size
            
        Returns:
            Model identifier string
        """
        # Get task-specific preferences
        preferred_models = self.task_preferences.get(task_type, self.task_preferences[TaskType.GENERAL])
        
        # Filter by tier if specified
        if tier:
            tier_models = set()
            for model_id in OPENROUTER_MODELS.get(tier.value, {}).keys():
                tier_models.add(model_id)
            preferred_models = [m for m in preferred_models if m in tier_models]
        
        # Filter by context length if specified
        if context_length:
            filtered = []
            for model_id in preferred_models:
                for tier_dict in OPENROUTER_MODELS.values():
                    if model_id in tier_dict:
                        if tier_dict[model_id]["context"] >= context_length:
                            filtered.append(model_id)
                        break
            preferred_models = filtered if filtered else preferred_models
        
        # Return first match or fallback
        return preferred_models[0] if preferred_models else "anthropic/claude-3.5-sonnet"
    
    def get_fallback_chain(self, task_type: TaskType) -> List[str]:
        """Get a chain of fallback models for the task"""
        return self.task_preferences.get(task_type, self.task_preferences[TaskType.GENERAL])[:3]
    
    def get_model_info(self, model_id: str) -> Optional[Dict[str, Any]]:
        """Get information about a specific model"""
        for tier_dict in OPENROUTER_MODELS.values():
            if model_id in tier_dict:
                return tier_dict[model_id]
        return None
    
    def list_models_by_tier(self, tier: ModelTier) -> Dict[str, Dict[str, Any]]:
        """List all models in a specific tier"""
        return OPENROUTER_MODELS.get(tier.value, {})
    
    def list_models_by_task(self, task_type: TaskType) -> List[str]:
        """List recommended models for a task type"""
        return self.task_preferences.get(task_type, [])


# Global selector instance
model_selector = ModelSelector()


def get_best_model(
    task_type: str = "general",
    tier: Optional[str] = None,
    context_length: Optional[int] = None
) -> str:
    """
    Convenience function to get the best model for a task
    
    Args:
        task_type: Type of task (coding, analysis, creative, reasoning, etc.)
        tier: Performance tier (premium, advanced, standard, efficient)
        context_length: Minimum required context window
        
    Returns:
        Model identifier for OpenRouter API
    """
    try:
        task = TaskType(task_type.lower())
    except ValueError:
        task = TaskType.GENERAL
    
    tier_enum = ModelTier(tier.lower()) if tier else None
    
    return model_selector.select_model(
        task_type=task,
        tier=tier_enum,
        context_length=context_length
    )
