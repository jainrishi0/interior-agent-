from ii import router
from ii.models_catalogue import CATALOGUE
from ii.providers import FAKE_MODEL


class StubProvider:
    def __init__(self, name, models):
        self.name, self.models = name, models


def test_fake_mode_always_fake():
    chain = router.route("reasoning", needs_vision=True)
    assert [m for _, m in chain] == [FAKE_MODEL]
    assert router.available_models()[0]["id"] == FAKE_MODEL


def test_live_filters_to_listed_and_vision(monkeypatch):
    monkeypatch.setenv("II_LIVE", "1")
    monkeypatch.setenv("II_PROVIDERS", "openrouter")
    p = StubProvider("openrouter", None)
    providers = [(p, {"gpt-6-astra", "deepseek-v4-pro", "deepseek-v4-flash-vision", "not-in-catalogue"})]
    chain = [m for _, m in router.route("reasoning", providers=providers)]
    assert chain[:2] == ["gpt-6-astra", "deepseek-v4-pro"] and "not-in-catalogue" not in chain
    vision = [m for _, m in router.route("vision", needs_vision=True, providers=providers)]
    assert vision == ["deepseek-v4-flash-vision", "gpt-6-astra"]
    vis_ids = {c["id"] for c in CATALOGUE if c["vision"]}
    assert set(vision) <= vis_ids


def test_live_skips_unavailable_provider(monkeypatch):
    monkeypatch.setenv("II_LIVE", "1")
    monkeypatch.setenv("II_PROVIDERS", "freemodel,ollama")
    monkeypatch.setenv("II_OLLAMA_BASE_URL", "http://127.0.0.1:9")  # nothing listens: must not crash
    monkeypatch.setenv("II_TIMEOUT", "1")
    assert router.route("balanced") == []
