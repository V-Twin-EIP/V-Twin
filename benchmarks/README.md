# Performance tracking

**PF.1 #39:** [KPI definitions, targets and protocol](../docs/performance.md). Register created on October 19, 2026 and updated on December 18, 2026. It records measured values with their perimeter and every metric still missing; no technical budget is adopted.

## KPI register

Updated **December 3, 2026**. Every measured value is on the kinematic demo workload ([kinematic-demo-v1](workloads/kinematic-demo-v1.json)), not on the SCN-001 ring–liner case. Machines tested: Raphael's MacBook Pro M4 / 16 GB only.

| Metric | User expectation | Measured, with variability | Perimeter and conditions | Adopted budget | Still unavailable |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Primary: `run_ready_s`, one case | ≤ 60 s per calculation, through usable initial graphs. | **155 ms** median, p95 174 ms, sd 20 ms after the worker start-up optimization (30/30 correct, [Dec 18](reports/worker-startup-2026-12-18.md)); 360 ms before on the same protocol. Dec 3 baseline: 362 ms ([report](reports/browser-baseline-2026-12-03.md)). API part alone, Nov 12: 306 ms. | Browser: click → reference line drawn, Chrome 158 headless, `c90560d`. API: POST → series decoded, Python client, `e5c8ad3`. | Unset. | Visible-window campaign; Pacien and Divin profiles; SCN-001 case. |
| Two-case comparison (supporting) | Measured separately; not part of the 60 s target. | 322 ms median, p95 430 ms after #47 (735 ms before; 741 ms on Dec 3). | Both cases run in sequence; each pays a worker start-up. | Unset. | Same as above. |
| Primary: `simulation_rate` | Batch workflow; no real-time requirement. | 312 s_sim/s_wall aggregate (Nov 12). | Closed-form kinematics: not indicative of an ODE or contact model. | Minimum unset. | Any rate from the film-thickness model (#11). |
| Primary: `peak_sampled_app_rss_bytes` | Usable on the 16 GB Pacien and Divin profiles, including dashboard-only operation. | Application group 189 MiB, browser group 1,109 MiB, same-tick sum 1,189 MiB (Dec 3). Without browser: 170 MiB nominal, 347 MiB at 1 M samples (Nov 12). | 50 ms sampling, shared pages counted once per process; headless Chrome profile dedicated to the bench. | Cap and headroom unset. | Visible-window browser memory; integrated-graphics profile; paging indicators. |
| Supporting: `stored_result_ready_s` | < 1 s, including retrieval and rendering. | 32 ms median fetched (p95 32, max 63, sd 6); 16 ms from the client cache. | Empty client cache after a page reload; 721 samples per run. | Unset. | Large outputs: API retrieval alone takes 1.45 s at 1 M samples (Nov 12). |
| Supporting: `curve_change_ready_s` | < 1 s. | 14 ms median, p95 17 ms, max 17 ms, sd 1 ms. | Angle ↔ time axis change, cached data. | Unset. | Curve change at SCN-001 output volumes. |
| Future twin: telemetry p95 | To define for the acquisition/consumer workflow. | Not measured by #46. The MQTT POC (#35) reports its own synthetic latencies. | — | Unset. | Signals, clock, payload and workload from #2/#35/#42. |

We set targets of **one minute per calculation** and **less than one second for result exploration**. They remain user expectations. The measured values show the demo path far below them; they do not qualify the reference machines or the physical case, so no budget is adopted.

### Conditions to reproduce on the ring–liner case (#11) before setting budgets

1. **Freeze the case.** Geometry, ring load, sliding speed profile, prescribed temperature and viscosity law of SCN-001/CONF-A, with sources (#3), and the oil variant changing a single parameter. Record its hash in a new workload file next to [sandbox-nominal-v1](workloads/sandbox-nominal-v1.json).
2. **Freeze the numerical policy and the outputs.** Formulation, solver, tolerances and grid of the film-thickness model; observables (minimum film thickness, friction force), units, sample count and bytes per run. Re-run the correctness check of #4 before any timing.
3. **Use the same stop points and repetitions.** `scripts/benchmark_browser.py` with the same rules: 3 warm-ups, 30 launches, 30 fetched opens after a reload, 30 cached opens, 30 curve changes, and the memory groups. Record failures and timeouts with the successful attempts.
4. **Measure on the reference profiles with a visible window.** Pacien's i5-1135G7 / Iris Xe and Divin's i5-7300HQ / GTX 1050 Ti, both 16 GB, with `--headed`, after completing their environment inventories. Keep each machine's series separate.
5. **Then derive budgets.** Compare `run_ready_s` with 60 s and the exploration series with 1 s on the slowest reference profile; take the engine span from the run KPIs to set a minimum `simulation_rate`; propose an RSS cap from the browser and application peaks with the OS headroom. Record each proposal with its workload revision, machine and raw report, as [the protocol](../docs/performance.md#budget-adoption-after-baseline) requires.

## Machine register

We recorded our team hardware on **October 24, 2026**. The [machine-readable inventory](hardware-inventory.json) preserves the reported values and unknown fields.

| Member / profile | CPU as reported | RAM | Graphics as reported |
| :--- | :--- | :--- | :--- |
| Pacien / `pacien-16gb-igpu` | 11th Gen Intel Core i5-1135G7 (x8 reported) | 16 GB | Intel Iris Xe Graphics (TGL GT2), integrated. |
| Divin / `divin-16gb-gtx1050ti` | Intel Core i5-7300HQ (x4 reported) | 16 GB | NVIDIA GeForce GTX 1050 Ti. |
| Raphael / `raphael-m4-16gb` | MacBook Pro, Apple M4 | 16 GB | Exact graphics configuration not supplied. |
| Mathieu / `mathieu-m4-16gb` | MacBook Pro, Apple M4 | 16 GB | Exact graphics configuration not supplied. |
| Adam / `adam-32gb-rtx5060` | 13th Gen Intel Core i7-13620H (2.40 GHz reported) | 32 GB | NVIDIA GeForce RTX 5060 Laptop GPU, 8 GB VRAM reported. |

The lowest reported system RAM is now **16 GB**. Divin's previous hardware description is superseded. Use **Pacien** for the integrated-graphics profile and **Divin** for a separate CPU/dedicated-GPU profile; their relative performance is not established. Keep dashboard-only operation available on every profile. The `x8`/`x4` multipliers are retained as reported and are not assertions about physical core counts.

These are reported specifications, not automatic inventories or benchmark results. Exact OS/browser versions, power/display settings, storage, BLAS/thread configuration and measured behavior still need collection on each machine. The two Macs remain distinct profiles even though the supplied specifications match. Hosted `ci-<os>` inventories establish collector portability, not qualification of any team computer.

## Collect an inventory

From a developer installation on the machine being recorded:

```sh
uv run --locked --extra api python scripts/performance_inventory.py --label pacien-16gb-igpu --output artifacts/performance/pacien-16gb-igpu.json
uv run --locked --extra api python scripts/performance_inventory.py --label divin-16gb-gtx1050ti --output artifacts/performance/divin-16gb-gtx1050ti.json
```

Run each command on the corresponding machine. Complete the browser, power/display, graphics, background-load, BLAS/thread and storage context before benchmarking. Automatic unknowns remain `null`; hardware labels do not invent missing specifications. Generated local reports are ignored under `artifacts/` and CI inventories accompany that run's artifacts.

The [nominal-workload record](workloads/sandbox-nominal-v1.json) lists the prerequisites for product measurements. It remains explicitly **not ready for execution** until its references and correctness criteria are frozen. #46 will add the real measurement command, raw records and baseline report. No engine benchmark command is advertised before it exists.

## October 26 progress

The nominal case is now explicitly linked to Adam's **SCN-001 / CONF-A** and its source revision. The workload record lists the remaining input owners; unresolved physical values are not replaced with arbitrary numbers.

An [analytical-core timing probe](reports/foundation-probe-2026-10-26.json) has been executed locally with 3 warm-ups and 30 measured, correctness-checked attempts. It measures the existing `y'=-y` check in one Python process. Raw attempts, timing statistics, runtime information and source hashes are retained. Its RSS observations are taken after each attempt and are **not application memory peaks**.

Reproduce that component-only observation with:

```sh
uv run --locked --extra api python scripts/measure_foundation.py --output artifacts/performance/foundation-probe.json
```

This is not the product baseline: no physical model, browser, queue, result publication or graphs are exercised. The three product KPI measurements and their technical budgets remain open.

## November 12 runner API baseline (#46)

[Report](reports/runner-api-baseline-2026-11-12.md) and [raw attempts](reports/runner-api-baseline-2026-11-12.json), recorded on `raphael-m4-16gb` at commit `e5c8ad3`. The worktree was flagged dirty only because of two untracked local folders outside the source tree (`.blame/`, `output/`). Workload: [kinematic-demo-v1](workloads/kinematic-demo-v1.json). Reproduce with:

```sh
uv run --locked --extra api python scripts/benchmark_runner.py --label raphael-m4-16gb --output benchmarks/reports/runner-api-baseline-<date>.json
```

**Path measured: HTTP API, no browser.** A Python client on loopback submits the case to `vtwin serve`; one worker is spawned, results are published, then every series page is fetched and decoded. The browser `run_ready_s` stays `null`: chart rendering and the first readable graph belong to #51.

| Result | Value | Reading |
| :--- | :--- | :--- |
| Nominal API run ready, 30 correct attempts | median 306 ms, p95 447 ms, max 457 ms | 98 % of it is spent between acceptance and the terminal state, while the engine itself takes 0.18 ms: starting a fresh `spawn` worker (Python + NumPy import) dominates. |
| Series retrieval and decoding, 721 samples | median 2.0 ms | Negligible at the demo size. |
| Stored result read | median 1.4 ms, max 5.0 ms | API part only of the < 1 s target. |
| Output ramp up to 997 201 samples | run ready 2.05 s, of which retrieval 1.45 s for 73.5 MB of JSON; peak RSS 347 MiB | Each 20 000-sample page re-verifies and reloads the whole series file. Fine for the demo; the first candidate for #47 at large volumes. |
| 8 simultaneous submissions × 3 rounds | 1 accepted, 7 `workspace_busy` each round; `/health` p95 ≤ 8.6 ms during the run | Single execution is enforced, and the coordinator stays responsive while the worker computes. |
| Resilience, 6 scenarios / 37 checks | all PASS | Invalid, foreign and oversize requests; out-of-order requests; duplicates; worker crash; coordinator killed mid-run (1440/7201 samples committed), restarted and resumed; hung worker stopped by the timeout. Resumed series are bit-identical to an uninterrupted run, with exact sample counts. |

All faults are **software** faults, injected with `VTWIN_FAULT_INJECTION`. No physical defect is simulated: SCN-004/005 need the tribology model.

### Proposals returned to #39

These are proposals from one machine and a demo workload, not adopted budgets.

- `run_ready_s`: the API part uses about 0.5 % of the 60 s target. The budget question moves to the browser part (#51) and the future physical model. Measure those before allocating stages.
- Worker start-up (≈ 0.3 s per run) is the dominant fixed cost. A persistent worker would remove most of it; justify it in #47 once a real model makes the cost visible, as it would weaken isolation.
- Result reads: keep pages at 20 000 samples, and cache the verified series per run or move to a column format before raising output limits. The < 1 s exploration target holds up to about 360 000 samples on this path (354 ms).
- Memory: the measured application group stays below 0.4 GiB without browser at the 1 M-sample limit, so the current output limit is compatible with a 16 GB machine. Confirm on Pacien's and Divin's machines before setting a cap.
- CI: `tests/test_benchmark_runner.py` runs the reduced `--quick` campaign on every OS and checks behaviour and correctness only. No timing threshold is set, because shared runners vary.

## December 3 browser campaign (#46)

[Report](reports/browser-baseline-2026-12-03.md) and [raw records](reports/browser-baseline-2026-12-03.json), recorded on `raphael-m4-16gb` at commit `c90560d` with no tracked change, Google Chrome 158 headless, viewport 1440 × 900. Workload: [kinematic-demo-v1](workloads/kinematic-demo-v1.json). Reproduce with:

```sh
npm --prefix web ci
npm --prefix web run build
uv run --locked --extra api python scripts/benchmark_browser.py --label raphael-m4-16gb --output benchmarks/reports/browser-baseline-<date>.json
```

Add `--headed` to drive a visible Chrome window, as the protocol prefers for a reference campaign.

**Path measured: the real dashboard.** Playwright clicks the actual buttons and pickers; each duration starts in the page at the user action and stops when the required lines are drawn in the DOM ([stop points](../docs/dashboard.md#browser-stop-points)). Repetitions: 3 warm-ups, then 30 launches of the two cases; after a reload, 30 opens of stored results that must be fetched, the same 30 again from the client cache, and 30 axis changes. Every attempt was correct, with no failure or timeout. A first run at `bc4d1ef` was discarded: a colour bug left the lines in the DOM without a visible stroke, which the stop points did not check yet. Since `c90560d`, a line counts only with a visible stroke.

| Measure | median / p95 / max | Reading |
| :--- | :--- | :--- |
| Click → first readable chart (reference) | 362 / 468 / 495 ms | User-perceived `run_ready_s` for one case. About 0.6 % of the 60 s target. |
| Click → both cases drawn in both charts | 741 / 877 / 958 ms | Two runs in sequence: each pays its worker start-up. |
| Open a stored result, fetched | 32 / 32 / 63 ms | `stored_result_ready_s`, empty client cache. Target < 1 s. |
| Open a stored result, cached | 16 / 17 / 17 ms | Rendering only. |
| Change the curve axis | 14 / 17 / 17 ms | `curve_change_ready_s`, cached path. Target < 1 s. |
| Peak RSS: application group / browser group / same-tick sum | 189 / 1,109 / 1,189 MiB | 50 ms sampling of `vtwin serve` with its workers, and of every process of the dedicated Chrome profile. |

Dispersion stays moderate: standard deviation 36 ms on the first chart and 53 ms on the two-case comparison, with a few launches about 100 ms slower in the raw data; 6 ms or less for opens and axis changes.

### Comparison with the November 12 API baseline

| | API baseline, Nov 12 | Browser campaign, Dec 3 |
| :--- | :--- | :--- |
| Commit and OS | `e5c8ad3`, macOS 27.0 | `c90560d`, macOS 27.2 |
| Client | Python `httpx`, polls status every 10 ms | Dashboard in Chrome, polls status every 100 ms |
| Starts | Before the POST | At the click, in the page |
| Stops | Series decoded in Python | Reference line drawn in the displacement chart |
| Includes rendering | No | Yes: React state, Recharts, layout and paint |
| Median, one case | 306 ms | 362 ms |

The two numbers are close because both are dominated by the worker start-up (≈ 0.3 s). The ~55 ms gap is not a rendering cost: it mixes the coarser 100 ms status polling, the browser fetch and parse, the drawing, and a different commit and OS. Neither series can be subtracted from the other span by span.

### Proposals returned to #39

- The click-to-chart target is met by a wide margin on this machine and workload. The remaining fixed costs are the worker start-up and the 100 ms status polling; both are candidates for #47 once the physical model makes them visible.
- Stored-result and curve-change readiness are far below 1 s at 721 samples. Re-measure them at the output volumes the SCN-001 case will produce before adopting a budget.
- The browser group dominates memory (≈ 1.1 GiB headless, shared pages counted). Measure it with a visible window on Pacien's integrated-graphics profile before proposing a cap.
- Same command on Pacien's machine: `--label pacien-16gb-igpu --headed`; on Divin's: `--label divin-16gb-gtx1050ti --headed`.

## December 18 optimization: worker start-up (#47)

[Before/after report](reports/worker-startup-2026-12-18.md) and [raw attempts](reports/worker-startup-2026-12-18.json), on `raphael-m4-16gb`, Chrome 158 headless. Before: `a0e70a9`; after: `72faf8f` (change in `37894fa`).

**Why this bottleneck.** The December 3 campaign showed the click-to-chart time dominated by the run itself, not by rendering, and the API baseline put about 98 % of a demo run between acceptance and the terminal state while the engine computes in 0.2 ms. A targeted profile of the spawned worker (`python -X importtime`, `cProfile`) located the cost:

| Worker cost, before | ms | Needed by the kinematics worker? |
| :--- | ---: | :--- |
| Import of `vtwin.bootstrap` | ≈ 185 | Partly |
| of which SciPy, through `vtwin.engine.numerics` | ≈ 137 | No: only the analytical ODE check uses it |
| `git rev-parse` for manifest provenance | ≈ 12 | No: the manifest is written at prepare, before the worker |
| Computation, checkpoints and series | ≈ 8 | Yes |

**Change.** SciPy's integrator is imported when it is created, and software provenance is computed when a manifest is written. Two small edits in the composition root and the run service; no change to the numerical model, the contracts or the module boundaries.

**Result, same workload and protocol** (3 + 3 alternating blocks of 10 attempts):

| Measure | Before | After | Change |
| :--- | ---: | ---: | ---: |
| Worker entry import | 187 ms | 48 ms | -74 % |
| Spawned worker, start to exit | 244 ms | 77 ms | -69 % |
| Click → first readable chart | 360 ms (p95 464) | 155 ms (p95 174) | -57 % |
| Click → both cases drawn | 735 ms (p95 841) | 322 ms (p95 430) | -56 % |
| Stored-result open, axis change (controls) | 32 / 15 ms | 32 / 15 ms | unchanged |

The user-visible gain (≈ 205 ms) exceeds the worker gain (≈ 167 ms) because the dashboard polls the run status every 100 ms: a faster worker often finishes one polling tick earlier.

**Guardrails.** 60/60 measured attempts correct in each variant (stroke, dead-centre speed, period, sample count); the full test suite passes; a new test fails if the worker entry point imports SciPy again. Manifests still record software versions and the source commit.

**Trade-offs and decision.** The cost is one deferred import: the first call that creates the SciPy integrator pays its import once, which only `vtwin check-numerics` does. No precision, isolation or complexity is traded. **Decision: keep.**

**Limits.** One machine, headless Chrome, kinematic demo case. The remaining fixed costs are the interpreter start and NumPy import in each worker (≈ 77 ms in all) and the 100 ms status polling, now about half of the click-to-chart time; a persistent worker or a shorter polling interval are the next candidates, to measure on the SCN-001 case before changing anything.

Reproduce the comparison, with `<before>` a worktree of the earlier commit:

```sh
PYTHONPATH=<before>/src uv run --locked --extra api python scripts/profile_worker.py --variant before --output artifacts/profile-before.json
uv run --locked --extra api python scripts/profile_worker.py --variant after --output artifacts/profile-after.json
PYTHONPATH=<before>/src uv run --locked --extra api python scripts/benchmark_browser.py --label <profile> --variant before --warmups 1 --attempts 10 --output artifacts/ab/before-1.json
uv run --locked --extra api python scripts/benchmark_browser.py --label <profile> --variant after --warmups 1 --attempts 10 --output artifacts/ab/after-1.json
uv run --locked --extra api python scripts/compare_variants.py --browser artifacts/ab/*.json --profile artifacts/profile-*.json --output benchmarks/reports/worker-startup-<date>.json
```

Alternate the two browser commands three times.
