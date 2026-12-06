import json

from . import evidence
from .specialists import SPECIALISTS


def synthesize(conn, project_id):
    """Collect done tasks into a new immutable, versioned 'synthesis' artifact."""
    p = conn.execute("SELECT * FROM projects WHERE id=?", (project_id,)).fetchone()
    tasks = conn.execute("SELECT * FROM tasks WHERE project_id=? ORDER BY id", (project_id,)).fetchall()
    deliverables, questions, signoff = [], [], []
    for t in tasks:
        if t["state"] != "done":
            continue
        out = json.loads(t["output"])
        safe = evidence.is_client_safe(t["evidence"])
        deliverables.append({"specialist": t["specialist"], "artifact": SPECIALISTS[t["specialist"]].artifact,
                             "model_used": t["model_used"], "evidence": t["evidence"], "client_safe": safe,
                             "content": out})
        questions += out.get("open_questions", [])
        if t["evidence"] == evidence.REQUIRES_PROFESSIONAL_VALIDATION:
            signoff.append("%s (%s): sign-off by a qualified professional required"
                           % (t["specialist"], SPECIALISTS[t["specialist"]].discipline))
    doc = {"project": {"id": p["id"], "name": p["name"], "state": p["state"]},
           "deliverables": deliverables,
           "incomplete": [t["specialist"] for t in tasks if t["state"] != "done"],
           "open_questions": questions,
           "professional_signoff_required": signoff,
           "notice": "AI output is concept-level. Images and mood references are not construction documents."}
    ver = conn.execute("SELECT COALESCE(MAX(version),0)+1 FROM artifacts WHERE project_id=? AND kind='synthesis'",
                       (project_id,)).fetchone()[0]
    doc["version"] = ver
    conn.execute("INSERT INTO artifacts(project_id, kind, version, content) VALUES (?,?,?,?)",
                 (project_id, "synthesis", ver, json.dumps(doc)))
    return doc


def latest(conn, project_id):
    row = conn.execute("SELECT content FROM artifacts WHERE project_id=? AND kind='synthesis' ORDER BY version DESC "
                       "LIMIT 1", (project_id,)).fetchone()
    return json.loads(row["content"]) if row else None
