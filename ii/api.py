import json
import os

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from . import __version__, config, db, lifecycle, router
from .models import SpatialModel
from .orchestrator import cancel_project, create_project
from .scenario import run_restaurant
from .spatial import validate_spatial_model
from .synthesis import latest
from .worker_loop import run_until_done

app = FastAPI(title="INTERIOR INTELLIGENCE", version=__version__)
_conn = None


def conn():
    global _conn
    if _conn is None:
        _conn = db.connect()
    return _conn


class NewProject(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    brief: str = Field(min_length=1, max_length=20000)
    run: bool = False


def _project(pid):
    c = conn()
    p = c.execute("SELECT * FROM projects WHERE id=?", (pid,)).fetchone()
    if p is None:
        raise HTTPException(404, "project not found")
    tasks = [{k: (json.loads(t[k]) if k in ("output", "inputs", "depends_on") and t[k] else t[k]) for k in t.keys()}
             for t in c.execute("SELECT * FROM tasks WHERE project_id=? ORDER BY id", (pid,))]
    return {**dict(p), "tasks": tasks, "synthesis": latest(c, pid)}


@app.get("/", response_class=HTMLResponse)
def index():
    with open(os.path.join(os.path.dirname(__file__), "web", "index.html"), encoding="utf-8") as f:
        return f.read()


@app.get("/api/version")
def version():
    return {"name": "INTERIOR INTELLIGENCE", "version": __version__, "live": config.live()}


@app.get("/api/models")
def models():
    return {"live": config.live(), "models": router.available_models()}


@app.post("/api/projects")
def new_project(body: NewProject):
    try:
        pid = create_project(conn(), body.name, body.brief)
    except ValueError as e:
        raise HTTPException(422, str(e))
    if body.run:
        run_until_done(conn(), pid)
    return _project(pid)


@app.get("/api/projects")
def list_projects():
    return [dict(r) for r in conn().execute("SELECT id, name, state, created_at FROM projects ORDER BY id DESC")]


@app.get("/api/projects/{pid}")
def get_project(pid: int):
    return _project(pid)


@app.post("/api/projects/{pid}/run")
def run_project(pid: int):
    _project(pid)
    run_until_done(conn(), pid)
    return _project(pid)


@app.post("/api/projects/{pid}/cancel")
def cancel(pid: int):
    try:
        cancel_project(conn(), pid)
    except KeyError:
        raise HTTPException(404, "project not found")
    except lifecycle.TransitionError as e:
        raise HTTPException(409, str(e))
    return _project(pid)


@app.post("/api/spatial/validate")
def spatial(model: SpatialModel):
    return validate_spatial_model(model)


@app.post("/api/scenario/restaurant")
def restaurant():
    return run_restaurant(conn())
