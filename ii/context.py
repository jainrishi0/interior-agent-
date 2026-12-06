import json


def build_context(conn, task):
    """System + user prompt: the brief plus outputs of the tasks this one depends on."""
    from .specialists import SPECIALISTS
    c = SPECIALISTS[task["specialist"]]
    brief = conn.execute("SELECT brief FROM projects WHERE id=?", (task["project_id"],)).fetchone()["brief"]
    upstream = {}
    for name in json.loads(task["depends_on"]):
        row = conn.execute("SELECT output FROM tasks WHERE project_id=? AND specialist=?",
                           (task["project_id"], name)).fetchone()
        if row and row["output"]:
            upstream[name] = json.loads(row["output"])
    system = ("You are the %s specialist (%s) of an interior architecture studio. Concept-level advice only; "
              "never claim structural, MEP, fire, accessibility or regulatory approval." % (c.name, c.discipline))
    user = json.dumps({"brief": brief, "inputs": json.loads(task["inputs"]), "upstream": upstream}, sort_keys=True)
    return system, user
