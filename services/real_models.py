import os
import uuid
from typing import Optional

ANTHROPIC_KEY = os.environ.get("ANTHROPIC_API_KEY")
OPENAI_KEY = os.environ.get("OPENAI_API_KEY")
GEMINI_KEY = os.environ.get("GEMINI_API_KEY")
OPENROUTER_KEY = os.environ.get("OPENROUTER_API_KEY")


async def call_claude(prompt: str) -> Optional[str]:
    if not ANTHROPIC_KEY:
        return None
    url = "https://api.anthropic.com/v1/messages"
    headers = {
        "x-api-key": ANTHROPIC_KEY,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    }
    body = {
        "model": "claude-3-5-sonnet-20240620",
        "max_tokens": 1200,
        "messages": [{"role": "user", "content": prompt}],
    }
    import httpx

    try:
        if os.getenv("CC_TRACE","0").lower() in {"1","true","yes"}:
            import sys
            print(f"[CC_TRACE] sending to PROVIDER", {"model": body.get("model"), "endpoint": url, "has_key": bool(ANTHROPIC_KEY)}, file=sys.stderr)
        async with httpx.AsyncClient(timeout=60) as client:
            r = await client.post(url, headers=headers, json=body)
            r.raise_for_status()
            data = r.json()
            content = "".join([blk.get("text", "") for blk in data.get("content", [])])
            return content
    except Exception as e:
        return f"[ERROR Anthropic: {e}]"


async def call_gpt4(prompt: str) -> Optional[str]:
    if not OPENAI_KEY:
        return None
    url = "https://api.openai.com/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {OPENAI_KEY}",
        "Content-Type": "application/json",
    }
    body = {
        "model": "gpt-4o-mini",  # or "gpt-4o"
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.2,
        "max_tokens": 1200,
    }
    import httpx

    try:
        if os.getenv("CC_TRACE","0").lower() in {"1","true","yes"}:
            import sys
            print(f"[CC_TRACE] sending to PROVIDER", {"model": body.get("model"), "endpoint": url, "has_key": bool(OPENAI_KEY)}, file=sys.stderr)
        async with httpx.AsyncClient(timeout=60) as client:
            r = await client.post(url, headers=headers, json=body)
            r.raise_for_status()
            data = r.json()
            return data["choices"][0]["message"]["content"]
    except Exception as e:
        return f"[ERROR OpenAI: {e}]"


async def call_gemini(prompt: str) -> Optional[str]:
    if not GEMINI_KEY:
        return None
    # Generative Language API v1beta (text-only)
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={GEMINI_KEY}"
    body = {"contents": [{"parts": [{"text": prompt}]}]}
    import httpx

    try:
        if os.getenv("CC_TRACE","0").lower() in {"1","true","yes"}:
            import sys
            print(f"[CC_TRACE] sending to PROVIDER", {"model": "gemini-1.5-flash", "endpoint": "generativelanguage.googleapis.com", "has_key": bool(GEMINI_KEY)}, file=sys.stderr)
        async with httpx.AsyncClient(timeout=60) as client:
            r = await client.post(url, headers=None, json=body)
            r.raise_for_status()
            data = r.json()
            return data["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as e:
        return f"[ERROR Gemini: {e}]"


async def call_openrouter(
    prompt: str, 
    model: Optional[str] = None,
    task_type: str = "general",
    temperature: float = 0.2,
    max_tokens: int = 2000,
    fallback: bool = True
) -> Optional[str]:
    """
    Call OpenRouter API with intelligent model selection
    
    Args:
        prompt: The prompt to send
        model: Specific model to use (optional, will auto-select if not provided)
        task_type: Type of task for auto-selection (coding, analysis, creative, etc.)
        temperature: Sampling temperature (0.0-1.0)
        max_tokens: Maximum tokens to generate
        fallback: Whether to try fallback models on failure
        
    Returns:
        Model response or error message
    """
    if not OPENROUTER_KEY:
        return None

    # Auto-select model if not specified
    if not model:
        from services.openrouter_models import get_best_model
        model = get_best_model(task_type=task_type)

    url = "https://openrouter.ai/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {OPENROUTER_KEY}",
        "HTTP-Referer": "https://codecompanion.dev",
        "X-Title": "CodeCompanion Orchestra",
        "Content-Type": "application/json",
    }
    body = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": temperature,
        "max_tokens": max_tokens,
    }

    import httpx

    try:
        if os.getenv("CC_TRACE","0").lower() in {"1","true","yes"}:
            import sys
            print(f"[CC_TRACE] OpenRouter call", {"model": model, "task": task_type}, file=sys.stderr)
        
        async with httpx.AsyncClient(timeout=90) as client:
            r = await client.post(url, headers=headers, json=body)
            r.raise_for_status()
            data = r.json()
            return data["choices"][0]["message"]["content"]
    except Exception as e:
        error_msg = f"[ERROR OpenRouter {model}: {e}]"
        
        # Try fallback models if enabled
        if fallback and not model.startswith("fallback-"):
            from services.openrouter_models import model_selector, TaskType
            try:
                task = TaskType(task_type.lower())
            except ValueError:
                task = TaskType.GENERAL
            
            fallback_models = model_selector.get_fallback_chain(task)
            for fallback_model in fallback_models:
                if fallback_model != model:
                    result = await call_openrouter(
                        prompt=prompt,
                        model=f"fallback-{fallback_model}",
                        temperature=temperature,
                        max_tokens=max_tokens,
                        fallback=False  # Prevent infinite recursion
                    )
                    if result and not result.startswith("[ERROR"):
                        return result
        
        return error_msg


