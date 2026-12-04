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

Examples, wrong on the left, expected on the right:

| Avoid | Write instead | Why |
| :--- | :--- | :--- |
| `stroke = 86` | `stroke_m = 0.086` | SI inside, unit in the name: nobody has to guess mm or m. |
| `def peak(values, unit: Optional[str] = None)` | `def peak(values: FloatArray, unit: str \| None = None) -> float` | Fully typed for mypy strict; `X \| None` instead of `Optional`. |
| `def run(cases=[]):` | `def run(cases: list[KinematicCase] \| None = None) -> None:` | A mutable default is shared between calls (Ruff `B006`). |
| `raise ValueError("bad speed")` | `raise InvalidInput("Case document is invalid.", details=[FieldIssue("operating_point.crank_speed.value", "Out of range.")])` | A domain error carries a stable `code` and the field path the UI shows. |
| `except: pass` | `except OSError as error: raise StorageFailure(f"Cannot write export: {error.strerror}.") from error` | No silent failure; the message has no host path or secret. |
| `archive = tarfile.open(path, "r:gz")  # noqa` | `archive = tarfile.open(path, "r:gz")  # noqa: SIM115 - closed by the with below` | A suppression names its rule and its reason. |
| `from vtwin.adapters.http import app` in `domain/` | Depend on a protocol from `vtwin.ports` | Import Linter rejects the inner layer importing an adapter. |
| `logger.info(f"run {run_id} done, token={token}")` | `logger.info("run_completed", extra={"event": "run_completed", "run_id": run_id})` | Structured, searchable, and never a token. |
| `assert evaluate(case) == evaluate(case)` | `assert np.allclose(x, r * (1 - np.cos(theta)) + ..., rtol=1e-12)` | A model is checked against an independent analytical reference, not itself. |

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

Examples, wrong on the left, expected on the right:

| Avoid | Write instead | Why |
| :--- | :--- | :--- |
| `const label = "Run A";` | `const label = 'Run A'` | Prettier: single quotes, no semicolons. Run `npm --prefix web run format`. |
| `const body: any = await response.json()` | `const body = (await response.json()) as { run: RunRecord }`, with `RunRecord` declared in `lib/api.ts` | No `any`: API shapes are typed once, in one place. |
| `fetch('/api/v1/runs')` inside a component or `page.tsx` | `client.runs(50)` through `VTwinClient` in `lib/api.ts` | Session header, errors and paging handled in one client. |
| Unit conversion or a maximum computed inside JSX | `summarize(result).maxSpeedMs` from `lib/results.ts` | Derivations stay pure and unit-tested; components only display. |
| `// eslint-disable-next-line` | A comment line with the reason, then `// eslint-disable-next-line react-hooks/set-state-in-effect` | A suppression names its rule and says why. |
| Editing `components/ui/button.tsx` for one screen | `<Button variant="outline" size="sm" className="self-start">` at the call site | `ui/` holds the shared shadcn primitives. |
| `{speed} m/s` with a raw float | `{formatNumber(speed, 2)} m/s` in a `tabular` element | French number format, fixed digits, aligned figures. |
| `className="uppercase text-4xl font-mono"` | `className="tabular text-2xl font-semibold"` | Interface rules: no uppercase, no oversized headings, no monospace. |
| `localStorage.setItem('token', token)` or `console.log(token)` | `readSessionToken()` / `storeSessionToken()` in `lib/api.ts` | The token lives in `sessionStorage` for the tab only and is never logged. |
| A test calling the real local API | `vi.stubGlobal('fetch', fakeApi())`, then assert on what the user sees (`screen.findByText`) | Unit tests are deterministic; real browser behaviour belongs to `scripts/smoke_dashboard.py`. |
