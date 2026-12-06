from .models import ProjectState as P, TaskState as T

TASK_TRANSITIONS = {
    T.pending: {T.running, T.cancelled, T.failed},
    T.running: {T.selfcheck, T.pending, T.failed, T.cancelled},
    T.selfcheck: {T.review, T.pending, T.failed, T.cancelled},
    T.review: {T.done, T.correction, T.failed, T.cancelled},
    T.correction: {T.pending, T.failed, T.cancelled},
    T.done: set(), T.failed: set(), T.cancelled: set(),
}
PROJECT_TRANSITIONS = {
    P.planned: {P.running, P.cancelled},
    P.running: {P.complete, P.partial, P.failed, P.cancelled},
    P.complete: set(), P.partial: set(), P.failed: set(), P.cancelled: set(),
}
TASK_TERMINAL = {T.done.value, T.failed.value, T.cancelled.value}
PROJECT_TERMINAL = {P.complete.value, P.partial.value, P.failed.value, P.cancelled.value}


class TransitionError(ValueError):
    pass


def check_task(old, new):
    if T(new) not in TASK_TRANSITIONS[T(old)]:
        raise TransitionError("task %s -> %s not allowed" % (old, new))


def check_project(old, new):
    if P(new) not in PROJECT_TRANSITIONS[P(old)]:
        raise TransitionError("project %s -> %s not allowed" % (old, new))


def set_task_state(conn, task_id, new, **fields):
    old = conn.execute("SELECT state FROM tasks WHERE id=?", (task_id,)).fetchone()["state"]
    check_task(old, new)
    cols = ", ".join(["state=?"] + ["%s=?" % k for k in fields])
    conn.execute("UPDATE tasks SET %s WHERE id=?" % cols, [new, *fields.values(), task_id])


def set_project_state(conn, project_id, new):
    old = conn.execute("SELECT state FROM projects WHERE id=?", (project_id,)).fetchone()["state"]
    check_project(old, new)
    conn.execute("UPDATE projects SET state=? WHERE id=?", (new, project_id))