async def call_best_available(
    prompt: str, 
    task_type: str = "general",
    prefer_openrouter: bool = True
) -> Optional[str]:
    """
    Call the best available API based on feature flags and task type
    
    Args:
        prompt: The prompt to send
        task_type: Type of task (coding, analysis, creative, reasoning, etc.)
        prefer_openrouter: Whether to prefer OpenRouter over direct APIs
        
    Returns:
        Model response or None
    """
    from settings import settings

    # If simulation mode is enabled, return None to trigger simulation
    if settings.SIMULATION_MODE:
        return None

    # If not using real API, return None
    if not settings.should_use_real_api():
        return None

    # Try OpenRouter first if enabled and available
    if prefer_openrouter and settings.USE_OPENROUTER and OPENROUTER_KEY:
        result = await call_openrouter(
            prompt=prompt,
            task_type=task_type,
            fallback=True  # Enable automatic fallback to other models
        )
        if result and not result.startswith("[ERROR"):
            return result

    # Fallback to direct APIs based on task type
    task_to_api_map = {
        "coding": [call_claude, call_gpt4],
        "analysis": [call_claude, call_gpt4],
        "creative": [call_gpt4, call_gemini],
        "reasoning": [call_claude, call_gpt4],
        "debugging": [call_claude, call_gpt4],
        "planning": [call_claude, call_gpt4],
        "general": [call_claude, call_gpt4, call_gemini],
    }
    
    # Get preferred APIs for this task
    preferred_apis = task_to_api_map.get(task_type, task_to_api_map["general"])
    
    for api_call in preferred_apis:
        result = await api_call(prompt)
        if result and not result.startswith("[ERROR"):
            return result

    # Last resort: try any available API
    for api_call in [call_claude, call_gpt4, call_gemini]:
        if api_call not in preferred_apis:
            result = await api_call(prompt)
            if result and not result.startswith("[ERROR"):
                return result

    return None


async def real_e2e(objective: str) -> dict:
    """
    Minimal real pipeline:
      - SpecDoc via Claude (if key), fallback GPT-4 if not
      - CodePatch via GPT-4 (if key), fallback Claude
      - DesignDoc via Gemini (if key), fallback GPT-4
      - TestPlan via GPT-4
      - EvalReport via Claude
    """
    run_id = f"R-{uuid.uuid4().hex[:8]}"
    out = []
    usage_stats = {}

    def add(kind, agent, content, conf=0.75):
        out.append(
            {"type": kind, "agent": agent, "confidence": conf, "content": content}
        )

    # SpecDoc via Claude or GPT-4
    spec = await call_claude(f"Write a crisp SpecDoc for: {objective}")
    if spec and not spec.startswith("[ERROR"):
        add("SpecDoc", "Claude", spec)
    else:
        spec = await call_gpt4(f"Write a crisp SpecDoc for: {objective}")
        add("SpecDoc", "GPT-4", spec or "[no key configured]")

    # CodePatch via GPT-4 or Claude
    code = await call_gpt4(
        f"Return ONLY a unified diff CodePatch that implements: {objective}. Keep it minimal."
    )
    if code and not code.startswith("[ERROR"):
        add("CodePatch", "GPT-4", code)
    else:
        code = await call_claude(
            f"Return ONLY a unified diff CodePatch that implements: {objective}. Keep it minimal."
        )
        add("CodePatch", "Claude", code or "[no key configured]")

    # DesignDoc via Gemini or GPT-4
    design = await call_gemini(f"Draft a brief DesignDoc (UI/UX) for: {objective}")
    if design and not design.startswith("[ERROR"):
        add("DesignDoc", "Gemini", design)
    else:
        design = await call_gpt4(f"Draft a brief DesignDoc (UI/UX) for: {objective}")
        add("DesignDoc", "GPT-4", design or "[no key configured]")

    # TestPlan via GPT-4 or Claude
    tests = await call_gpt4(f"Write a minimal TestPlan for: {objective}")
    if tests and not tests.startswith("[ERROR"):
        add("TestPlan", "GPT-4", tests)
    else:
        tests = await call_claude(f"Write a minimal TestPlan for: {objective}")
        add("TestPlan", "Claude", tests or "[no key configured]")

    # EvalReport via Claude or GPT-4
    review = await call_claude(
        f"Review the CodePatch and TestPlan for: {objective}. Return an EvalReport with risks and next steps."
    )
    if review and not review.startswith("[ERROR"):
        add("EvalReport", "Claude", review)
    else:
        review = await call_gpt4(
            f"Review the CodePatch and TestPlan for: {objective}. Return an EvalReport."
        )
        add("EvalReport", "GPT-4", review or "[no key configured]")

    return {
        "run_id": run_id,
        "artifacts": out,
        "usage": usage_stats,
        "models": {
            "claude": bool(ANTHROPIC_KEY),
            "gpt4": bool(OPENAI_KEY),
            "gemini": bool(GEMINI_KEY),
        },
    }
