import json

from . import lifecycle
from .specialists import SPECIALISTS, select_specialists
from .specialists.registry import dependencies


def audit(conn, project_id, event, **detail):
    conn.execute("INSERT INTO audit(project_id, event, detail) VALUES (?,?,?)", (project_id, event, json.dumps(detail)))


def create_project(conn, name, brief):
    if not name.strip() or not brief.strip():
        raise ValueError("name and brief are required")
    pid = conn.execute("INSERT INTO projects(name, brief) VALUES (?,?)", (name.strip(), brief.strip())).lastrowid
    audit(conn, pid, "project_created", name=name)
    conn.commit()
    return pid


def work_graph(brief):
    selected = select_specialists(brief)
    return [{"specialist": n, "depends_on": dependencies(n, selected)} for n in selected]


def start_project(conn, project_id):
    p = conn.execute("SELECT * FROM projects WHERE id=?", (project_id,)).fetchone()
    if p is None:
        raise KeyError(project_id)
    if p["state"] != "planned":
        return  # already started: idempotent
    for node in work_graph(p["brief"]):
        c = SPECIALISTS[node["specialist"]]
        conn.execute("INSERT OR IGNORE INTO tasks(project_id, specialist, capability, tier, needs_vision, depends_on,"
                     " evidence) VALUES (?,?,?,?,?,?,?)",
                     (project_id, c.name, ",".join(c.capabilities), c.tier, int(c.needs_vision),
                      json.dumps(node["depends_on"]), c.default_evidence))
    lifecycle.set_project_state(conn, project_id, "running")
    audit(conn, project_id, "project_started", tasks=len(work_graph(p["brief"])))
    conn.commit()


def cancel_project(conn, project_id):
    p = conn.execute("SELECT state FROM projects WHERE id=?", (project_id,)).fetchone()
    if p is None:
        raise KeyError(project_id)
    if p["state"] in lifecycle.PROJECT_TERMINAL:
        return p["state"]
    conn.execute("UPDATE tasks SET state='cancelled', lease_until=NULL WHERE project_id=? AND state NOT IN "
                 "('done','failed','cancelled')", (project_id,))
    lifecycle.set_project_state(conn, project_id, "cancelled")
    audit(conn, project_id, "project_cancelled")
    conn.commit()
    return "cancelled"
