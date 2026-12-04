# V-Twin reference sources and datasets

**Status:** provenance inventory and proposed split for [issue #4](https://github.com/V-Twin-EIP/V-Twin/issues/4), October 26, 2026. No qualified independent physical dataset, calibration/evaluation assignment, measurement campaign, or acceptance result is established by this inventory.

Use with the [scenario catalogue](scenarios/scenario-catalog.md), [validation protocol](validation-protocol.md), [product scope](../product-scope.md), [reference-engine review](../research/reference-engine-and-design-inputs.md), and [numerical ADR](../architecture/adr/0002-reference-engine-and-numerical-policy.md). This inventory carries forward the review's source descriptions; it does not report fresh acquisition, link/access verification, or independent inspection of the external studies. Publication availability, raw-data availability, reuse permission, and validation suitability are separate statuses.

## Availability vocabulary

- **Repository reference available:** the cited local equation/code/document exists; this does not mean its tests were executed or that it contains measurements.
- **Source identified; data unverified:** the existing review identifies a publication/record, but a complete usable dataset, uncertainty metadata, and reuse rights are not established.
- **Specification context only:** supports a named configuration or design context, not a measured validation target.
- **Planned, not assembled:** needed inputs, synthetic fixtures, or observations have not been assembled/qualified here; no file or dataset is implied.
- **Not available to the team under the current scope:** no accessible physical engine/vehicle or acquired engine/wear measurements is established. This does not assert that no such evidence exists elsewhere.
- **Qualified:** reserved for an acquired, versioned, lawful, observable-matched source with sufficient conditions/uncertainty and an approved role. **No physical dataset below currently has this status.**

Identifiers below label inventory entries, not invented dataset releases, artifacts, or schema fields.

## Source and provenance inventory

| Inventory ID and source | Existing evidence and candidate role | Availability/provenance gaps | Scenario applicability and restrictions |
|---|---|---|---|
| REF-ODE — [foundation check](../../src/vtwin/application/foundation.py), [numerical tests](../../tests/test_numerics.py), [adapter](../../src/vtwin/engine/numerics.py) | Exact decay and sine/cosine solutions for the defined generic ODEs; numerical verification only | Repository equations/test definitions available. Source revision and execution environment/results must be retained per use; not experimental measurements | Supports integrator part of V0 for every future scenario; executes none of SCN-001–006 and validates no physical ring/liner output |
| REF-HYDRA-SPEC — Dyson, Priest and Lee, 2023, [publication linked in the review, Table 1](https://d-nb.info/1312319852/34) | Selected gasoline Hydra variant: single cylinder, 86 × 86 mm, compression ratio 10.5:1. Review describes a lubricant-droplet experiment | Specification context only. No locally acquired, matched ring/contact/load/viscosity/wear dataset established; reuse rights and any extractable observations require checking | Context for CONF-A/B/C/D and all catalogue cases. Droplet observations are not liner-wear or minimum-film measurements. No idle/max-speed/redline inferred |
| REF-HYDRA-FILM — [2019 ring-pack lubricant-film study linked in the review](https://www.sciencedirect.com/science/article/pii/S0301679X1830330X) | Review identifies experimental film-thickness measurements under different lubricant conditions; candidate lubrication reference | Source identified; complete machine-readable data unverified. Exact variant/contact, measured quantity/location, lubricant/operating histories, raw versus plotted data, uncertainty, lawful access and reuse still require qualification | Potential film-observable evidence for SCN-001/002/005/006 only where conditions match. SCN-003 needs actual time-resolved transition coverage. Not assumed to cover SCN-004, top-ring minima, friction or wear |
| REF-TRIBO-WEAR — [TU Wien ring/liner tribometer record, 2023, linked in the review](https://repositum.tuwien.at/handle/20.500.12708/193542) | Review reports wear measurements with varied load, temperature, and sliding frequency; candidate component wear calibration/evaluation source | Source identified; usable acquired observations, format, specimen/material/contact details, lubricant, exposure, measurement uncertainty and reuse rights unverified | Candidate later V2 component benchmark. Engine/scenario equivalence is unestablished; cannot directly validate the Hydra or label SCN-001–006 physically passed. Do not infer friction data from the wear description |
| REF-CONTACT-ANALYTICAL — model-specific analytical/limiting references still to select or derive | Planned contact/lubrication verification once the formulation is chosen | Planned, not selected/assembled. Need equations, assumptions, independently obtained expected result and applicable boundaries; no additional publication is asserted | Planned model-specific V0 evidence; no calibration/evaluation observations |
| INPUT-MATCHED — matched engine/contact/lubricant parameter package described in the review and catalogue | Required geometry, motion/loading, material/roughness, viscosity–temperature law, temperatures/supply and initial/boundary conditions | Planned, not assembled. Basic engine dimensions alone are available as documented context; all other values must be sourced or explicitly assumed, with units/applicability/uncertainty | Required for all scenarios. CONF-A/B/C/D are intended configurations, not existing runnable files; no physical envelope qualified |
| CASE-SYNTHETIC — catalogue profiles/configuration differences and future fixtures | Planned nominal/load/ramp profiles and controlled viscosity/heat-removal changes; debugging and comparative-hypothesis cases | Planned, not executable/assembled. Numeric levels, durations, domains, expected metric criteria and uncertainties remain TBD. Any future synthetic series must be labelled | SCN-001–006 definitions specify intended comparisons, not measurements or results. Synthetic model outputs cannot serve as independent physical truth |
| OBS-ENGINE — physical engine/vehicle observations | Would support matched physical evaluation if acquired in later work | Not available to the team under current scope; no accessible engine/vehicle or acquired engine/wear measurements established | No real-engine validation or live twin claim; no acquisition campaign or date committed |
| WORKLOAD-NOMINAL — [sandbox-nominal-v1 workload](../../benchmarks/workloads/sandbox-nominal-v1.json) | Software performance workload definition with `awaiting_reference_case`, `ready_for_execution: false`, and unfilled physical/correctness inputs | Repository definition available; not a numerical result, measured dataset, frozen physical configuration, or performance baseline | Must later align with SCN-001 and #4 accuracy criteria; no physical calibration/evaluation role |

### Reviewed alternatives and excluded evidence roles

The [reference review](../research/reference-engine-and-design-inputs.md#candidate-comparison) also identifies [Honda GX160 manufacturer specifications](https://www.honda-engines.eu/files/files/technical-sheet-gx160.pdf) and [University of Michigan TCC-III geometry/flow/flame resources](https://volker-sick.engin.umich.edu/home/downloads). They are contextual alternatives, not selected Hydra ring/liner calibration or evaluation data. This review established no matched wear benchmark from them. Do not transplant their dimensions, operating limits, or measured observables into the selected case.

The review's [inline-four CAD example](https://github.com/safwanikbal/Inline-4-Internal-Combustion-Engine-Solidworks) is a geometry-availability example; its engineering suitability and redistribution permission were not qualified. Neither CAD detail nor illustrative 3D is a physical reference measurement. No external CAD/dataset is copied into the repository by this inventory.

## Qualification and provenance record

Before promoting a candidate source into usable evidence, record:

1. **Identity/access:** exact citation and source version, DOI or stable source URL where actually provided, repository/accession and record/file identifiers where they exist, acquisition date/person, original filename/format, checksum, storage location, access restrictions, license/permission and redistribution conditions. Do not invent missing identifiers. Preserve the original artifact unchanged where access permits.
2. **Physical identity:** engine variant or tribometer, specimen/contact/material pair, dimensions, surface finish/roughness measurement method, lubricant identity, viscosity/density evidence as needed, supply/boundaries, loading/motion/temperature, initial condition and exposure duration/cycles. Mark every missing/assumed value.
3. **Observation contract:** what was measured, where/how, units, resolution, spatial/time averaging, sample count/spacing, instrument calibration, uncertainty/bias/repeatability and dependencies. Distinguish top-ring versus ring-pack quantities and contact versus bulk temperature.
4. **Processing lineage:** raw versus author-processed versus digitized data; page/table/figure and curve identity for extracts; conversion/alignment/interpolation/filtering/exclusion scripts and versions; digitization uncertainty, manual choices and links/checksums from each derivative to its original.
5. **Applicability:** mapping to a [candidate observable](validation-protocol.md#3-candidate-observable-contracts), model/regime/domain and scenario, measurement operator, justified transfer assumptions and excluded uses. Missing critical conditions can restrict a source to qualitative context rather than quantitative acceptance.
6. **Role and review:** fixed input, calibration, development/verification, or held-out evaluation; experimental grouping and split membership; reviewer/date and qualification outcome. Record rejected/unusable sources with reasons. Publication figures alone do not establish a qualified dataset.

Availability is per artifact and intended use. Access to a paper does not establish access to raw data, a download URL does not establish a reuse license, and a fit to a figure is not independent evaluation. Do not report unavailable uncertainty as zero. Do not reconstruct undocumented operating histories and call them measured.

## Proposed calibration and evaluation split

This is an allocation method, **not an existing split**. No sample counts, split percentages, named experimental runs, or accepted coverage are asserted. The team must inspect qualified records before deciding what separation they can support.

| Evidence class | Proposed role | Current assignment |
|---|---|---|
| REF-ODE and future qualified analytical/limiting cases | Verification/development, outside physical calibration/evaluation | Repository analytical cases identified; no physical split applies |
| REF-HYDRA-SPEC and independently specified matched geometry/condition metadata | Fixed documented context/inputs; no fit to held-out target outcomes | Basic geometry context selected; matched package incomplete |
| Qualified film observations, if acquired | Potential calibration of selected lubrication parameters and **separate grouped** evaluation of compatible film metrics, only if enough independent records exist | None assigned; availability/compatibility/independence unresolved |
| Qualified tribometer wear observations, if acquired | Potential calibration of a chosen wear law and **separate grouped** component wear evaluation within those materials/conditions | None assigned; no Hydra-transfer claim authorized |
| CASE-SYNTHETIC and future software fixtures | Development, numerical checks, controlled comparative demonstrations; explicitly synthetic | Cases planned only; no independent physical evaluation role |
| New matched independent physical observations, if needed | Hold-out evaluation for uncovered observables/regimes after actual acquisition/qualification | Not available; no acquisition commitment implied |

The proposed procedure is:

1. Inventory usable physical records and the independence unit: experimental run, specimen/liner, lubricant batch/configuration, condition group, engine variant and study as appropriate. Preserve repeated/adjacent-cycle/curve dependencies. Record whether different publications reuse an experiment.
2. Define claim and coverage first: intended observable, material/contact, lubrication regime, steady/transient/thermal conditions and exposure domain. Establish which calibration parameters can be identified by the available observations. No wear coefficient can be calibrated from geometry or film data alone without an independently justified model/evidence basis.
3. Assign complete groups to calibration and held-out evaluation before fitting. A within-domain holdout can test interpolation at independent compatible conditions; genuinely different materials/variants/regimes test transfer only if separately justified. Neither silently expands the supported domain.
4. Keep points from the same curve, cycles from the same run, repeated measurements of one specimen, and closely dependent variants together unless a defensible dependence treatment supports another design. Random row splits would overstate independence. Sharing documented fixed input metadata is permitted; using held-out target outputs for parameter/model/threshold selection is not.
5. Freeze a split manifest with actual source/file checksums, record/group membership, role, rationale, dependencies, excluded records, coverage and reviewer/date. Freeze analysis, model/calibration version, tolerances and uncertainty procedure before revealing held-out outcomes. The manifest schema/storage remains planned, not implemented.
6. Calibrate only on assigned calibration/development evidence, retaining fits, residuals, identifiability and uncertainty. Report evaluation separately per observable/regime using the [protocol's decision rules](validation-protocol.md#6-tolerance-and-decision-methodology). Do not choose CONF-B/CONF-C, windows, metrics or tolerances using held-out outcomes and then claim the same outcomes as untouched confirmation.
7. If evaluation triggers retuning, preserve the original result and mark that evaluation set as exposed for the revised model. Obtain/qualify new independent evaluation evidence for a renewed accuracy claim. If too few independent records exist, use the evidence for calibration or qualitative comparison and leave physical acceptance BLOCKED; do not claim a split by relabelling the same data.

## Scenario evidence coverage and gaps

Refer to the [catalogue's scenario definitions](scenarios/scenario-catalog.md#4-scenario-summary) for the authoritative configuration/profile differences. Every row below is a need or candidate connection, not an acceptance result.

| Scenario | Evidence needed | Honest present coverage |
|---|---|---|
| SCN-001 — nominal | Matched steady/cycle reference, nominal contact inputs, film/friction measurement mapping and periodicity bounds | No qualified physical reference or frozen nominal point; film study is a candidate only |
| SCN-002 — sustained high load | Compatible load/contact mapping and higher-load reference at fixed speed, with supported regime interpretation | No qualified matched load series; do not assume the cited studies supply it |
| SCN-003 — transient load | Defined finite ramps/recovery plus suitable time-resolved reference and model-supported dynamics | No qualified transient observations/profile; steady literature cannot establish lag |
| SCN-004 — cooling degradation | Thermal/cooling model, supported heat-removal parameter, computed temperature/heat quantities and suitable physical reference | No implemented model or qualified thermal dataset; imposed-temperature sensitivity cannot replace this case |
| SCN-005 — viscosity weakness | Matched viscosity–temperature evidence, a supported adverse case, independent film/adequacy interpretation and detectable-change criterion | No selected viscosity pair, qualified film comparison or adequacy threshold |
| SCN-006 — correction | Same metric/profile as SCN-005; CONF-A/B/C evidence, resolved improvement and non-regression/adequacy criteria | No selected correction or measurements/results; restoring CONF-A is not a new optimized design |

Later quantitative liner-wear evaluation requires a chosen wear quantity/law, appropriate calibration and held-out wear observations, material/exposure matching and justified transfer limits. The tribometer citation does not close those requirements, and no catalogue case currently has validated wear evidence.

## Team decisions still required

- Choose the contact/lubrication and later wear formulations and the exact observables that need independent data (#13/#33/#4).
- Verify access, reuse permissions, available artifacts, measurement definitions, conditions and uncertainty in REF-HYDRA-FILM and REF-TRIBO-WEAR; decide whether either is quantitatively usable or only contextual (#4).
- Assemble the matched selected-variant parameter package, source the viscosity laws and operating envelope, and qualify any transfer between studies (#3/#4/#7).
- Select actual independent calibration/evaluation groups after qualification; decide how to obtain missing evidence without assuming engine access or a future acquisition campaign (#4/#33).
- Approve source-specific uncertainty treatment, per-observable/per-regime tolerances and adequacy/change criteria; establish review ownership and evidence storage/access rules (#4/#7).
- Decide whether thermal evidence/model work is feasible for SCN-004 or whether the demonstration remains explicitly partial; keep quantitative wear and lifetime claims open/excluded until their evidence exists.

The [protocol's decision register](validation-protocol.md#12-model-limitations-and-decisions-requiring-team-input) consolidates these with model, scenario, numerical and gate decisions. No source in this inventory presently supports an accepted physical-accuracy result.
