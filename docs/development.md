# Development foundation

V-Twin's foundation contains an installable numerical package, a headless [runner](runner.md) with a filesystem result store, a first slider-crank kinematics model, a protected local API, and a Next.js dashboard. No Hydra dynamics, friction/lubrication or calibrated wear model, dashboards, or 3D viewer is implemented yet. Those capabilities keep their own roadmap issues.

**Frontend:** Next.js (React)/TypeScript with shadcn/ui components and its Recharts-based charts, exported as static files to `web/dist` and served by `vtwin serve` ([ADR 0001](architecture/adr/0001-local-application-and-ui-boundary.md)). It replaced the Vue/Vite scaffold on November 13, 2026. ADR 0001 named ECharts for plots; the dashboard uses shadcn's chart component, which wraps Recharts, so that the UI kit stays consistent.

## Supported toolchain

| Tool | Version and source of truth |
| :--- | :--- |
| CPython | **3.13.16**, selected by `.python-version`; package supports the 3.13 series. |
| uv | **0.13.1**, enforced in `pyproject.toml`. |
| Node.js | **24.18.1**, selected by `.node-version` and `.nvmrc`. |
| npm | **11.16.0**, recorded in `web/package.json` and pinned in CI. |
| Python dependencies | Exact distributions/hashes in `uv.lock`, including platform-specific wheels. |
| Frontend dependencies | Exact resolution/integrity in `web/package-lock.json`; use `npm ci`. |

