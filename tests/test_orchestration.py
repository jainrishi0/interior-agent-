import json

from ii.orchestrator import create_project, start_project, work_graph
from ii.specialists import SPECIALISTS, select_specialists


def test_residential_has_no_kitchen_planning():
    s = select_specialists("Residential living room for a family, warm materials")
    assert "kitchen_planning" not in s and "mep_coordination" not in s
    assert s[0] == "brief_analyst"


def test_restaurant_includes_kitchen_and_mep():
    for word in ("restaurant", "cafe", "hotel", "retail", "kitchen", "dining"):
        s = select_specialists("A new %s fit-out" % word)
        assert "kitchen_planning" in s and "mep_coordination" in s, word


def test_dependency_order():
    graph = work_graph("Premium restaurant with full BOH")
    seen = set()
    for node in graph:
        assert set(node["depends_on"]) <= seen, node
        seen.add(node["specialist"])
    cost = next(n for n in graph if n["specialist"] == "cost_analyst")
    assert set(cost["depends_on"]) == {"materials", "kitchen_planning"}


def test_contracts_complete():
    for c in SPECIALISTS.values():
        assert c.discipline and c.tier and c.capabilities and c.artifact and c.schema["required"] and c.reviewer
    assert SPECIALISTS["mep_coordination"].default_evidence == "requires_professional_validation"


def test_start_project_creates_graph_once(conn):
    pid = create_project(conn, "R", "restaurant")
    start_project(conn, pid)
    start_project(conn, pid)
    rows = conn.execute("SELECT specialist, depends_on FROM tasks WHERE project_id=?", (pid,)).fetchall()
    assert len(rows) == 7
    assert json.loads([r for r in rows if r["specialist"] == "brief_analyst"][0]["depends_on"]) == []
    assert conn.execute("SELECT COUNT(*) FROM audit WHERE project_id=?", (pid,)).fetchone()[0] >= 2
