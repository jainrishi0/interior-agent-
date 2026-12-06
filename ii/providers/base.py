class ProviderError(RuntimeError):
    pass


class Provider:
    name = "base"

    def list_models(self):
        raise NotImplementedError

    def complete(self, model, system, user, schema):
        """Return a dict matching `schema` (JSON-schema object with `required`)."""
        raise NotImplementedError


def check_required(data, schema):
    if not isinstance(data, dict):
        raise ProviderError("output is not a JSON object")
    missing = [k for k in schema.get("required", []) if k not in data]
    if missing:
        raise ProviderError("output missing required fields: %s" % ", ".join(missing))
    return data