Install uv using its [platform instructions](https://docs.astral.sh/uv/getting-started/installation/) and use the versions above. uv can obtain the Python runtime specified by the project. Install the pinned Node/npm toolchain before frontend commands. [uv project locking](https://docs.astral.sh/uv/guides/projects/).

Windows, macOS, and Linux are CI targets. CI records the Python/platform/CPU architecture in its quality report; it does not establish compatibility with every OS/browser/CPU version or the resource limits of the [reported team machines](../benchmarks/README.md#machine-register). The current reference profiles have 16 GB RAM: Pacien with integrated graphics and Divin with a dedicated GPU. That hardware evaluation belongs to #39. The foundation has no GPU dependency and loads no 3D library.

## Install and run

Run the same commands from the repository root in PowerShell, zsh, or bash:

```sh
uv sync --locked --extra api
npm --prefix web ci
npm --prefix web run build
uv run --locked --extra api vtwin serve
```

`uv run --locked --extra api vtwin` without a command opens an interactive shell (run, list, compare, background jobs); the [CLI guide](cli.md) describes every command.

Open the launch URL printed on stderr, `http://127.0.0.1:8000/#session=…`; its fragment carries the per-launch session token for the run API. The startup screen checks the API connection. Stop the local process with Ctrl+C. The default launch expects `web/dist/index.html`; a missing build produces an actionable CLI error.

Open the dashboard from the launch URL: **Lancer les deux calculs** runs the reference and variant cases one after the other, then overlays displacement and velocity on a shared crank-angle or time axis. The run pickers compare any two completed runs; **Importer un export CLI** displays a file produced by `vtwin export` when the HTTP path is not available. The card « Clic → premier graphique lisible » measures, in the browser, the delay from the click to the first rendered chart and to the full comparison; the values are also pushed to `window.__vtwinTimings` for the #46 bench.

For frontend development, start the API with a fixed token and an allowed dev origin in one terminal:

```sh
VTWIN_SESSION_TOKEN=<at least 32 characters> uv run --locked --extra api vtwin serve --no-web --allow-origin http://127.0.0.1:3000
```

In another terminal, start Next.js against that API:

```sh
NEXT_PUBLIC_VTWIN_API=http://127.0.0.1:8000 npm --prefix web run dev
```

Open `http://127.0.0.1:3000/#session=<the same token>`. The fragment is moved to `sessionStorage` and removed from the address bar. Restart the Python process after backend changes; frontend edits reload automatically.

### Configuration

`vtwin serve --help` documents the supported flags. `VTWIN_HOST` and `VTWIN_PORT` have CLI equivalents `--host` and `--port`; command-line values take precedence. The host is restricted to `127.0.0.1` or `localhost`, including when it comes from the environment. Ports must be between 1 and 65535. The normal examples use IPv4 loopback.

The optional `.env.example` contains these two settings without secrets. Copy it to `.env` if needed, then load it explicitly:

```sh
uv run --env-file .env --locked --extra api vtwin serve
```

An `.env` file is not loaded implicitly. If the API port changes during frontend development, update `NEXT_PUBLIC_VTWIN_API` accordingly. The session token is generated at each launch and is deliberately not an `.env` setting.

### Current API surface

| Route | Meaning |
| :--- | :--- |
| `GET /health` | Process liveness and package version. Public. |
| `GET /api/v1/capabilities` | Stage, version, model list, limits, session header; simulation available when served by `vtwin serve`. Public. |
| `GET /api/v1/openapi.json` | Machine-readable API schema. Public. |
| `POST /api/v1/runs` | Submit a `vtwin.kinematic-case` document; `202` with the persisted run ID, `422` with field paths when invalid, `409 workspace_busy` while a run executes. |
| `GET /api/v1/runs`, `GET /api/v1/runs/{id}` | Recent runs and one run's status, progress, error and KPIs. |
| `GET /api/v1/runs/{id}/manifest`, `…/events` | Frozen inputs, versions and provenance; lifecycle events. |
| `GET /api/v1/runs/{id}/series?observables=&start=&limit=` | Completed results with units, at most 20 000 samples per page. |
| `POST /api/v1/runs/{id}/resume` | Continue an interrupted or retryable failed run. |
| `/` and built frontend assets | Served when a UI build is selected. |

Run routes require the `X-VTwin-Session` token printed in the launch URL, a same-origin or explicitly allowed dev origin, and bounded requests. `vtwin serve` owns its workspace: CLI runs against the same `--data-dir` fail with `workspace_busy` while it is running. Errors, logs, access controls and backup/restore are documented in the [policy page](architecture/errors-logging-security.md).

For frontend development, start the API with `--allow-origin http://127.0.0.1:3000`. Other settings: `--data-dir`/`VTWIN_DATA_DIR`, `--run-timeout-s`/`VTWIN_RUN_TIMEOUT_S`, `--log-level`/`VTWIN_LOG_LEVEL`, `--log-format`/`VTWIN_LOG_FORMAT`.

## Quality and tests

```sh
uv run --locked --extra api python scripts/check_quality.py
uv run --locked --extra api pytest --cov=vtwin --cov-report=term-missing --cov-report=xml:artifacts/coverage.xml --junitxml=artifacts/pytest.xml
uv run --locked --extra api vtwin check-numerics
npm --prefix web run check
uv build --no-sources
uv run --locked --extra api python scripts/smoke_http.py
uv run --locked --extra api python scripts/smoke_dashboard.py
```

The Python quality command runs Ruff lint/format checks, strict mypy for `src`, and two Import Linter contracts. The core cannot import HTTP/entrypoint adapters; application services cannot import numerical implementations. The composition root selects the implementation.

The numerical tests compare decay and a coupled oscillator against analytical solutions, check output sampling and binary64 values, and reject invalid policies, states, grids, derivatives, and a singular problem. These verify the integration module's software/numerical contract. Their tolerances are explicitly for those analytical references and are not physical-model or wear-validation tolerances.

HTTP tests use [HTTPX's ASGI transport](https://fastapi.tiangolo.com/advanced/async-tests/). CLI tests exercise invalid input and environment configuration through real subprocesses. The smoke command launches the built UI/API together on an available local port, checks the metadata routes, submits a protected run, reads its series, checks the refusal of an invalid case and of a missing token, then stops the process. Vitest tests cover the API client (session header, structured errors, busy retry, pagination), the demo cases against `examples/cases`, the comparison derivations, the CLI-export import and the dashboard flow with a mocked API.

Reports are generated under the ignored `artifacts/` directory: `python-quality.json`, `pytest.xml`, `coverage.xml`, and CI's `eslint.json`/`vitest.xml`. Python distributions are in `dist/`; the frontend build is in `web/dist/`. Generated reports are CI artifacts rather than committed snapshots.

To apply formatting deliberately:

```sh
uv run --locked --extra api ruff check . --fix
uv run --locked --extra api ruff format .
npm --prefix web run format
```

### CI

[Foundation CI](https://github.com/V-Twin-EIP/V-Twin/actions/workflows/ci.yml) runs on pushes, pull requests, and manual dispatch. Each Windows/macOS/Linux job installs locked dependencies, checks Python quality/import boundaries, runs numerical/CLI/HTTP tests, builds distributions, checks/tests/builds the frontend, and launches the real local server. Reports and builds are uploaded per platform even when a prior step fails.

A separate core-only job installs a **non-editable wheel** without API or development dependencies, verifies that FastAPI is absent, and runs `vtwin check-numerics`. GitHub Actions are pinned to commit SHAs. Workflow permissions are limited to repository read access; no repository secrets are required.

### Performance inventory

The [performance protocol](performance.md) defines the three sandbox KPIs and the evidence needed before adopting budgets. Collect metadata on each actual target computer with:

```sh
uv run --locked --extra api python scripts/performance_inventory.py --label pacien-16gb-igpu --output artifacts/performance/pacien-16gb-igpu.json
```

The command uses the pinned development-only psutil dependency and leaves unavailable/manual context explicit. It collects environment metadata, not a performance baseline. Complete browser, graphics, power/display, background-load, BLAS/thread and storage information before running a benchmark. CI records its own inventory under `artifacts/performance/`; its integration test exercises the command on all three OS targets without introducing a wall-time performance gate.

### Runner load and resilience bench

```sh
uv run --locked --extra api python scripts/benchmark_runner.py --label raphael-m4-16gb --output artifacts/performance/runner-api.json
```

It starts the real server, measures the nominal kinematic case through the API (3 warm-ups, 30 attempts), an output ramp and concurrent submissions, then runs six software-fault scenarios. `--quick` is the reduced version exercised by `tests/test_benchmark_runner.py` in CI, without timing thresholds. See the [baseline](../benchmarks/README.md#november-12-runner-api-baseline-46).

## Module responsibilities

| Path | Implemented responsibility |
| :--- | :--- |
| `src/vtwin/domain/` | Framework-independent numerical policy, trajectory, kinematic case, run lifecycle/checkpoint and error records. |
| `src/vtwin/ports/` | Replaceable integrator, kinematics engine and run store protocols. |
| `src/vtwin/engine/` | SciPy ODE adapter with finite/shape/completeness checks; closed-form slider-crank kinematics. |
| `src/vtwin/application/` | Analytical foundation check; case validation; run prepare/compute/publish/resume/replay use cases. |
| `src/vtwin/bootstrap/` | Explicit selection of the SciPy, kinematics and filesystem-store implementations; data-directory default. |
| `src/vtwin/adapters/` | CLI and optional FastAPI entrypoints; filesystem run store and workspace lock. |
| `web/src/lib/` | API client and session token, demo cases, result derivations and export import. |
| `web/src/components/dashboard/` | Dashboard: runs, indicators, compared charts, history; shadcn/ui primitives in `web/src/components/ui/`. No 3D. |
| `tests/`, `web/src/**/*.test.ts(x)` | Numerical, adapter and frontend checks. |
| `scripts/`, `.github/workflows/` | Quality reports, real-server smoke check, cross-platform CI. |

The [V1 architecture](architecture/README.md) retains the target module layout. Storage, acquisition, physical/wear models, persistent workers, and full visualization are subsequent implementation work. Review a related ADR when changing an architectural boundary.
