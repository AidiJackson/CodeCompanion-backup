"""
Model Browser - View and select available OpenRouter models
"""

from typing import Dict, List, Optional
from services.openrouter_models import (
    OPENROUTER_MODELS,
    ModelSelector,
    ModelTier,
    TaskType,
    get_best_model
)


def get_model_catalog() -> Dict[str, List[Dict[str, str]]]:
    """Get organized model catalog for display"""
    catalog = {}
    
    for tier_name, models in OPENROUTER_MODELS.items():
        catalog[tier_name] = []
        for model_id, info in models.items():
            catalog[tier_name].append({
                "id": model_id,
                "name": info["name"],
                "description": info["description"],
                "strengths": ", ".join(info["strengths"]),
                "context": f"{info['context']:,} tokens"
            })
    
    return catalog


def get_recommended_models(task: str) -> List[Dict[str, str]]:
    """Get recommended models for a specific task"""
    try:
        task_type = TaskType(task.lower())
    except ValueError:
        task_type = TaskType.GENERAL
    
    selector = ModelSelector()
    recommended_ids = selector.list_models_by_task(task_type)
    
    recommendations = []
    for model_id in recommended_ids[:5]:  # Top 5
        info = selector.get_model_info(model_id)
        if info:
            recommendations.append({
                "id": model_id,
                "name": info["name"],
                "description": info["description"],
                "context": f"{info['context']:,} tokens"
            })
    
    return recommendations


def get_model_summary() -> str:
    """Get a summary of available models"""
    total_models = sum(len(models) for models in OPENROUTER_MODELS.values())
    
    summary = f"📚 **OpenRouter Model Library** - {total_models} Premium Models Available\n\n"
    
    for tier_name, models in OPENROUTER_MODELS.items():
        summary += f"**{tier_name.upper()}** ({len(models)} models)\n"
        for model_id, info in list(models.items())[:3]:  # Show first 3 per tier
            summary += f"  • {info['name']}: {info['description']}\n"
        if len(models) > 3:
            summary += f"  • ... and {len(models) - 3} more\n"
        summary += "\n"
    
    return summary


def get_task_guide() -> Dict[str, str]:
    """Get task-specific model recommendations"""
    return {
        "coding": "🔧 Best for coding: Claude 3.5 Sonnet, DeepSeek Coder, GPT-4 Turbo",
        "analysis": "🔍 Best for analysis: Claude 3.5 Sonnet, Claude 3 Opus, Gemini Pro 1.5",
        "creative": "🎨 Best for creative: GPT-4 Turbo, Gemini Pro 1.5, Claude 3 Opus",
        "reasoning": "🧠 Best for reasoning: OpenAI o1, Claude 3.5 Sonnet, DeepSeek Chat",
        "math": "🔢 Best for math: OpenAI o1, Qwen 2.5 72B, DeepSeek Chat",
        "planning": "📋 Best for planning: Claude 3.5 Sonnet, OpenAI o1, GPT-4 Turbo",
        "debugging": "🐛 Best for debugging: Claude 3.5 Sonnet, GPT-4 Turbo, DeepSeek Chat",
    }
