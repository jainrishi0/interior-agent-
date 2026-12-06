from . import config
from .models_catalogue import CATALOGUE, FALLBACK_TIERS
from .providers import FAKE_MODEL, FakeProvider, ProviderError
from .providers.openai_compatible import from_config

_fake = FakeProvider()


def _live_providers():
    out = []
    for name in config.providers():
        if name == "fake":
            continue
        p = from_config(name)
        if p is None:
            continue
        try:
            out.append((p, set(p.list_models())))
        except ProviderError:  # unavailable provider is skipped, never fatal
            continue
    return out


def route(tier, needs_vision=False, providers=None):
    """Fallback chain [(provider, model_id), ...]. Offline (II_LIVE=0): always the deterministic fake model."""
    if not config.live():
        return [(_fake, FAKE_MODEL)]
    providers = _live_providers() if providers is None else providers
    chain = []
    for t in [tier] + FALLBACK_TIERS.get(tier, []):
        for m in CATALOGUE:
            if m["tier"] != t or (needs_vision and not m["vision"]):
                continue
            for p, listed in providers:
                if m["id"] in listed and (p, m["id"]) not in chain:
                    chain.append((p, m["id"]))
    if "fake" in config.providers() and not needs_vision:
        chain.append((_fake, FAKE_MODEL))
    return chain


def available_models():
    if not config.live():
        return [{"provider": "fake", "id": FAKE_MODEL, "tier": "all", "vision": False}]
    out = []
    for p, listed in _live_providers():
        for m in CATALOGUE:
            if m["id"] in listed:
                out.append({"provider": p.name, "id": m["id"], "tier": m["tier"], "vision": m["vision"]})
    return out
