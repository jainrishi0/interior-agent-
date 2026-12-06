"""Runtime configuration. Everything comes from environment variables; keys are read, never stored or logged."""
import os


def _int(name, default):
    return int(os.environ.get(name, default))


def _float(name, default):
    return float(os.environ.get(name, default))


def db_path():
    return os.environ.get("II_DB", "interior_intelligence.sqlite3")


def live():
    return os.environ.get("II_LIVE", "0") == "1"


def providers():
    return [p.strip() for p in os.environ.get("II_PROVIDERS", "fake").split(",") if p.strip()]


def max_retries():
    return _int("II_MAX_RETRIES", 3)


def max_selfcheck():
    return _int("II_MAX_SELFCHECK", 2)


def timeout():
    return _float("II_TIMEOUT", 90)


def budget():
    return _int("II_BUDGET", 400)


def lease_seconds():
    return _int("II_LEASE", 120)


def worker_sleep():
    return _float("II_WORKER_SLEEP", 0.5)


# OpenAI-compatible endpoints. Base URL may be overridden with II_<NAME>_BASE_URL.
PROVIDERS = {
    "freemodel": {"base_url": "", "key_env": "FREEMODEL_API_KEY"},  # no public default: set II_FREEMODEL_BASE_URL
    "openai": {"base_url": "https://api.openai.com/v1", "key_env": "OPENAI_API_KEY"},
    "gemini": {"base_url": "https://generativelanguage.googleapis.com/v1beta/openai", "key_env": "GEMINI_API_KEY"},
    "groq": {"base_url": "https://api.groq.com/openai/v1", "key_env": "GROQ_API_KEY"},
    "openrouter": {"base_url": "https://openrouter.ai/api/v1", "key_env": "OPENROUTER_API_KEY"},
    "ollama": {"base_url": "http://localhost:11434/v1", "key_env": None},
    "vllm": {"base_url": "http://localhost:8000/v1", "key_env": "VLLM_API_KEY"},
}


def provider_settings(name):
    """(base_url, api_key or None). Returns None if the provider is unknown or has no base URL."""
    if name not in PROVIDERS:
        return None
    p = PROVIDERS[name]
    base = os.environ.get("II_%s_BASE_URL" % name.upper(), p["base_url"]).rstrip("/")
    if not base:
        return None
    key = os.environ.get(p["key_env"]) if p["key_env"] else None
    return base, key
