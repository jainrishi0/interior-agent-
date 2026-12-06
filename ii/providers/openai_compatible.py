"""OpenAI-compatible chat provider (stdlib HTTP). Verifies the model is listed; never substitutes another."""
import json
import urllib.error
import urllib.request

from .. import config
from .base import Provider, ProviderError, check_required


class OpenAICompatibleProvider(Provider):
    def __init__(self, name, base_url, api_key=None, timeout=None):
        self.name, self.base_url, self._key = name, base_url.rstrip("/"), api_key
        self.timeout = timeout or config.timeout()
        self._models = None

    def __repr__(self):  # never show the key
        return "OpenAICompatibleProvider(%s, %s)" % (self.name, self.base_url)

    def _request(self, method, path, body=None):
        headers = {"Content-Type": "application/json"}
        if self._key:
            headers["Authorization"] = "Bearer " + self._key
        req = urllib.request.Request(self.base_url + path, method=method, headers=headers,
                                     data=json.dumps(body).encode() if body is not None else None)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                return json.loads(r.read().decode())
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            raise ProviderError("%s %s failed: %s" % (self.name, path, type(e).__name__)) from None

    def list_models(self):
        if self._models is None:
            data = self._request("GET", "/models")
            self._models = [m["id"] for m in data.get("data", []) if "id" in m]
        return self._models

    def complete(self, model, system, user, schema):
        if model not in self.list_models():
            raise ProviderError("model %s not listed by %s" % (model, self.name))
        body = {"model": model, "temperature": 0, "response_format": {"type": "json_object"},
                "messages": [{"role": "system", "content": system + "\nReply with one JSON object matching: "
                              + json.dumps(schema)}, {"role": "user", "content": user}]}
        data = self._request("POST", "/chat/completions", body)
        if data.get("model") and not str(data["model"]).startswith(model.split(":")[0]):
            raise ProviderError("provider answered with a different model: %s" % data["model"])
        try:
            text = data["choices"][0]["message"]["content"]
            out = json.loads(text[text.find("{"): text.rfind("}") + 1])
        except (KeyError, IndexError, TypeError, ValueError):
            raise ProviderError("could not parse JSON from %s" % self.name) from None
        return check_required(out, schema)


def from_config(name):
    s = config.provider_settings(name)
    return OpenAICompatibleProvider(name, *s) if s else None
