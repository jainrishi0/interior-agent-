from .registry import SPECIALISTS

MIN_ITEMS = {("space_programming", "zones"): 2, ("cost_analyst", "line_items"): 2}


def selfcheck(name, output):
    """Deterministic problems list; empty means pass."""
    problems = []
    if not isinstance(output, dict):
        return ["output is not an object"]
    for key in SPECIALISTS[name].schema["required"]:
        v = output.get(key)
        if v is None or (isinstance(v, (str, list)) and not v):
            problems.append("missing or empty: %s" % key)
        elif isinstance(v, list):
            thin = [i for i in v if not isinstance(i, str) or len(i.strip()) < 3]
            if thin:
                problems.append("thin or blank items in %s" % key)
            need = MIN_ITEMS.get((name, key))
            if need and len(v) < need:
                problems.append("%s needs at least %d items" % (key, need))
    return problems
