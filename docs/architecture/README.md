# V-Twin architecture

**Status:** working V1 baseline for [M1.1 #5](https://github.com/V-Twin-EIP/V-Twin/issues/5), reviewed October 26, 2026 and aligned with the running demonstrator on December 3, 2026. Product constraints are confirmed; implementation choices below are documented engineering baselines to evaluate. [As built in the demonstrator](#as-built-in-the-demonstrator) separates what runs today from the targets still open. The [study review and V1 arbitration](adr/0004-study-review-and-v1-boundary.md) records how Slakkos's studies and Adam's scenarios affect these decisions. The validation protocol in #4 and the workloads/KPIs in #3/#39 remain open.

The first delivery runs a parameterized ring–liner case, records its results, and supports interactive 3D inspection, graphs, and a baseline/variant comparison. A dashboard-only mode provides configuration, execution, graphs, comparison, and export without initializing 3D. The later digital twin reuses the model and run contracts with recorded or acquired observations. Model execution remains usable without the interface.

## Constraints and stack

Our team has experience with C/C++, Python, TypeScript, and React. We chose Next.js (React) with TypeScript for the interface and **Python/NumPy/SciPy for V1, with C++ considered according to measurements**. We use batch calculation followed by result exploration, with local web deployment. V1 uses developer installation and documented launch commands. Windows, macOS, and Linux are target platforms. The [October 24 hardware register](../../benchmarks/README.md#machine-register) records a lowest reported RAM capacity of **16 GB**. Pacien's i5-1135G7/Iris Xe is the integrated-graphics profile; Divin's i5-7300HQ/GTX 1050 Ti is a separate CPU/dedicated-GPU profile. Raphael and Mathieu each have an M4/16 GB MacBook Pro; Adam has an i7-13620H/32 GB/RTX 5060 Laptop GPU. Exact OS/browser versions and measured graphics/performance qualification remain pending.

| Layer | Working V1 choice | Decision |
| :--- | :--- | :--- |
| Interface | Next.js (React), TypeScript, App Router, shadcn/ui; static export served by the local API. **Implemented** (#50/#51). | [ADR 0001](adr/0001-local-application-and-ui-boundary.md). |
| 3D and graphs | Dashboard plots: shadcn chart component on Recharts (SVG) in the demonstrator, replacing the ECharts baseline. 3D: Three.js viewer adapter, not started (#24); optional per client/session. | [ADR 0001](adr/0001-local-application-and-ui-boundary.md). |
| Local API | FastAPI, versioned HTTP/JSON contracts and OpenAPI; polling for batch status. **Implemented**, protected by a session token (#40). | [ADR 0001](adr/0001-local-application-and-ui-boundary.md). |
| Reference numerical engine | Python, NumPy, SciPy; CPU execution, binary64 baseline, model-specific numerical policy. | [ADR 0002](adr/0002-reference-engine-and-numerical-policy.md). |
| Optional native implementation | C++ behind the engine contract if model/library needs or measured costs justify it; pybind11 is a candidate binding. | [ADR 0002](adr/0002-reference-engine-and-numerical-policy.md). |
| Local execution | One coordinator and at most one numerical child process at a time. **Implemented** without a queue: a second submission is refused as busy (#8/#40). | [ADR 0003](adr/0003-local-execution-and-storage.md). |
| Persistence | Target: SQLite catalogue, frozen JSON manifests/configuration, Parquet numerical histories through PyArrow. **Demonstrator:** filesystem workspace with JSON manifests and NumPy `.npz` series behind the same store port. | [ADR 0003](adr/0003-local-execution-and-storage.md). |

The ADRs compare alternatives and link primary documentation. These choices are not benchmark results. The numerical method and physical tolerances depend on the selected equations and #4; live-telemetry transport/storage remain subjects of Slakkos's studies.

## As built in the demonstrator

What runs on `main` in December 2026, from a clean checkout, on Windows, macOS and Linux CI. It is the kinematic sandbox demo; the ring–liner models (#9–#13) and 3D (#24) are not part of it.

```mermaid
flowchart LR
    subgraph Browser["Browser"]
        Dash["Next.js static export<br/>shadcn/ui, Recharts"]
    end
    subgraph Serve["vtwin serve - one coordinator process"]
        API["FastAPI /api/v1<br/>host, origin, session token"]
        Coord["Coordinator<br/>one run at a time"]
    end
    Worker["Spawned worker process<br/>one per run, timeout"]
    Engine["Slider-crank kinematics<br/>behind the engine port"]
    Store[("Filesystem workspace<br/>staging/ and runs/<br/>JSON + .npz + checksums")]
    CLI["vtwin CLI<br/>run, replay, resume, export, backup"]
    Dash <-->|"HTTP on loopback"| API
    API --> Coord
    Coord -->|"run id"| Worker
    Worker --> Engine
    Worker -->|"checkpoints, series"| Store
    Coord -->|"verify, publish, read"| Store
    CLI -->|"same run service, exclusive lock"| Store
```

| Concern | Prototype choice running today | Target still open | Evidence |
| :--- | :--- | :--- | :--- |
| Run lifecycle and replay | Run service shared by CLI and API; frozen case and manifest; checkpoint per revolution; bit-identical replay. | Checkpoint of a state vector for ODE models (#9–#11). | [Runner guide](../runner.md), #8 tests. |
| Execution | One coordinator; a fresh `spawn` worker per run; no queue, busy is refused. | Bounded persisted queue; a persistent worker if start-up cost matters. | [Error policy](errors-logging-security.md), [API baseline](../../benchmarks/reports/runner-api-baseline-2026-11-12.md): the worker start-up is ≈ 98 % of a demo run. |
| Storage | Filesystem catalogue: staging and published directories, JSON records, NumPy `.npz` series, SHA-256 inventory, backup/restore. | SQLite catalogue and Parquet histories (ADR 0003). | #40 backup tests; API ramp: 1.45 s to read 1 M samples through 50 pages. |
| Trust boundary | Loopback, host and origin allow-lists, per-launch token, bounded bodies and pages. | Cancellation endpoint; review when acquisition credentials exist. | #40 tests and policy page. |
| Interface | Next.js static export, two-case comparison, CLI-export import, browser stop points. | 3D viewer, comparison report, persistent selection (#24). | [Dashboard verification](../dashboard.md), browser smoke in CI. |
| Charts | shadcn chart on Recharts (SVG), display reduction above 4,000 points. | ECharts or min/max reduction if large series need it. | [Browser campaign](../../benchmarks/reports/browser-baseline-2026-12-03.md): curve change 14 ms at 721 samples. |

### Choices still to confirm, and what decides them

| Choice | Decided by |
| :--- | :--- |
| Fresh worker per run vs persistent worker | `run_ready_s` on the SCN-001 case (#11) on Pacien's and Divin's profiles: if the worker start-up stays a large share of the 60 s target, measure a persistent worker in #47. |
| Filesystem workspace vs SQLite + Parquet | The SCN-001 output volume and the `stored_result_ready_s` series at that volume: switch when page reads or listing exceed the < 1 s target, keeping the store port unchanged. |
| Recharts vs ECharts | Curve-change and stored-result readiness at SCN-001 volumes with the display reduction; ECharts only if Recharts misses the < 1 s target there. |
| HTTP polling vs streaming | The 100 ms status polling is visible in the browser campaign; keep polling unless a live-progress requirement appears (#31/#42 decide telemetry separately). |
| Python engine vs C++ | `simulation_rate` of the first film-thickness model (#11) against the time left in the 60 s target (ADR 0002). |

## Components and dependencies

| Component | Responsibility | Boundary |
| :--- | :--- | :--- |
| Physical model | Evaluate supported mechanical, thermal, and lubrication quantities for a declared state and operating condition. | No rendering, network, database, or wall-clock dependency. |
| Wear model | Evaluate the selected degradation mechanism using physical outputs, material/calibration parameters, and its applicability conditions. | Keep physical wear estimates distinct from exposure indicators; declare the coupling to the physical model. |
| Numerical integration | Advance the coupled state under a documented numerical policy and report solver diagnostics. | The runner owns advancement; the viewer cannot change solver time or step size. |
| Scenario and replay | Provide operating inputs against simulated time from a controlled scenario or a recorded session. | Validate units, ordering, gaps, and any resampling policy before execution. |
| Run service | Validate a run request, freeze configuration/model versions, coordinate execution through an engine/execution port, and manage run status. | Shared use cases for HTTP and CLI adapters; no dependency on React/Next.js or FastAPI. |
| Result storage | Preserve run metadata, inputs, diagnostics, time series, and reproducible result artifacts. | Expose storage operations through a contract independent of the physical model. |
| Acquisition adapters | Convert future vehicle/file/transport observations into the observation contract. | Hardware/transport choices remain in #30/#31; acquisition does not run inside a numerical step. |
| Presentation | Configure a case, inspect simplified 3D geometry, display graphs, and compare recorded runs. | Render results from a selected run and state; rendering frequency does not determine numerical integration. |

The diagram shows logical dependencies rather than deployed services or existing source files.

```mermaid
classDiagram
    class RunService {
        submit(RunSpec)
        cancel(runId)
        status(runId)
        results(runId)
        compare(baselineId, variantId)
    }
    class ScenarioSource {
        inputAt(simulatedTime)
    }
    class NumericalIntegrator {
        advance(coupledState, inputs, policy)
    }
    class EnginePort {
        <<interface>>
        run(frozenRunSpec, resultSink, cancellation)
    }
    class PythonReferenceEngine
    class PhysicalModel {
        evaluate(state, inputs, parameters)
    }
    class WearModel {
        evaluate(physicalOutputs, wearState, parameters)
    }
    class ResultStore {
        saveManifest(run)
        saveResults(runId, results)
        readResults(runId)
    }
    class AcquisitionAdapter {
        normalize(observations)
    }
    class Presentation {
        configure()
        inspect(runId, stateIndex)
        compare(baselineId, variantId)
    }
    Presentation ..> RunService
    RunService ..> EnginePort
    PythonReferenceEngine ..|> EnginePort
    PythonReferenceEngine ..> ScenarioSource
    PythonReferenceEngine ..> NumericalIntegrator
    RunService ..> ResultStore
    NumericalIntegrator ..> PhysicalModel
    NumericalIntegrator ..> WearModel
    AcquisitionAdapter ..> ScenarioSource : normalized replay input
```

## Simulation flow

```mermaid
flowchart LR
    config["Design configuration and calibration"] --> validate["Validate and freeze run inputs"]
    scenario["Scenario or normalized recorded session"] --> validate
    validate --> runner["Run service"]
    runner --> solver["Numerical integration with physical and wear models"]
    solver --> results["Results and diagnostics"]
    results --> store["Result storage"]
    store --> view["3D inspection and graphs"]
    store --> compare["Baseline and variant comparison"]
    runner --> manifest["Run manifest and status"]
    manifest --> store
```

The first comparison changes the supported lubricant viscosity configuration while keeping geometry and scenario fixed. A comparison checks compatible observable definitions and scenario/model provenance before overlaying curves. It reports the changed inputs rather than assuming two runs differ only in the intended parameter. The stored histories and comparison semantics are shared between dashboard-only and 3D modes.

```mermaid
sequenceDiagram
    actor Engineer
    participant UI as Presentation
    participant API as HTTP adapter
    participant App as Run service and coordinator
    participant Store as Result storage
    participant Solver as Numerical child process
    Engineer->>UI: Load configuration and select scenario
    UI->>API: POST versioned run request
    API->>App: Submit validated DTO
    App->>App: Validate inputs and freeze versions
    alt Invalid request
        App-->>API: Validation errors with field locations
        API-->>UI: Structured error response
    else Accepted request
        App->>Store: Save manifest and queued status
        App-->>API: Persisted run identifier
        API-->>UI: 202 accepted with run identifier
        App->>Solver: Dispatch frozen inputs when worker is free
        Solver-->>App: Results or numerical failure diagnostics
        App->>Store: Persist results and terminal status
        UI->>API: Poll status and request bounded results
        API->>App: Read run status and selected results
        App->>Store: Read status and available results
        Store-->>App: Run record
        App-->>API: Results with units and provenance
        API-->>UI: Versioned result response
        Engineer->>UI: Inspect graphs and optional 3D at selected state
        Engineer->>UI: Duplicate configuration and change supported parameter
        Note over UI,App: Submit the variant through the same execution path
        Engineer->>UI: Compare baseline and completed variant
    end
```

## Local deployment and execution

This is a modular application with a local worker, rather than independently deployed business services. The browser communicates only with the API. The coordinator owns catalogue changes; a worker writes only its assigned staging artifacts and returns bounded diagnostic/artifact references.

```mermaid
flowchart TB
    subgraph PC["User computer - Windows, macOS, or Linux"]
        subgraph Browser["Browser"]
            UI["Next.js React and TypeScript dashboard"]
            Charts["Chart adapter - Recharts today"]
            Viewer["Optional lazy-loaded Three.js viewer"]
            UI --> Charts
            UI --> Viewer
        end
        subgraph Service["One local coordinator process"]
            API["FastAPI HTTP adapter and built UI assets"]
            App["Use cases, bounded queue, run lifecycle"]
            API --> App
        end
        subgraph Worker["At most one numerical child process"]
            Engine["EnginePort implementation - Python NumPy SciPy"]
        end
        Catalog[("SQLite catalogue")]
        Staging["Per-run staging area"]
        Artifacts["Immutable JSON and Parquet artifacts"]
        UI <-->|"HTTP on loopback"| API
        App -->|"Frozen run specification"| Engine
        Engine -->|"Diagnostics and artifact references"| App
        Engine --> Staging
        App --> Catalog
        App -->|"Verify and publish"| Artifacts
        Staging -.->|"Publication coordinated by application"| Artifacts
        App -->|"Bounded result reads"| Artifacts
    end
```

The normal local launch serves the built UI and `/api/v1` from the same loopback origin; Node is a build/development dependency rather than a numerical runtime. The Next.js frontend is a static export served by the local API, with a configurable API origin during development. The [development guide](../development.md) documents the commands. The worker, job lifecycle and persistence below describe the target; [As built in the demonstrator](#as-built-in-the-demonstrator) lists what is implemented today.

Persist a queued run before acknowledging it, then transition through `queued`, `running`, and a terminal `completed`, `failed`, `cancelled`, or `interrupted` state. A cancellation request is an event while work stops; it is not immediate success. Bound queue length, simulation duration, output volume, and result-query sizes. Initial limits are selected and measured in #39 rather than inferred from the 16 GB reference-system capacity.

Our UX target is **at most 60 seconds from submitting a nominal case to usable dashboard results**, on a fixed workload and reference environment. Measure the complete path, including any nominal queue wait, numerical execution, publication, retrieval, and initial graphs; report the component durations as well. Busy-queue and startup scenarios have separate measurements. This is an acceptance target to test in #39, not an established performance result or a forced numerical cutoff.

The coordinator supervises worker exit, timeout, cancellation, staging publication, and startup reconciliation. CLI execution must respect exclusive workspace ownership: use the running coordinator's API or an independently locked workspace. A second CLI process cannot start a competing scheduler against an active workspace. Recovery and backup semantics are defined in ADR 0003.

## Replaceable interfaces

The **HTTP contract** separates the UI from the application/runtime. The **EnginePort contract** separates application orchestration from a particular numerical implementation. Replacing a UI preserves API behavior; replacing the engine also requires numerical/domain equivalence within the evaluation tolerances. Changing both remains possible through their independently versioned adapters.

| Boundary | Proposed operation | Semantics to finalize in #7 |
| :--- | :--- | :--- |
| HTTP | `GET /api/v1/capabilities` | Supported models, schema/API compatibility, and application capabilities. Browser graphics support is detected by the client. |
| HTTP | `POST /api/v1/runs` | Validate and persist a frozen run request, then return an accepted run identifier; reject invalid or over-limit work explicitly. |
| HTTP | `GET /api/v1/runs/{id}` | Status and available progress/diagnostics. Do not fabricate a percentage when the engine cannot provide one. |
| HTTP | `POST /api/v1/runs/{id}/cancel` | Request cancellation; status reports when the worker has actually stopped. |
| HTTP | `GET /api/v1/runs/{id}/manifest` | Immutable inputs, observable definitions, versions, provenance, and evaluated domain. |
| HTTP | `GET /api/v1/runs/{id}/series` | Selected observables and time interval with response limits and any display derivation identified. |
| HTTP | `POST /api/v1/comparisons` | Validate baseline/variant compatibility and record the comparison request and changed inputs. |
| HTTP | Artifact/export retrieval by run and artifact IDs | Return authorized application-owned files without accepting arbitrary host paths. |
| Engine | `run(frozen_spec, result_sink, cancellation)` | Pure numerical use of resolved domain inputs; documented diagnostics, artifact/result contract, and terminal outcome. No HTTP objects or browser state. |
| Frontend | API client and viewer/chart adapters | Map versioned DTOs to presentation state; keep React/Next.js, Three.js, and ECharts-specific objects out of shared model contracts. |

The OpenAPI document will be exported and versioned with the implementation; generate/check frontend DTOs against it. A new UI still needs its own presentation work, while the same configuration, run, and result semantics remain usable. Third-party executable plugins and arbitrary user-supplied model code are outside V1.

## Domain contracts

The contracts below define responsibilities for #5. [Schema implementation #7](https://github.com/V-Twin-EIP/V-Twin/issues/7) supplies concrete fields, formats, examples, and validation tests.

| Contract | Required meaning |
| :--- | :--- |
| Design configuration | Engine/contact geometry, materials, lubricant configuration, initial/boundary conditions, units, and parameter provenance. Immutable for a submitted run. |
| Calibration parameters | Identified calibration dataset/procedure, fitted values, applicability, and model version. Separate from editable design parameters. |
| Engine state | Evolving physical and degradation state at simulated time; initial state and restart state identified separately. |
| Scenario or observations | Time-indexed forcing or observations with units, source, coverage, and quality. Synthetic inputs and measurements retain separate origins. |
| Run specification | References to frozen inputs, model/schema/code versions, numerical policy, initial state, scenario, and a random seed if a stochastic model requires one. |
| Observable | Stable identifier, definition, unit, origin category, sampling coordinate, supported domain, and validity/quality. Uncertainty is recorded when the evaluation method provides it. |
| Run record | Identifier, manifest, lifecycle status, results, diagnostics, and terminal error/cancellation reason. Partial results retain an incomplete status. |

### Time and units

The internal baseline uses SI units: time in seconds, length in metres, temperature in kelvin, pressure in pascals, and angles in radians. Boundary adapters perform explicit conversions for entries or displays such as millimetres, degrees Celsius, bar, degrees, and RPM. Unit definitions, dimensions, and pressure/temperature reference conventions accompany parameter and observable contracts.

Simulated time advances according to the numerical policy. Wall-clock time measures execution cost, and acquisition timestamps identify source observations. These are separate coordinates. The renderer selects a stored state or an explicitly defined interpolation for playback without changing simulation history. Cycle/angle indexing and the mapping to time will be specified with the operating scenario.

The numerical policy records the method, floating-point precision, integration/output steps, convergence criteria, error controls, and failure conditions. Binary64 is the initial numerical baseline. The candidate ODE path and the treatment of possible contact-field/algebraic subproblems are defined in ADR 0002. Per-observable tolerances and the evidence for them come from [validation #4](https://github.com/V-Twin-EIP/V-Twin/issues/4). No precision or speed target is inferred from a rendering frame rate.

## Module structure and versioning

The following is the target source layout. The [foundation module map](../development.md#module-responsibilities) identifies the implemented subset; physical models, storage/acquisition adapters, full contracts, and visualization remain later work. The Python numerical package is usable with its core dependencies alone; HTTP/storage integration dependencies belong to explicit adapters or installation extras.

```text
src/vtwin/
  domain/          # design, calibration, state, observables, run records
  engine/          # physical/wear models, scenarios and numerical policies
  application/     # submit/run/cancel/compare use cases and lifecycle
  ports/           # engine, execution and result-store contracts
  adapters/
    http/          # FastAPI routes and boundary DTO validation
    cli/           # command-line entrypoints
    execution/     # supervised local child process
    storage/       # SQLite catalogue and JSON/Parquet result adapters
    acquisition/   # later file/OBD/transport normalization
  bootstrap/       # explicit composition of implementations and configuration
web/
  src/
    api/           # versioned client and DTO mapping
    features/      # configuration, runs, dashboards and comparisons
    visualization/ # optional viewer and chart adapters
schemas/           # versioned interchange contracts and OpenAPI exports
tests/             # core, contract, adapter and recovery checks
benchmarks/        # fixed workloads and measured environment/results
docs/architecture/ # design and ADRs
```

Domain/engine modules do not import HTTP, persistence, or rendering adapters. Use explicit composition rather than runtime plugin discovery. Changes to a solver/backend/model get distinct implementation identifiers. A run manifest records the source commit, dependency lock references, configuration/scenario/calibration digests, schema/model versions, numerical policy, and relevant environment details. Reproduction across platforms is assessed within declared numerical tolerances rather than promised as identical bytes.

Version the HTTP major path, interchange schemas, observable definitions, and storage migrations explicitly. Incompatible stored data must be rejected with a diagnostic or migrated by a documented operation that preserves the original. #6 selects and pins runtime/dependency versions after checking Windows/macOS/Linux and CPU architectures; no untested minimum platform version is advertised here.

## Errors and trust boundaries

Imported configuration, result files, future observations, and interface requests cross an input-validation boundary. Validate schemas, units, finite numbers, physical parameter ranges, dataset references, and requested run limits before execution. Model code and storage paths are application-controlled rather than executable content supplied by a configuration file. Bind the normal service to loopback and validate allowed hosts/origins. Run and result routes require the per-launch session token, an allowed origin and bounded requests; health, capabilities and the schema stay public metadata. Do not enable wildcard browser origins or expose the data directory as static files. The [error, logging, security and backup policy](errors-logging-security.md) documents the implemented controls and their tests.

Use distinct errors for invalid input, unsupported model conditions, missing evidence or data, numerical failure, storage failure, and cancellation. Correlate diagnostics with a run identifier and retain model-specific details for reproduction. A failed numerical run cannot be displayed as a completed comparison. Detailed implementation is tracked in [#40](https://github.com/V-Twin-EIP/V-Twin/issues/40).

Keep application configuration separate from engine design: data directory, bind address/port, allowed development origins, logging, queue/worker/resource limits, and optional future acquisition credentials. Document these in #41's `.env.example` without secrets or persisted launch tokens. Use a per-user data directory outside Git. UI assets and examples needed at runtime are bundled locally; any optional external service is an explicit capability.

Structured logs carry run IDs, component, severity, and actionable error codes without credentials or launch tokens. #40 implements validation/error/logging controls. ADR 0003 defines publication, interruption reconciliation, and backup/restore across the catalogue and immutable artifacts; #41 implements and exercises it.

## Evidence and remaining decisions

| Decision | Required input or evidence |
| :--- | :--- |
| Numerical formulation, method and tolerances | Selected equations/coupling, validation protocol #4, wear-model study #33, and convergence/accuracy evidence. Binary64 and the candidate ODE adapter are working baselines. |
| Workload, time and memory budgets | Our target: nominal submission-to-usable-results latency at most 60 seconds. Fix scenario/output volume in #3 and measure in #39; verify Pacien's and Divin's reported 16 GB profiles in dashboard-only mode and assess 3D separately. Justify memory/queue limits from those measurements. |
| Cross-platform support | #6/#41: exact OS/browser versions, CPU architectures, dependency installation, launch, persistence, cancellation, and graphics capability checks. |
| Future acquisition and telemetry | #30/#31: real hardware/signals and live transport evidence. No live-vehicle interface is implemented by this design. |
| Future history store | #32/#43: InfluxDB/TimescaleDB comparison for the twin; compare against actual read/write/retention workloads. Local sandbox catalogue/artifacts have the separate ADR 0003 scope. |
| Model evaluation and expert review | #33 informs the wear formulation; #37 challenges architecture choices with external expertise and records changes. |
| Prototype choices of the demonstrator | See [Choices still to confirm](#choices-still-to-confirm-and-what-decides-them): each names the measurement or trial that decides its future. |

Slakkos's four studies are available in PR #49. [ADR 0004](adr/0004-study-review-and-v1-boundary.md) records the accepted V1 boundaries, deferred recommendations and evidence gates, using Adam's SCN-001/CONF-A as the nominal-case identity. #5 stays in progress while #4 and the outstanding POC/benchmark acceptance evidence are open; architecture decisions do not imply completed physical models or measured product performance.
