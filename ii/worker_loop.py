"""Autonomous worker: claims tasks with leases, routes models, self-checks, reviews, reworks, synthesises."""
import json
import time
import uuid

from . import config, lifecycle
from .context import build_context
from .orchestrator import audit, start_project
from .providers import ProviderError
from .review import review
from .router import route
from .specialists.selfcheck import selfcheck
from .synthesis import latest, synthesize

ACTIVE = ("running", "selfcheck", "review", "correction")


def _task(conn, tid):
    return conn.execute("SELECT * FROM tasks WHERE id=?", (tid,)).fetchone()


def _recover(conn, pid, now):
    # restart safety: work whose lease expired goes back to the queue
    conn.execute("UPDATE tasks SET state='pending', lease_until=NULL WHERE project_id=? AND state IN (%s) "
                 "AND (lease_until IS NULL OR lease_until < ?)" % ",".join("?" * len(ACTIVE)), (pid, *ACTIVE, now))
    # tasks blocked by a failed/cancelled dependency cannot run
    for t in conn.execute("SELECT * FROM tasks WHERE project_id=? AND state='pending'", (pid,)).fetchall():
        deps = json.loads(t["depends_on"])
        if deps and conn.execute("SELECT 1 FROM tasks WHERE project_id=? AND specialist IN (%s) AND state IN "
                                 "('failed','cancelled')" % ",".join("?" * len(deps)), (pid, *deps)).fetchone():
            lifecycle.set_task_state(conn, t["id"], "failed", output=json.dumps({"error": "dependency failed"}))
            audit(conn, pid, "task_failed", task=t["specialist"], reason="dependency failed")


def _claim(conn, pid, now):
    for t in conn.execute("SELECT * FROM tasks WHERE project_id=? AND state='pending' ORDER BY id", (pid,)).fetchall():
        deps = json.loads(t["depends_on"])
        done = conn.execute("SELECT COUNT(*) FROM tasks WHERE project_id=? AND state='done' AND specialist IN (%s)"
                            % ",".join("?" * len(deps)), (pid, *deps)).fetchone()[0] if deps else 0
        if done != len(deps):
            continue
        cur = conn.execute("UPDATE tasks SET state='running', lease_until=? WHERE id=? AND state='pending'",
                           (now + config.lease_seconds(), t["id"]))
        if cur.rowcount == 1:
            conn.commit()
            return _task(conn, t["id"])
    return None


def _retry_or_fail(conn, t, reason, counter="attempts", limit=None):
    n = t[counter] + 1
    limit = limit or config.max_retries()
    new = "failed" if n >= limit else "pending"
    lifecycle.set_task_state(conn, t["id"], new, **{counter: n, "lease_until": None})
    audit(conn, t["project_id"], "task_" + ("failed" if new == "failed" else "retry"), task=t["specialist"],
          reason=reason, count=n)


def _cancelled(conn, t):
    return _task(conn, t["id"])["state"] == "cancelled"


def process(conn, t):
    pid = t["project_id"]
    system, user = build_context(conn, t)
    output, used = None, None
    for provider, model in route(t["tier"], bool(t["needs_vision"])):
        calls = conn.execute("SELECT model_calls FROM projects WHERE id=?", (pid,)).fetchone()[0]
        if calls >= config.budget():
            lifecycle.set_task_state(conn, t["id"], "failed", lease_until=None)
            audit(conn, pid, "budget_exhausted", task=t["specialist"])
            return
        conn.execute("UPDATE projects SET model_calls=model_calls+1 WHERE id=?", (pid,))
        from .specialists import SPECIALISTS
        try:
            output = provider.complete(model, system, user, SPECIALISTS[t["specialist"]].schema)
            used = "%s:%s" % (provider.name, model)
            break
        except ProviderError as e:  # fall back to the next model in the chain
            audit(conn, pid, "provider_fallback", task=t["specialist"], model=model, error=str(e)[:200])
    if _cancelled(conn, t):
        return
    if output is None:
        return _retry_or_fail(conn, t, "no provider produced output")
    lifecycle.set_task_state(conn, t["id"], "selfcheck", output=json.dumps(output), model_used=used)
    problems = selfcheck(t["specialist"], output)
    if problems:
        inputs = json.loads(t["inputs"])
        inputs["rework"] = problems
        conn.execute("UPDATE tasks SET inputs=? WHERE id=?", (json.dumps(inputs), t["id"]))
        return _retry_or_fail(conn, _task(conn, t["id"]), "; ".join(problems), "selfchecks", config.max_selfcheck())
    lifecycle.set_task_state(conn, t["id"], "review")
    verdict, findings = review(conn, _task(conn, t["id"]), output)
    if verdict == "block":
        lifecycle.set_task_state(conn, t["id"], "correction")
        return _retry_or_fail(conn, _task(conn, t["id"]), "review blocked")
    lifecycle.set_task_state(conn, t["id"], "done", lease_until=None)
    audit(conn, pid, "task_done", task=t["specialist"], model=used, verdict=verdict)


def _finish(conn, pid):
    states = [r[0] for r in conn.execute("SELECT state FROM tasks WHERE project_id=?", (pid,))]
    if any(s not in lifecycle.TASK_TERMINAL for s in states):
        return None
    final = "complete" if all(s == "done" for s in states) else ("partial" if "done" in states else "failed")
    lifecycle.set_project_state(conn, pid, final)
    synthesize(conn, pid)
    audit(conn, pid, "project_" + final)
    conn.commit()
    return final


def run_until_done(conn, project_id, max_steps=500):
    """Run to a terminal state without human input. Rerunning a finished project changes nothing."""
    p = conn.execute("SELECT state FROM projects WHERE id=?", (project_id,)).fetchone()
    if p is None:
        raise KeyError(project_id)
    if p["state"] == "planned":
        start_project(conn, project_id)
    worker = uuid.uuid4().hex[:8]
    for _ in range(max_steps):
        state = conn.execute("SELECT state FROM projects WHERE id=?", (project_id,)).fetchone()["state"]
        if state in lifecycle.PROJECT_TERMINAL:
            return {"state": state, "synthesis": latest(conn, project_id)}
        now = time.time()
        _recover(conn, project_id, now)
        t = _claim(conn, project_id, now)
        if t is None:
            if _finish(conn, project_id) is None:
                conn.commit()
                time.sleep(config.worker_sleep())  # others hold leases; wait for them
            continue
        audit(conn, project_id, "task_claimed", task=t["specialist"], worker=worker)
        process(conn, t)
        conn.commit()
    state = conn.execute("SELECT state FROM projects WHERE id=?", (project_id,)).fetchone()["state"]
    return {"state": state, "synthesis": latest(conn, project_id)}
