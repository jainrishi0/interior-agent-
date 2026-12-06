"""Run one project to a terminal state from the command line: python worker.py <project_id>"""
import json
import sys

from ii import db
from ii.worker_loop import run_until_done

if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python worker.py <project_id>")
    r = run_until_done(db.connect(), int(sys.argv[1]))
    print(json.dumps({"state": r["state"], "deliverables": len((r["synthesis"] or {}).get("deliverables", []))}))
