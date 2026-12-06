import json

from . import evidence
from .specialists import SPECIALISTS


def review(conn, task, output):
    """Independent deterministic review. verdict: pass | warn | block. Stored in `reviews`."""
    c = SPECIALISTS[task["specialist"]]
    findings = []
    for key in c.schema["required"]:
        v = output.get(key) if isinstance(output, dict) else None
        if v in (None, "", []):
            findings.append({"severity": "block", "message": "required field missing", "field": key})
    if c.default_evidence == evidence.REQUIRES_PROFESSIONAL_VALIDATION:
        findings.append({"severity": "warn", "message": "%s output requires professional validation before "
                         "client or construction use" % c.discipline})
    verdict = "block" if any(f["severity"] == "block" for f in findings) else (
        "warn" if findings else "pass")
    conn.execute("INSERT INTO reviews(task_id, reviewer, verdict, findings) VALUES (?,?,?,?)",
                 (task["id"], c.reviewer, verdict, json.dumps(findings)))
    return verdict, findings
