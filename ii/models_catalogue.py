"""Candidate models by tier. Listing here is not availability: the router keeps only ids a provider's /models returns."""
TIERS = ("reasoning", "vision", "balanced", "cheap_bulk")

CATALOGUE = [
    {"id": "claude-opus-5-5", "label": "Claude Opus 5.5", "tier": "reasoning", "vision": True, "providers": ["openrouter"]},
    {"id": "claude-sonnet-5", "label": "Claude Sonnet 5", "tier": "balanced", "vision": True, "providers": ["openrouter"]},
    {"id": "claude-haiku-5-5", "label": "Claude Haiku 5.5", "tier": "cheap_bulk", "vision": True, "providers": ["openrouter"]},
    {"id": "gpt-6-astra", "label": "GPT-6 Astra", "tier": "reasoning", "vision": True, "providers": ["openai", "openrouter"]},
    {"id": "gpt-6.2-astra", "label": "GPT-6.2 Astra", "tier": "reasoning", "vision": True, "providers": ["openai", "openrouter"]},
    {"id": "gpt-6-luna", "label": "GPT-6 Luna", "tier": "balanced", "vision": True, "providers": ["openai", "openrouter"]},
    {"id": "gpt-5.6-terra", "label": "GPT-5.6 Terra", "tier": "cheap_bulk", "vision": False, "providers": ["openai", "openrouter"]},
    {"id": "grok-4.5", "label": "Grok 4.5", "tier": "reasoning", "vision": True, "providers": ["openrouter"]},
    {"id": "deepseek-v4-pro", "label": "DeepSeek V4 Pro", "tier": "reasoning", "vision": False, "providers": ["openrouter", "vllm"]},
    {"id": "deepseek-v4-flash", "label": "DeepSeek V4 Flash", "tier": "cheap_bulk", "vision": False, "providers": ["openrouter", "vllm", "groq"]},
    {"id": "deepseek-v4-flash-vision", "label": "DeepSeek V4 Flash Vision", "tier": "vision", "vision": True, "providers": ["openrouter", "vllm"]},
    {"id": "gemini-3-pro", "label": "Gemini 3 Pro", "tier": "vision", "vision": True, "providers": ["gemini", "openrouter"]},
    {"id": "llama-4-maverick", "label": "Llama 4 Maverick", "tier": "balanced", "vision": True, "providers": ["groq", "ollama", "openrouter"]},
    {"id": "qwen3-coder", "label": "Qwen3", "tier": "cheap_bulk", "vision": False, "providers": ["ollama", "vllm", "freemodel"]},
]

# when a tier has nothing available, try these next
FALLBACK_TIERS = {"reasoning": ["balanced"], "vision": ["reasoning", "balanced"], "balanced": ["reasoning", "cheap_bulk"],
                  "cheap_bulk": ["balanced"]}
