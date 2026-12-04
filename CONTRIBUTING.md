# Contributing to V-Twin

Read the [product scope](docs/product-scope.md), [architecture](docs/architecture/README.md), and [development commands](docs/development.md) before changing the numerical or application boundaries. Select a roadmap issue and check its acceptance criteria and dependencies.

Install from the lockfiles, work on a short-lived branch, and keep changes focused on the selected issue. Run the Python quality report, pytest, the analytical check, and the frontend checks listed in the development guide. A numerical change should include a relevant analytical, conservation, convergence, or independently observed reference; matching the implementation with itself is not validation.

Describe the resulting behavior and its tests in the pull request. Link changed model assumptions, parameter sources, schemas, and ADRs where relevant. Label synthetic/example data explicitly. Do not claim physical wear accuracy or a performance target from the foundation checks alone.

Commit source, examples, configuration, and intentional lockfile changes. Keep environments, build outputs, generated reports, credentials, acquired private datasets, and large result files out of Git. After changing dependencies, regenerate the appropriate lockfile, inspect the diff, and run the affected checks before pushing.

## Code standard

The standard is the configuration that runs in CI, not a style wish list. When a rule below and a tool disagree, the tool wins and this section is corrected. Run the checks before pushing; a red check is fixed, not silenced.

### Python (`src/`, `tests/`, `scripts/`)

| Rule | Where it is enforced | In practice |
| :--- | :--- | :--- |
| **Formatting** | `ruff format --check .` (line length 100) | Run `uv run --locked --extra api ruff format .`; never format by hand. |
| **Lint** | `ruff check .` with rule sets `E`, `F`, `I`, `UP`, `B`, `SIM`, `C4`, `RUF`, target Python 3.13 | Sorted imports, modern syntax (`X \| None`, built-in generics), no mutable defaults, no ambiguous Unicode in code. A `# noqa` names its rule and says why. |
| **Types** | `mypy src`, `strict = true` | Every function in `src/` is fully typed; no implicit `Any`. A `# type: ignore[code]` names its code. Only SciPy is exempted from missing stubs. |
| **Module boundaries** | Import Linter, two contracts in `pyproject.toml` | `domain`, `engine` and `ports` never import `adapters`, `bootstrap`, FastAPI, Starlette or Uvicorn. `application` depends on ports, never on `engine` or `adapters`. Only `bootstrap` chooses implementations. |
| **Tests** | `pytest` with `--strict-config --strict-markers` and warnings as errors | A behaviour change comes with its test. Numerical code is checked against an independent reference (analytical, conservation, convergence or measured), never against itself. |

Conventions the tools do not check, followed by the existing code:

- **SI units inside, conversions at the boundary.** Quantities carry their unit in the name (`stroke_m`, `crank_speed_rad_s`, `time_s`); millimetres, RPM and degrees exist only in case files and display code.
- **Expected failures are domain errors.** Raise a subclass of `vtwin.domain.errors.VTwinError` with a stable `code`; adapters map it to an HTTP status or an exit code. No bare `except:`, no error message carrying a secret, a host path or a request body.
- **Immutable records.** Domain records are frozen dataclasses; numerical arrays are binary64 and checked for shape and finiteness at the engine boundary.
- **Logs are structured.** Use the module logger with an `event` and a `run_id` in `extra`; never log tokens, headers or case contents.

One command runs the four Python gates and writes `artifacts/python-quality.json`:

```sh
uv run --locked --extra api python scripts/check_quality.py
uv run --locked --extra api pytest
```

### TypeScript and React (`web/`) — draft, owner Divin

| Rule | Where it is enforced | In practice |
| :--- | :--- | :--- |
| **Formatting** | Prettier: single quotes, no semicolons, trailing commas, width 100 | `npm --prefix web run format`; `format:check` runs in CI. |
| **Lint** | ESLint 9 with `eslint-config-next` (core web vitals, TypeScript) and `eslint-config-prettier`, `--max-warnings 0` | Hooks rules apply; a disabled rule names the rule and the reason on the line above. |
| **Types** | TypeScript `strict`, checked by `next build` | No `any` in application code; API responses are typed in `web/src/lib/api.ts`. |
| **Structure** | Next.js App Router, static export | Pages stay thin; client logic lives in `web/src/components/` and `web/src/lib/`. `web/src/components/ui/` holds generated shadcn/ui primitives: change them only for the shared theme. |
| **Tests** | Vitest with happy-dom and Testing Library | API client, derivations and user flows are tested with a mocked API; browser behaviour is covered by `scripts/smoke_dashboard.py`. |
| **Interface rules** | Review | Neutral greys only, no uppercase text, no oversized headings, no monospace font; numbers use tabular figures. |

```sh
npm --prefix web run check
```
