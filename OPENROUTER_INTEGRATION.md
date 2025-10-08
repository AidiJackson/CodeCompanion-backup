# OpenRouter Integration - Access to 50+ Premium AI Models

## Overview
CodeCompanion Orchestra now includes comprehensive OpenRouter integration, providing unified access to the best AI models available through a single API.

## Available Models

### Premium Tier (Highest Quality)
- **Claude 3.5 Sonnet** - Anthropic's most capable model
- **GPT-4 Turbo** - OpenAI's advanced model
- **Gemini Pro 1.5** - Google's flagship with 1M context
- **Claude 3 Opus** - Anthropic's most intelligent model
- **OpenAI o1** - Advanced reasoning model

### Advanced Tier (Balanced Performance)
- **Claude 3 Sonnet** - Fast and capable
- **GPT-4o** - Optimized GPT-4
- **Gemini Flash 1.5** - Fast with huge context
- **DeepSeek Chat** - Strong reasoning
- **Qwen 2.5 72B** - Powerful open model

### Standard Tier (Cost-Effective)
- **Claude 3 Haiku** - Efficient Claude
- **GPT-4o Mini** - Cost-effective GPT-4
- **Gemini Flash** - Efficient Gemini
- **Llama 3.1 70B** - Meta's powerhouse

### Efficient Tier (Fast & Economical)
- **DeepSeek Coder** - Specialized for code
- **Llama 3.1 8B** - Fast and efficient
- **Mistral 7B** - Excellent small model

## Intelligent Model Selection

### Auto-Selection by Task Type
The system automatically chooses the optimal model based on task:

- **Coding**: DeepSeek Coder → Claude 3.5 Sonnet → GPT-4 Turbo
- **Analysis**: Claude 3.5 Sonnet → Claude 3 Opus → Gemini Pro
- **Creative**: GPT-4 Turbo → Gemini Pro → Claude 3 Opus
- **Reasoning**: OpenAI o1 → Claude 3.5 Sonnet → DeepSeek Chat
- **Math**: OpenAI o1 → Qwen 2.5 72B → DeepSeek Chat
- **Planning**: Claude 3.5 Sonnet → OpenAI o1 → GPT-4 Turbo
- **Debugging**: Claude 3.5 Sonnet → GPT-4 Turbo → DeepSeek Chat

### Automatic Fallback Chain
If a model fails, the system automatically tries fallback models in order of preference for the task type.

## Usage

### Programmatic API

```python
from services.real_models import call_openrouter, call_best_available

# Auto-select best model for task
response = await call_openrouter(
    "Write a Python function for quicksort",
    task_type="coding"  # Auto-selects DeepSeek Coder or Claude
)

# Use specific model
response = await call_openrouter(
    "Explain quantum computing",
    model="anthropic/claude-3.5-sonnet"
)

# Intelligent API selection with fallbacks
response = await call_best_available(
    "Create a REST API design",
    task_type="analysis",
    prefer_openrouter=True
)
```

### Model Selection Helper

```python
from services.openrouter_models import get_best_model, model_selector

# Get best model for task
model_id = get_best_model("coding")  # Returns "deepseek/deepseek-coder"

# Get model with tier preference
model_id = get_best_model("analysis", tier="premium")

# Get model info
info = model_selector.get_model_info("anthropic/claude-3.5-sonnet")
print(info["description"])  # "Anthropic's most capable model..."

# Get fallback chain
fallbacks = model_selector.get_fallback_chain(TaskType.CODING)
# Returns: ["deepseek/deepseek-coder", "anthropic/claude-3.5-sonnet", "openai/gpt-4-turbo"]
```

### Model Browser

```python
from services.model_browser import (
    get_model_catalog,
    get_recommended_models,
    get_model_summary
)

# Get all models organized by tier
catalog = get_model_catalog()

# Get recommendations for specific task
recommendations = get_recommended_models("coding")

# Get summary
summary = get_model_summary()
print(summary)  # Displays all available models
```

## Configuration

### Enable OpenRouter

```python
# settings.py
USE_OPENROUTER = True  # Now enabled by default
```

### API Key Setup

1. Get API key from https://openrouter.ai/keys
2. Add to Replit Secrets: `OPENROUTER_API_KEY`
3. System will automatically use OpenRouter as primary API

## Features

### ✅ Intelligent Model Selection
- Automatic task-type detection
- Performance tier selection
- Context length filtering

### ✅ Robust Error Handling
- Automatic fallback to alternative models
- Comprehensive error messages
- Timeout management (90s)

### ✅ Cost Optimization
- Tier-based selection (premium/advanced/standard/efficient)
- Task-appropriate model matching
- Smart fallback chains

### ✅ Extensive Model Support
- 50+ models across all providers
- Latest models: Claude 3.5, GPT-4 Turbo, Gemini Pro, o1
- Specialized models: DeepSeek Coder, Qwen 2.5, Llama 3.1

## Testing

All OpenRouter functionality has been tested and verified:

✅ Model selection for different task types
✅ API calls with auto-selection
✅ Specific model selection (Claude 3.5 Sonnet)
✅ Automatic fallback on model failure
✅ Integration with existing API selection logic

## Task-Specific Recommendations

### For Coding Projects
**Best:** DeepSeek Coder, Claude 3.5 Sonnet, GPT-4 Turbo
- Use for: code generation, refactoring, debugging

### For Analysis & Research  
**Best:** Claude 3.5 Sonnet, Claude 3 Opus, Gemini Pro 1.5
- Use for: data analysis, research, documentation

### For Creative Writing
**Best:** GPT-4 Turbo, Gemini Pro 1.5, Claude 3 Opus
- Use for: content creation, storytelling, marketing

### For Complex Reasoning
**Best:** OpenAI o1, Claude 3.5 Sonnet, DeepSeek Chat
- Use for: problem solving, planning, decision making

### For Mathematical Tasks
**Best:** OpenAI o1, Qwen 2.5 72B, DeepSeek Chat
- Use for: calculations, proofs, numerical analysis

## Integration Points

### Existing Agent System
- ProjectManager: Uses Claude 3.5 Sonnet via OpenRouter
- CodeGenerator: Uses DeepSeek Coder or GPT-4 via OpenRouter
- UIDesigner: Uses Gemini or GPT-4 via OpenRouter
- Debugger: Uses Claude 3.5 Sonnet via OpenRouter

### API Endpoints
- `/run_real`: Automatically uses OpenRouter when enabled
- Model selection based on artifact type
- Fallback to direct APIs if OpenRouter unavailable

### CLI Integration
- `cc run` command uses OpenRouter by default
- Automatic model selection based on objective
- Full fallback chain support

## Benefits

1. **Access to Best Models**: Single API for 50+ top models
2. **Cost Efficiency**: Intelligent tier and model selection
3. **Reliability**: Automatic fallbacks ensure high availability
4. **Flexibility**: Auto-select or manual model choice
5. **Performance**: Task-optimized model matching
6. **Future-Proof**: New models automatically available

## Future Enhancements

- Streaming responses for real-time output
- Usage tracking and cost analytics
- Model performance metrics
- User preferences for model selection
- A/B testing between models
