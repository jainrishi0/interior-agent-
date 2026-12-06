# Verification

Date: 2026-12-06. Platform: Windows 11, Python 3.12.10.

## Commands run

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
II_LIVE=0 II_PROVIDERS=fake pytest -q
II_PORT=8799 python run.py          # port 8000/8765 were in use on the build machine
curl 127.0.0.1:8799/api/version
curl 127.0.0.1:8799/api/models
curl -X POST 127.0.0.1:8799/api/scenario/restaurant
curl 127.0.0.1:8799/
```

## Results

- `pytest -q`: **28 passed** (1 deprecation warning from starlette's TestClient, harmless).
- `python run.py`: server started; `GET /` served the UI.
- `GET /api/version`: `{"name":"INTERIOR INTELLIGENCE","version":"0.1.0","live":false}`.
- `GET /api/models`: only `fake-deterministic-1` (offline).
- `POST /api/scenario/restaurant`:
  - state `complete`, with a synthesis;
  - spatial validation valid, `dining_covers = 120`;
  - `mep_coordination` evidence `requires_professional_validation`, client_safe `false`.

## Acceptance criteria

| # | Criterion | Result |
|---|---|---|
| 1 | `pytest -q` passes | PASS |
| 2 | `python run.py` starts the app | PASS |
| 3 | `/api/version` returns version | PASS |
| 4 | `/api/models` returns fake model offline | PASS |
| 5 | Restaurant scenario: synthesis + 120 covers | PASS |
| 6 | MEP not client-safe, needs validation | PASS |
| 7 | No live call unless `II_LIVE=1` | PASS (test patches `urllib.request.urlopen` to fail; worker + scenario still complete) |
| 8 | `VERIFICATION.md` exists | PASS |

## Files created

```
requirements.txt  run.py  worker.py  .gitignore  README.md  VERIFICATION.md
ii/__init__.py api.py config.py context.py db.py evidence.py geometry.py lifecycle.py migrations.py
   models.py models_catalogue.py orchestrator.py review.py router.py scenario.py spatial.py
   synthesis.py worker_loop.py
ii/providers/__init__.py base.py fake.py openai_compatible.py
ii/specialists/__init__.py contracts.py registry.py selfcheck.py
ii/web/index.html
tests/conftest.py test_geometry.py test_lifecycle.py test_orchestration.py test_router.py
      test_spatial.py test_worker.py
```

## Bugs fixed during the build

- The first smoke run used port 8765, which another program already had, so it failed. It was rerun on 8799 through `II_PORT`. No code change was needed.
- No test failures came up. All 28 tests passed on the first run.

## Known limitations

- The live providers were not called against real endpoints. They are covered by stub and unreachable-host tests only.
- Fake output is placeholder text with the right shape.
- The furniture-in-room test checks corners only, which is exact for convex rooms.
- Vision tasks are routed, but images cannot be uploaded yet.
- This is a single-process worker. Leases make restarts safe; no multi-process load test has been run.

## Live model calls and secrets

- **Live model calls were not used.** `II_LIVE=0` was set throughout.
- **Secrets: none found or printed.** A regex scan for key patterns found no matches, keys are read only from the environment, and `.env` is in `.gitignore`.
