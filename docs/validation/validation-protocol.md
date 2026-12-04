# V-Twin validation protocol

**Status:** proposed protocol for [issue #4](https://github.com/V-Twin-EIP/V-Twin/issues/4), October 26, 2026. No physical acceptance results are established here. All six scenarios remain planned. Observable contracts, physical tolerances, qualified datasets, and campaign inputs remain to be approved before execution.

## 1. Authority and implementation boundary

This protocol operationalizes the [scenario catalogue](scenarios/scenario-catalog.md), [product scope](../product-scope.md), [reference-engine review](../research/reference-engine-and-design-inputs.md), and [numerical ADR 0002](../architecture/adr/0002-reference-engine-and-numerical-policy.md). The [reference inventory](reference-datasets.md) records evidence availability and the proposed calibration/evaluation split. It does not establish new engine specifications or expand the scenario domain.

The reference context remains the source-specific single-cylinder gasoline Ricardo Hydra with 86 mm bore, 86 mm stroke, and 10.5:1 compression ratio. The studied component is the top compression ring–liner contact; liner sliding wear is the later quantitative degradation target. No physical operating envelope is qualified. Do not borrow missing parameters from another Hydra variant without an explicit applicability assessment.

The following implementation facts constrain every claim in this protocol:

| Code evidence | Implemented capability | Consequence |
|---|---|---|
| [Numerical records](../../src/vtwin/domain/numerics.py) and [integrator port](../../src/vtwin/ports/numerics.py) | Generic ODE policy and binary64 trajectory; scalar relative/absolute tolerances, optional maximum step | No physical quantity names, contact configuration, or full run contract |
| [SciPy adapter](../../src/vtwin/engine/numerics.py) | RK45, DOP853, Radau, BDF; finite/shape/input checks; complete requested output grid or an exception | ODE integration only; no Reynolds/contact-field solver, physical domain checks, event interface, or profile-transition scheduler |
| [Foundation check](../../src/vtwin/application/foundation.py) and [numerical tests](../../tests/test_numerics.py) | Analytical decay/oscillator comparisons and invalid-input/failure checks | Numerical software checks, not contact, thermal, lubrication, or wear validation |
| [HTTP capabilities](../../src/vtwin/adapters/http/app.py) and [startup UI](../../web/src/App.vue) | Foundation metadata; simulation and 3D unavailable; empty model list | No executable catalogue scenario, physical output API, runner, result store, detector, or comparison dashboard |

All contact/lubrication observables and campaign artifacts below are **planned requirements**, not existing API fields, files, or automated reporting features. The current `Trajectory` has time, unnamed states, and derivative-evaluation count only. Reading source/tests establishes their contents, not a successful execution in a particular environment.

## 2. Intended claims and non-claims

Claims must name the model version, observable, configuration, reference, regime, and evaluated domain. Evidence permits progressively narrower or broader statements:

1. **Numerical verification:** the implemented equations and numerical contracts meet declared analytical, convergence, and consistency criteria for the tested problems.
2. **Component indicator evaluation, planned:** supported ring/liner friction and lubrication observables agree with suitable independent evidence in named conditions; controlled viscosity configurations produce a resolved change in a preselected metric. Detecting a difference and demonstrating physical accuracy are separate decisions.
3. **Quantitative liner sliding-wear evaluation, later and planned:** a defined wear quantity agrees with independent observations after separate calibration, only for the evaluated material/contact/operating domain.

For SCN-005, a resolved reduction in film separation may support a relative lubrication-margin statement. Calling the result **insufficient lubrication** additionally requires a sourced, applicable adequacy criterion. For SCN-006, distinguish partial recovery, restoration of adequacy, and restoration of CONF-A. Report friction/energy and represented thermal trade-offs.

Exclude claims of validated whole-engine wear, engine-wide friction torque, global health, damage scores, vehicle lifetime, kilometres remaining, Remaining Useful Life, or a live real-engine twin. Do not infer wear from friction energy or film thickness alone. Do not infer cooling dynamics from an imposed temperature, thermal lag from a quasi-static calculation, or physical accuracy from a rendering, repeatability, solver success, or runtime target. Lubricant ageing/chemistry, contamination, fatigue, manufacturing defects, bearings, and other unmodelled contacts remain outside the catalogue scope.

## 3. Candidate observable contracts

**Every row is planned and unimplemented as a physical output.** Before selecting a row, approve its equation, spatial/contact extent, sign, unit, sampling, aggregation, uncertainty, admissible regime, and reference measurement mapping. A measured ring-pack quantity is not automatically a top-ring quantity.

Let `t` be simulated time in seconds, `A` the defined modeled contact area, `x` a point on that contact, and `W = [t0, t1]` the frozen evaluation window. Use internal SI units: metres, seconds, newtons, pascals, kelvin, and radians. Convert degrees Celsius, crank degrees, RPM, and any literature units explicitly at boundaries. Freeze cycle origin and the time/crank-angle mapping before aligning curves.

| Candidate | Definition to implement and qualify | Unit | Required interpretation |
|---|---|---|---|
| Tangential friction force `F_f(t)` | Resultant tangential force on a named body over `A`; signed positive in the declared sliding axis. Document included fluid/asperity contributions and any magnitude conversion. | N | Contact force, not engine torque; signed cycle averages can cancel |
| Dissipated friction power `P_d(t)` | For a single relative sliding velocity, `-F_f(t) * v_rel(t)` when `F_f` is the resisting force on that relative motion; for spatially varying motion, integrate the corresponding resisting traction work over `A`. | W | Define relative velocity/sign consistently; investigate unphysical negative dissipation rather than clipping it to obtain acceptance |
| Friction energy `E_W` | Integral of `P_d(t)` over the same `W`; identify numerical quadrature and refine it independently of plotting. Mean power, if used, is `E_W / (t1 - t0)`. | J; mean W | Not accumulated damage or wear; compare equal windows/cycle counts |
| Minimum film thickness `h_min(t)` | Spatial minimum of lubricant separation `h(x,t)` over the declared physical contact domain at each time. | m | Freeze treatment of edges, cavitation, dry contact, and unresolved/missing regions; a minimum over saved times is a separate window statistic requiring sampling convergence |
| Film/roughness ratio `lambda(t)` | Candidate convention `h_min(t) / sigma_c`, with `sigma_c = sqrt(Rq_ring^2 + Rq_liner^2)` under the justified composite RMS-roughness assumption. | 1 | Match surface measurement scale/filter/direction and independence assumption; zero/unknown roughness cannot yield a valid ratio. This convention and regime interpretation need approval; no universal adequacy or regime cutoffs adopted |
| Relevant contact/lubricant temperature `T(t)` | A computed temperature at a named location or a documented average from an implemented thermal model. A prescribed temperature is an input. | K internally; °C optionally displayed | A bulk-oil or coolant measurement cannot silently stand for contact temperature |
| Thermal margin, conditional | `T_limit - T(t)` at a defined location, using a sourced applicable limit and selected window aggregation. | K (temperature difference) | Requires a computed thermal state and justified limit; no limit is established |
| Liner wear depth or lost volume, later | Select local accumulated liner recession `w(x,t)` relative to a defined initial surface (m), or material-loss volume over a defined region (m³); freeze which quantity and measurement operator are used. | m or m³, explicitly selected | Requires a wear formulation, coefficients, materials, exposure history, calibration, and independent observations. Depth, volume, mass loss, and ring wear are not interchangeable |

Required supporting quantities include sliding velocity (m/s), contact loading (N or pressure in Pa with a defined area/mapping), temperature (K), dynamic viscosity `mu(T)` (Pa·s), roughness (m), and time/cycle coordinates. These are planned physical inputs, derived quantities, or states according to the selected model; they are not current engine outputs. Record that classification for each series. Converting kinematic viscosity to dynamic viscosity would additionally require matched density and temperature evidence.

For each selected observable, freeze the primary statistic and necessary guardrails: for example, a cycle-resolved curve, a window minimum, cycle energy, repeatability statistic, or transition/recovery metric. Define phase alignment, settling exclusion, weighting/norm, interpolation, missing-data rules, and percent-difference denominator before evaluation. Relative errors near zero require a justified scale or an absolute comparison. Do not choose a favorable statistic, smoothing, or window after inspecting variant results.

## 4. Reference hierarchy and independence

The [source/provenance inventory](reference-datasets.md#source-and-provenance-inventory) identifies existing references without implying that a dataset has been acquired.

| Reference level | Permitted role | Current availability and limit |
|---|---|---|
| Analytical ODE solutions | Verify generic integration against `y = y0 exp(-t)` and `(cos(t), -sin(t))` for the implemented decay and oscillator test equations | Equations/test definitions available in repository; no Hydra physical meaning |
| Model-specific analytical/limiting cases | Planned verification of dimensions, force/work consistency, limiting solutions, and balances where the selected formulation supports them | No contact formulation or selected analytical contact benchmark yet; derive assumptions and freeze expected solutions independently before use |
| Selected 2023 Hydra specification | Source-specific engine context and published basic dimensions | Review cites Table 1; not a matched contact/wear dataset, and lubricant-droplet observations are not liner-wear measurements |
| 2019 Hydra ring-pack film study | Candidate physical comparison for a compatible film observable | Complete machine-readable data availability, matched variant, measurement operator, conditions, and uncertainty unverified |
| 2023 TU Wien ring/liner tribometer record | Candidate component-level wear evidence | Usable observations, conditions, materials, rights, and uncertainty still to be qualified; transfer to a fired engine requires separate justification |
| Synthetic cases and physical expectations | Exercise numerical/integration paths and assess declared directional hypotheses | Must be labelled synthetic or qualitative; cannot substitute for independent quantitative physical observations |

Physical comparisons require the same observable or a justified measurement operator, compatible materials/geometry/lubricant/supply/loading/temperature, and known uncertainty. A literature curve may become usable after lawful acquisition and a documented extraction with digitization uncertainty; a citation alone is insufficient. An unrelated engine or tribometer may support only its own component conditions. Do not silently combine studies into a matched Hydra case. Reproducing another solver is corroboration, not independent experimental validation.

## 5. Calibration and evaluation separation

Adopt the proposed [split procedure](reference-datasets.md#proposed-calibration-and-evaluation-split) before fitting. Currently no acquired physical dataset is assigned to either subset.

Calibration may identify viscosity-law parameters, contact coefficients, or later wear coefficients only from declared calibration records and prior information. Record the objective function, weights, fitted/fixed parameters, bounds, identifiability, residuals, and parameter uncertainty. Separate software-debugging/reference-development cases from physical evaluation.

Hold out complete experimental groups/conditions appropriate to the intended claim. Adjacent cycles, repeated measurements of one specimen, points digitized from one curve, or variants sharing a fit must not be presented as independent evaluation by randomly splitting rows. Record justified dependencies between groups and correlations. Shared, independently specified geometry metadata can be an input to both sets; fitting against held-out output values cannot.

Freeze model, calibration artifact, data transformations, split membership, metric/regime definitions, numerical budgets, and acceptance criteria before accessing held-out outcomes. Evaluation must not tune those choices. If evaluation informs a revision, preserve the original outcome and mark the exposed set as development evidence for that revision; qualify a new untouched evaluation set before making a new independent claim. A corrective configuration chosen using an evaluation result likewise requires independent confirmation. If the available evidence cannot support separation, quantitative physical acceptance remains BLOCKED; a calibration fit is reported as a fit.

## 6. Tolerance and decision methodology

No scenario-specific physical tolerance, numerical-error budget, regime boundary, adequacy limit, or minimum detectable improvement has been established. **TBD is a blocker, never an implicit zero or an arbitrary percentage.** Existing analytical test constants must not be copied into physical acceptance.

For each observable/statistic and regime, create a reviewed criterion record containing:

- Scenario/configuration IDs, model/observable versions, physical domain, named regime and the evidence for its classification.
- Independent reference and measurement mapping; unit, comparison norm/statistic, window, phase alignment, and coverage requirements.
- Maximum acceptable discrepancy `T`, its engineering/physical rationale and source, plus a separately justified numerical-error budget. Do not enlarge `T` merely to accommodate observed errors or uncertain data.
- Uncertainty sources, propagation method, correlations, interval/coverage convention, and treatment of reference/model bias or discrepancy.
- For comparisons, expected direction, minimum relevant change `D`, adequacy limit if any, and other-observable non-regression criteria; treatment of equality and missing data.
- Approval/revision identity, date, and evidence that the record was frozen before evaluation.

Regimes are defined by supported physics and evidence, not by choosing favorable output ranges. The following are planned partitions, not qualified operating regions:

| Regime/condition | Particular tolerance work required |
|---|---|
| Steady cyclic case, including SCN-001 | Separate pointwise/phase-resolved errors from cycle integral, extrema, and cycle-to-cycle variation; justify settling and periodicity criteria |
| Higher contact loading at fixed speed, SCN-002 | Establish matching loading/pressure history and the applicable lubrication regime; independently justify expected changes for each metric |
| Transition/recovery, SCN-003 | Define amplitude/timing metrics, finite ramps, phase/time uncertainty, and sampling error; do not apply steady-state criteria to a transient without justification |
| Full-film, mixed, or boundary behavior, if represented | Establish classification, roughness/contact assumptions, and reference coverage; justify thresholds separately for each supported regime. A full-film-only model cannot pass a mixed/boundary case |
| Thermal/cooling coupling, SCN-004 | Separate temperature, heat-balance, heat-removal, and coupling uncertainties; require a sourced thermal limit for a margin claim |
| Viscosity variants, SCN-005/006 | Establish film-separation resolution and a change threshold under matched conditions; preserve friction/energy guardrails and account for shared-input covariance |
| Wear, later | Specify measurement resolution, exposure duration, initial surface, material dependence, and depth/volume mapping; do not transfer indicator tolerances to wear |

Unknown regime or missing reference coverage blocks acceptance in that regime. A single aggregate score cannot hide failed required metrics or unsupported domain coverage.

### Physical agreement and comparative effects

A proposed conservative rule, to be approved in each criterion record, is to compare an uncertainty interval with an independently justified tolerance. Let `e = m_model - m_reference` for a scalar metric, and `U_e` be its justified uncertainty half-width under the declared coverage convention. For acceptance band `[-T, T]`:

- PASS this criterion if `abs(e) + U_e <= T`.
- FAIL it if `abs(e) - U_e > T`.
- Otherwise the comparison is INCONCLUSIVE because uncertainty straddles the boundary.

For asymmetric intervals or curve norms, use the analogous fully-inside/fully-outside/overlap rule for the declared acceptable set. Define joint curve/multiple-metric coverage where required; do not treat correlated samples as independent repetitions.

For a configuration comparison, orient the signed change `d` so that positive means the predeclared expected effect: degradation for SCN-005, improvement for SCN-006. With uncertainty half-width `U_d` and minimum required change `D`, a proposed rule is PASS if `d - U_d > D`, FAIL if `d + U_d <= D`, otherwise INCONCLUSIVE. Freeze this strict boundary convention or a justified alternative before use. This distinguishes a resolved absent/opposite/insufficient effect from an unresolved one. A significant difference alone does not establish physical validity or an adequacy limit. SCN-006 also requires its guardrails and any claimed adequacy restoration to pass.

`U_e`/`U_d` must include the relevant reference, input/parameter, processing, and numerical contributions without double-counting. Use justified propagation, sensitivity bounds, or uncertainty ensembles as appropriate; combine by root-sum-square only when distribution and dependence assumptions warrant it. Keep unresolved structural/model inadequacy visible rather than inventing a statistical distribution for it. If a defensible interval or acceptance tolerance cannot be established, the acceptance decision is BLOCKED, not PASS. Wide but quantified uncertainty may instead yield INCONCLUSIVE.

## 7. Uncertainty inventory

Maintain this inventory per campaign and observable. Values and distributions are currently unresolved unless supplied by a qualified source; unknown is not zero.

| Source | Required evidence/treatment |
|---|---|
| Reference observations | Instrument calibration/resolution, repeatability, specimen/run variation, bias, uncertainty convention, and correlations; unavailable metadata limits quantitative use |
| Geometry/contact/material | Matched ring profile/area, liner dimensions, elastic properties/hardness where used, roughness definition and spatial variability; document assumed versus measured values |
| Loading/motion | Speed and pressure/load histories, connecting-rod/kinematic assumptions, load-to-contact mapping, time/phase synchronization, and uncertainty |
| Lubrication/boundaries | Viscosity–temperature fit and valid range, temperature location, lubricant identity, supply/starvation/cavitation assumptions, density if required; preserve dependencies |
| Thermal/cooling, when implemented | Heat source/removal, thermal properties, initial/boundary states, contact versus bulk temperatures, and coupling approximations |
| Calibration | Fit residuals, parameter covariance/identifiability, limited regime coverage, shared-data dependencies, and selection bias |
| Data processing | Unit conversion, digitization, alignment, filtering, interpolation, missing data, spatial/temporal measurement averaging, and aggregation |
| Numerics | Integration and field discretization, nonlinear/linear residuals, coupling iteration, quadrature, output sampling/extrema, binary64 effects, and backend/platform variation |
| Model form/transfer | Omitted asperity/elastic/thermal/transient/wear physics as applicable; tribometer-to-engine and variant transfer; document limits and sensitivity rather than assuming a known error distribution |
| Exposure/wear, later | Initial surface, running-in/history, observation resolution, wear-law assumptions and coefficient transfer; no extrapolation to lifetime from an unqualified short test |

Separate epistemic gaps from measured variability; identify dominant sensitivities and what additional evidence could reduce uncertainty. Retain paired-input covariance when assessing CONF-A/B/C differences. An uncertainty analysis cannot qualify omitted physics outside the model domain.

## 8. Numerical verification

### Existing foundation

The [CLI](../../src/vtwin/adapters/cli.py) command `uv run --locked --extra api vtwin check-numerics` evaluates `y' = -y`, `y(0) = 1` against `exp(-t)` on 51 saved times from 0 to 5, without an engine-state mapping. It requests relative tolerance `1e-9`, scalar absolute tolerance `1e-12`, and checks maximum absolute error against `1e-7`. These are existing analytical smoke-check settings, not proposed physical tolerances or dimensional engine parameters.

[Numerical tests](../../tests/test_numerics.py) define decay comparisons for all four supported methods, a coupled oscillator with known sine/cosine solution, binary64/output-grid checks, input preservation, invalid states/policies/grids/derivatives, and a singular problem that must not publish a successful partial trajectory. The adapter returns saved times, states, and derivative-evaluation count; it does not expose accepted internal steps or a full diagnostic history. Record actual test execution evidence separately; this document reports no new test outcome.

### Required work for a physical model, planned

1. Verify equations, dimensional consistency, sign conventions, boundary conversions, contact-force/work relations, and model-appropriate balances against independent derivations/limiting cases. State when a conservation check is inapplicable to imposed boundaries or omitted physics.
2. For ODEs, freeze method, scalar tolerances currently supported, maximum step, initial state, and output grid. ADR 0002 calls for per-state absolute tolerances, events, and explicit transition handling; these are not available through the present policy/port. Add the required support in future implementation or justify an appropriate scaling/simplification before executing a dependent scenario.
3. Refine integration tolerances and maximum step independently of saved-output spacing. Demonstrate convergence of every acceptance metric, especially film minima, cycle integrals, and transient timing, against its approved numerical budget. A dense saved grid alone does not constrain internal steps.
4. For a selected contact-field formulation, independently refine spatial mesh, boundary extent, linear/nonlinear residuals, and coupling iterations. Document observed convergence and any contact/cavitation treatment. No such formulation or numerical budget exists yet; do not assume `solve_ivp` solves every lubrication equation.
5. Schedule finite ramps/changes explicitly and verify behavior at interval boundaries. No profile scheduler is currently implemented. Refine energy quadrature and curve alignment/output processing as well as solver controls.
6. Check finite values, expected shapes/units, physical admissibility under the selected formulation, complete required output, and terminal status. Retain failed attempts/diagnostics. A solver exception or incomplete trajectory cannot become physical success.
7. Repeat frozen cases to establish numerical reproducibility; record runtime/library/BLAS/thread/platform settings and variation. Compare any changed backend/precision/model implementation under the same accuracy criteria. Bitwise identity across platforms is not presumed.

Do not equate local solver error tolerances with observable error or physical discrepancy. Runtime optimization must preserve the approved accuracy criteria. The [nominal workload](../../benchmarks/workloads/sandbox-nominal-v1.json) is `awaiting_reference_case` and not executable; performance targets and the [performance protocol](../performance.md) remain separate from physical acceptance.

## 9. Scenario execution procedure

This is a planned manual/reproducible procedure for a future runner, not a currently available scenario command.

1. **Register the claim.** Select catalogue scenario/configuration versions, gate, primary observable, guardrails, and supported physical regime/domain. Inventory blockers first; do not label a case executed when model or data requirements are missing.
2. **Qualify evidence and split.** Check provenance, lawful access, compatible measurement mapping, uncertainty, and calibration/evaluation membership. Complete calibration without using held-out outcomes.
3. **Freeze the campaign.** Approve the full input profiles, matched geometry/material/roughness, viscosity laws, supply and thermal assumptions, initial state, duration/settling/evaluation windows, operating limits, numerical policy, output grid, metric definitions, tolerances, uncertainty method, and criterion versions. Label every synthetic assumption. No RPM/load/temperature bounds are supplied by this protocol.
4. **Verify readiness.** Run appropriate numerical/reference/contract checks and resolution studies. Confirm all required outputs are implemented and valid in the selected regime. Missing thermal coupling blocks SCN-004; missing wear support blocks quantitative wear acceptance.
5. **Execute and retain all attempts.** Preserve CONF-A and the required variants with identical initial conditions/forcing except the declared configuration difference. Preserve profile differences explicitly for load comparisons. Capture complete raw data, diagnostics, environment, timings, and terminal outcomes; repeat according to the frozen reproducibility plan.
6. **Evaluate without retuning.** Compute predeclared metrics from authoritative numerical data, compare with references and paired variants using the uncertainty rules, and retain quantitative tables and plots. Viewer sampling is not the authoritative result. Identify out-of-domain/missing/invalid segments; do not silently omit them.
7. **Review and publish the evidence record.** Assign criterion, scenario, and gate outcomes with reasons and limitations. Keep physical agreement separate from comparative detection and software performance. Any revision creates a new campaign/criterion version and preserves the original attempt/outcome.

| Catalogue case | Required comparison and particular acceptance evidence |
|---|---|
| [SCN-001](scenarios/scenario-catalog.md#5-scn-001--nominal-operation) | CONF-A at frozen nominal point; bounded cycle behavior, predeclared settling/periodicity and nominal indicator criteria; prescribed temperature is not thermal stability |
| [SCN-002](scenarios/scenario-catalog.md#6-scn-002--sustained-high-load) | CONF-A high contact loading versus SCN-001 at the same speed and other boundaries; regime-supported response criteria, without a universal friction-increase assumption |
| [SCN-003](scenarios/scenario-catalog.md#7-scn-003--transient-load) | CONF-A moderate → high → moderate with finite documented ramps, holds, and recovery; resolved transition metrics and only the state dynamics represented |
| [SCN-004](scenarios/scenario-catalog.md#8-scn-004--cooling-degradation) | CONF-A versus CONF-D with one represented heat-removal parameter reduced; computed temperature/thermal-margin response and heat quantities; imposed higher oil temperature is a separate sensitivity study |
| [SCN-005](scenarios/scenario-catalog.md#9-scn-005--friction--lubrication-weakness) | CONF-A versus CONF-B with viscosity behavior alone changed; frozen film-separation metric and supported adverse direction, with an adequacy limit needed for an insufficiency claim |
| [SCN-006](scenarios/scenario-catalog.md#10-scn-006--corrective-configuration) | CONF-B versus CONF-C, anchored to CONF-A and reusing SCN-005 metric/profile/window; resolved improvement plus guardrails; if CONF-C equals CONF-A, check baseline reproducibility and call it restoration |

All six currently lack executable physical models and frozen inputs. They remain **planned/BLOCKED for acceptance**, not executed failures. The catalogue requires nominal/load/transient cases and weakness/correction evidence for demonstrator completion; omitting the blocked cooling case must be reported as a partial demonstration.

## 10. Outcome rules and validation gates

These are proposed reporting semantics, not implemented detector states or application run statuses. Every outcome names its criterion/gate and evidence scope.

| Outcome | Conditions |
|---|---|
| PASS | All prerequisites, required outputs, domain/reference coverage, numerical budgets, and frozen acceptance criteria are satisfied with sufficient uncertainty resolution; all mandatory guardrails pass |
| FAIL | An eligible completed test resolves a violation of a frozen criterion, including a resolved absent/opposite/insufficient required comparative effect; an attempted numerical verification can also fail its own solver/completeness criterion |
| INCONCLUSIVE | An eligible comparison has usable evidence and defined criteria but quantified uncertainty straddles a decision boundary or cannot resolve the required effect; not permission to select a new metric |
| BLOCKED | Required implementation, matched inputs, supported regime, independent evaluation data, provenance/rights, uncertainty treatment, tolerance, or other prerequisite is missing. An out-of-domain physical claim is blocked |

A numerical execution failure is FAIL for its execution/verification criterion and prevents downstream physical evaluation; do not present it as measured physical disagreement. Cancellation/infrastructure loss must be retained as an incomplete attempt, with acceptance BLOCKED until a valid run exists. Record all criterion outcomes. For a scenario/gate roll-up, report FAIL if a required criterion has a resolved failure; otherwise BLOCKED if a required prerequisite/criterion is missing; otherwise INCONCLUSIVE if a required criterion is unresolved; PASS only when all required criteria pass. Retain all subsidiary blockers and outcomes even when the primary status is FAIL. A failure on an eligible tested criterion does not imply that blocked criteria were evaluated. Missing required metrics are never optional after evaluation starts; do not average outcomes or silently exclude cases.

**V0/V1/V2 below are proposed validation gates for #4, not product release numbers or declarations of achievement.** Each gate is versioned and applies to a named model/domain/claim; it requires the earlier relevant gate evidence.

| Gate | Required evidence to pass | Permitted claim after passing | Present status |
|---|---|---|---|
| V0 — numerical and contract verification | Executed analytical/error-path checks for the used integrator; model-equation/units/balance checks and resolution studies for implemented submodels; complete finite outputs and reproducible evidence manifest | Numerical implementation meets its declared verification criteria on those cases | Foundation checks exist; no campaign/gate result asserted. Physical-model verification is blocked by absent models |
| V1 — contact/lubrication indicators and scenario comparisons | V0; qualified independent friction/film evidence for the claimed observables/regimes; frozen calibration/evaluation separation, domain, tolerances, uncertainty; full catalogue SCN-001–006 criteria and trade-offs, including thermal implementation/evidence for SCN-004. A campaign without SCN-004 is partial and cannot receive a full V1 PASS | Evaluated component indicators and resolved controlled comparisons only within demonstrated coverage; only qualified observables may be claimed | BLOCKED: models, matched inputs, qualified data and criteria missing; all six scenarios planned |
| V2 — quantitative liner sliding wear | Relevant V1 evidence; implemented/justified wear law and quantity, matched material/exposure inputs, identifiable calibration, independent held-out wear observations, wear-specific uncertainty/tolerances and domain coverage | Quantitative component wear accuracy bounded by that evidence/domain | BLOCKED: wear model, calibration and independent observations unavailable/unqualified |

Partial observable/regime evidence is reported by name; it is not a blanket gate pass. V1 does not validate wear, and V2 does not validate whole-engine reliability or lifetime. Record SCN-004 separately so a partial V1 campaign cannot be described as full catalogue completion. Team approval must freeze the precise gate coverage before the first campaign.

## 11. Evidence and traceability requirements

The following is a **planned evidence contract**; paths/formats/storage schemas remain #7/runner work. Preserve at minimum:

- Campaign/run/attempt ID; issue, scenario and CONF-A/B/C/D identifiers and versions; gate and intended claim; model implementation commit plus dirty/untracked input snapshot or hashes sufficient to reproduce it; equations/assumptions and criterion versions.
- Full frozen inputs, initial states, operating profiles and windows, explicit units/conversions, synthetic assumptions, domain/regime coverage, viscosity curves, and exact configuration differences. Retain source and calibration artifact IDs/checksums with uncertainty and applicability.
- Source acquisition/provenance and processing chain; original data versus derived/extracted data; split membership/groups; calibration objective/parameters/covariance; evidence that evaluation and criteria were frozen before outcome inspection.
- Python/NumPy/SciPy and any backend versions, lockfile/config hashes, OS/hardware/BLAS/thread settings, numerical precision/method/tolerances/maximum step, saved grid, discretization/coupling settings where relevant, and refinement/reproducibility evidence.
- Authoritative raw time/phase series and metadata for names, definitions, units, input/output classification, location and quality/missingness; diagnostics, logs, exceptions and terminal outcome. Record which diagnostics are actually exposed; current adapter supplies derivative-evaluation count, not an internal-step trace.
- Reproducible analysis/measurement mapping, metric table (reference/model/baseline/variant, absolute and justified relative differences, uncertainty, thresholds and outcome), plots derived from retained data, guardrail outcomes, and all failed/incomplete attempts.
- Reviewer/approval identity and date, unresolved decisions, limitations, final criterion/scenario/gate decisions, and the exact permitted claim. Exported/viewer results must identify the same run and any display reduction or visual exaggeration.

The traceability chain is **claim → gate → scenario/configuration → observable/criterion → model and source/calibration/evaluation artifacts → run/attempt → raw results → analysis → decision**. Missing links block acceptance of the affected claim. Preserve hashes and stable access locations; keep acquired private data and large results out of Git as required by [CONTRIBUTING](../../CONTRIBUTING.md). Publish only data/artifacts with established reuse rights. Existing runtime/storage plans do not imply these artifacts are implemented today.

## 12. Model limitations and decisions requiring team input

The reference geometry does not determine loading, ring shape, roughness, material pair, lubricant behavior, or temperature. No qualified operating envelope, physical output, cooling response, lubrication weakness, corrective improvement, or quantitative liner-wear accuracy is established. Generic ODE checks cannot close these gaps. Transfer between engine variants, ring-pack and top-ring measurements, or tribometer and engine conditions requires a documented argument and potentially new evidence. Unmodelled phenomena and extrapolation outside evaluated conditions remain excluded.

The team must resolve the following before the affected campaign/gate can pass:

| Decision needed | Existing work/dependency | Acceptance consequence while unresolved |
|---|---|---|
| Select contact/lubrication formulation, represented regimes, boundary/cavitation/supply assumptions, and required numerical methods | #13/#33, reviewed with #4 | Physical outputs and V0 model verification blocked |
| Assemble a matched top-ring/liner geometry/material/roughness/kinematic/load dataset for the chosen source-specific case | #3/#4/#7; reference review | Scenario inputs and physical domain blocked |
| Freeze speed/load/temperature/duration bounds, phase/profile/ramp definitions, initial/settling windows, and CONF-A/B/C viscosity laws; determine whether CONF-C restores CONF-A | #3/#4 | All scenario comparisons blocked |
| Select primary film/friction metrics, exact contracts, adequacy/regime criteria, correction guardrails and uncertainty-aware decision rules | #4 with #13/#33 | No physical or comparative acceptance thresholds |
| Acquire/qualify the cited film and tribometer evidence, establish rights, measurement mapping, uncertainties and applicability; identify any additional independent observations actually needed | #4; [inventory](reference-datasets.md); expert work #36/#37 | Quantitative V1/V2 evidence unavailable |
| Approve grouped calibration/evaluation assignments and identify parameters that can be calibrated separately from evaluation | #4/#33 | No independent physical accuracy claim |
| Adopt per-observable/per-regime discrepancy tolerances, numerical budgets, effect thresholds, uncertainty coverage/propagation and refinement/repetition plans with a sourced rationale | #4 with #3/#33 | Acceptance BLOCKED rather than an invented numeric pass |
| Decide thermal/cooling formulation and heat-removal parameter for CONF-D, or explicitly declare the demonstrator partial with SCN-004 blocked | #3/#13/#33/#4 | Cooling scenario cannot pass |
| Select wear quantity/law, material-specific calibration and independent evaluation observations, exposure range and transfer limits | #13/#33/#4; expert input | V2 and any wear/lifetime claim blocked |
| Approve V0/V1/V2 coverage and reporting ownership/review, campaign evidence contract, future run/output schemas and missing/invalid-data handling | #4/#7 and execution work | Protocol/gate adoption and campaign reproduction incomplete |

These decisions specify the remaining work; this protocol does not assert that datasets, thresholds, models, or acceptance results already exist.
