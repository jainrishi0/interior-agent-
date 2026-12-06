# INTERIOR INTELLIGENCE

Local-first AI platform for architecture, interior design and built-environment work.
Python, FastAPI and SQLite. An autonomous worker runs a project brief through a set of
specialists, then self-checks, reviews and synthesises their output. It does this without human input.

**Offline by default.** Out of the box every model call goes to a deterministic fake provider.
No network, no keys and no cost. Live models are opt-in.

## Install

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Test

```bash
II_LIVE=0 II_PROVIDERS=fake pytest -q
```

## Run

```bash
python run.py                    # http://127.0.0.1:8000
python worker.py <project_id>    # run one project to a terminal state from the CLI
```

`II_HOST` and `II_PORT` change the address.

The web UI lets you:
- create a project and run the autonomous worker;
- run the restaurant scenario;
- see each deliverable with the model used, its evidence class, whether it is client-safe, and any professional sign-off warnings.

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/` | Web UI |
| GET | `/api/version` | App version and live/offline mode |
| GET | `/api/models` | Models available now (fake model offline) |
| POST | `/api/projects` | `{"name", "brief", "run": bool}` |
| GET | `/api/projects` | List projects |
| GET | `/api/projects/{id}` | Project, tasks, latest synthesis |
| POST | `/api/projects/{id}/run` | Run the autonomous worker |
| POST | `/api/projects/{id}/cancel` | Cancel |
| POST | `/api/spatial/validate` | Validate a `SpatialModel` |
| POST | `/api/scenario/restaurant` | Run the 120-cover restaurant acceptance scenario |

## Configuration

| Variable | Default | Meaning |
|---|---|---|
| `II_DB` | `interior_intelligence.sqlite3` | SQLite file (WAL, foreign keys, busy timeout) |
| `II_LIVE` | `0` | `1` enables live model calls |
| `II_PROVIDERS` | `fake` | Comma list: `freemodel, openai, gemini, groq, openrouter, ollama, vllm, fake` |
| `II_MAX_RETRIES` | `3` | Attempts per task (provider failure or review block) |
| `II_MAX_SELFCHECK` | `2` | Self-check reworks before a task fails |
| `II_TIMEOUT` | `90` | HTTP timeout, seconds |
| `II_BUDGET` | `400` | Max model calls per project |
| `II_LEASE` | `120` | Task lease, seconds (restart safety) |
| `II_WORKER_SLEEP` | `0.5` | Wait when other workers hold every runnable task |

### Optional live models

All providers use OpenAI-compatible `/models` and `/chat/completions`. Keys are read only from
the environment and are never logged or stored:

| Provider | Key variable | Base URL override |
|---|---|---|
| `openai` | `OPENAI_API_KEY` | `II_OPENAI_BASE_URL` |
| `gemini` | `GEMINI_API_KEY` | `II_GEMINI_BASE_URL` |
| `groq` | `GROQ_API_KEY` | `II_GROQ_BASE_URL` |
| `openrouter` | `OPENROUTER_API_KEY` | `II_OPENROUTER_BASE_URL` |
| `ollama` | none | `II_OLLAMA_BASE_URL` |
| `vllm` | `VLLM_API_KEY` | `II_VLLM_BASE_URL` |
| `freemodel` | `FREEMODEL_API_KEY` | `II_FREEMODEL_BASE_URL` (required) |

```bash
export OPENROUTER_API_KEY=...        # never commit this
II_LIVE=1 II_PROVIDERS=openrouter,fake python run.py
```

How the router picks a model:
- It asks each configured provider for `/models`.
- It keeps only catalogue models (`ii/models_catalogue.py`) that a provider really lists.
- Vision tasks get only vision-capable models.
- It returns a fallback chain, and providers it cannot reach are skipped.
- A model is never swapped silently. If a reply names a different model, the reply is rejected.

## How a project runs

1. `create_project` stores the brief.
2. `start_project` picks specialists and builds the dependency graph:
   - residential briefs: brief → space programming → interior design → materials → cost;
   - restaurant, cafe, hotel, retail, kitchen or dining briefs also get kitchen planning and MEP coordination.
3. The worker claims a runnable task under a lease and routes a model, falling back on provider errors.
4. It runs a deterministic self-check (empty fields, thin items, at least 2 zones, at least 2 cost lines). A failure goes back to pending for rework, up to `II_MAX_SELFCHECK`.
5. An independent review follows. A block goes to correction and a retry; a warning flags work that needs professional validation.
6. When every task is terminal, the project ends `complete`, `partial`, `failed` or `cancelled`. A new immutable, versioned synthesis artifact records each deliverable with:
   - the model used;
   - the evidence class;
   - whether it is client-safe;
   - open questions and the sign-offs still required.
7. Rerunning a finished project changes nothing. A crashed worker's expired lease is picked up again.

## Safety limits

- Evidence classes: `verified`, `calculated`, `research_supported`, `model_generated_suggestion`,
  `assumption`, `missing`, `unverified_claim`, `professionally_approved`, `requires_professional_validation`.
  Only `verified`, `calculated`, `research_supported` and `professionally_approved` are client-safe.
- `professionally_approved` needs a recorded human approval token (`evidence.approve`). Nothing upgrades itself.
- MEP coordination and kitchen planning always default to `requires_professional_validation`.
- AI images, renders and mood references are concept-only, never construction documentation.
- Geometry (`ii/geometry.py`) is pure and deterministic. Models may use its results but cannot change them.

## Capability status

| Capability | Status |
|---|---|
| Offline deterministic pipeline, worker, review, synthesis | Working, tested |
| Spatial validation (area, doors >= 900 mm, room refs, containment, collisions, 1.5 m2/cover) | Working, tested |
| Restaurant scenario (120 covers, valid) | Working, tested |
| Live OpenAI-compatible providers | Implemented. Not exercised against real endpoints in this build |
| Vision inputs (images) | Routing only. No image upload yet |
| Code / regulatory compliance | Not provided. Professional validation required |

## What remains unverified

- No live provider was called while this was built, so the live path is covered only by unit tests with stubs.
- The catalogue model IDs are candidates. Each one is used only if a provider's `/models` lists it.
- Fake-provider content is placeholder text that has the right shape. Its value is in testing the pipeline, not in the design advice it gives.
- The furniture-in-room check tests corners only. It is exact for convex rooms.
