"""Deterministic offline provider: same inputs give the same schema-shaped JSON, no network."""
import hashlib
import json

from .base import Provider, check_required

FAKE_MODEL = "fake-deterministic-1"


class FakeProvider(Provider):
    name = "fake"

    def list_models(self):
        return [FAKE_MODEL]

    def complete(self, model, system, user, schema):
        if model != FAKE_MODEL:
            from .base import ProviderError
            raise ProviderError("fake provider only serves %s" % FAKE_MODEL)
        seed = hashlib.sha256((system + "\n" + user).encode()).hexdigest()[:8]
        title = schema.get("title", "output")
        out = {}
        for key, spec in schema.get("properties", {}).items():
            t = spec.get("type")
            if t == "array":
                n = max(3, spec.get("minItems", 0))
                out[key] = ["%s %s item %d (ref %s)" % (title, key.replace("_", " "), i + 1, seed) for i in range(n)]
            elif t in ("number", "integer"):
                out[key] = int(seed, 16) % 1000 + 100
            else:
                out[key] = "%s %s for this brief (ref %s)" % (title, key.replace("_", " "), seed)
        return check_required(json.loads(json.dumps(out)), schema)
