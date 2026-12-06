import time
import urllib.request

import pytest

from ii.orchestrator import cancel_project, create_project
from ii.providers import FAKE_MODEL
from ii.scenario import run_restaurant
from ii.specialists import selfcheck as sc
from ii.worker_loop import run_until_done


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("live provider call attempted with II_LIVE=0")
    monkeypatch.setattr(urllib.request, "urlopen", boom)


def test_worker_completes_autonomously(conn):
    pid = create_project(conn, "Living", "Residential living room refresh")
    r = run_until_done(conn, pid)
    assert r["state"] == "complete"
    d = r["synthesis"]["deliverables"]
    assert len(d) == 5
    assert all(x["model_used"] == "fake:" + FAKE_MODEL and x["evidence"] for x in d)
    assert conn.execute("SELECT COUNT(*) FROM reviews").fetchone()[0] == 5


def test_restaurant_scenario_and_mep_not_client_safe(conn):
    r = run_restaurant(conn)
    assert r["state"] == "complete"
    assert r["spatial_validation"]["valid"] and r["spatial_validation"]["calculations"]["dining_covers"] == 120
    mep = next(x for x in r["synthesis"]["deliverables"] if x["specialist"] == "mep_coordination")
    assert mep["evidence"] == "requires_professional_validation" and mep["client_safe"] is False
    assert any("mep_coordination" in s for s in r["synthesis"]["professional_signoff_required"])


def test_cancellation(conn):
    pid = create_project(conn, "R", "restaurant")
    run_until_done(conn, pid, max_steps=2)
    assert cancel_project(conn, pid) == "cancelled"
    r = run_until_done(conn, pid)
    assert r["state"] == "cancelled"
    states = {row[0] for row in conn.execute("SELECT state FROM tasks WHERE project_id=?", (pid,))}
    assert "pending" not in states and "running" not in states


def test_rerun_is_idempotent(conn):
    pid = create_project(conn, "Living", "Residential bedroom")
    first = run_until_done(conn, pid)
    counts = [conn.execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0] for t in ("tasks", "reviews", "artifacts")]
    second = run_until_done(conn, pid)
    assert second == first
    assert counts == [conn.execute("SELECT COUNT(*) FROM %s" % t).fetchone()[0] for t in ("tasks", "reviews", "artifacts")]


def test_restart_recovers_expired_lease(conn):
    pid = create_project(conn, "Living", "Residential study")
    run_until_done(conn, pid, max_steps=1)
    # simulate a crashed worker holding a task with an expired lease
    tid = conn.execute("SELECT id FROM tasks WHERE project_id=? AND state='pending' LIMIT 1", (pid,)).fetchone()[0]
    conn.execute("UPDATE tasks SET state='running', lease_until=? WHERE id=?", (time.time() - 1, tid))
    conn.commit()
    assert run_until_done(conn, pid)["state"] == "complete"


def test_selfcheck_failure_reworks_then_fails(conn, monkeypatch):
    monkeypatch.setattr("ii.worker_loop.selfcheck", lambda name, out: ["zones needs at least 2 items"]
                        if name == "space_programming" else [])
    pid = create_project(conn, "Living", "Residential lounge")
    r = run_until_done(conn, pid)
    t = conn.execute("SELECT state, selfchecks FROM tasks WHERE project_id=? AND specialist='space_programming'",
                     (pid,)).fetchone()
    assert t["state"] == "failed" and t["selfchecks"] == 2
    assert r["state"] == "partial"  # brief_analyst done, dependants failed


def test_selfcheck_rules():
    assert sc.selfcheck("space_programming", {"summary": "s", "zones": ["Dining zone"], "adjacencies": ["a b"],
                                              "assumptions": ["x y"]}) == ["zones needs at least 2 items"]
    assert "missing or empty: summary" in sc.selfcheck("cost_analyst", {"summary": ""})
    assert sc.selfcheck("materials", {"summary": "ok", "finishes": [" "], "maintenance": ["a b c"],
                                      "assumptions": ["a b c"]}) == ["thin or blank items in finishes"]


def test_api_endpoints(tmp_path, monkeypatch):
    monkeypatch.setenv("II_DB", str(tmp_path / "api.sqlite3"))
    from fastapi.testclient import TestClient
    import ii.api as api
    api._conn = None
    c = TestClient(api.app)
    assert c.get("/api/version").json()["version"]
    assert c.get("/api/models").json()["models"][0]["id"] == FAKE_MODEL
    assert "INTERIOR INTELLIGENCE" in c.get("/").text
    p = c.post("/api/projects", json={"name": "L", "brief": "Residential living room", "run": True}).json()
    assert p["state"] == "complete" and c.get("/api/projects").json()[0]["id"] == p["id"]
    r = c.post("/api/scenario/restaurant").json()
    assert r["spatial_validation"]["calculations"]["dining_covers"] == 120 and r["synthesis"]
    assert c.post("/api/spatial/validate", json={"rooms": []}).json()["valid"]
    assert c.post("/api/projects/%d/cancel" % p["id"]).json()["state"] == "complete"
    assert c.get("/api/projects/9999").status_code == 404
    api._conn.close()
    api._conn = None
