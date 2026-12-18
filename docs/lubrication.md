# Elementary lubrication — December 18, 2026

[Issue #11](https://github.com/V-Twin-EIP/V-Twin/issues/11): a **synthetic numerical
demonstration**, not a Ricardo Hydra prediction or experimental validation.

## Repository fit and provenance

Inspected clean baseline `a0e70a9`: slider-crank kinematics, SciPy `solve_ivp`
adapter, analytical ODE tests, [#3 catalogue](validation/scenarios/scenario-catalog.md),
[#4 protocol](validation/validation-protocol.md),
[data inventory](validation/reference-datasets.md),
[engine input review](research/reference-engine-and-design-inputs.md) and
[expert review](experts/reviews/rob-dwyer-joyce-tribology-review.md).
Matched contact inputs and independent observations remain unqualified. No
parameters or measurements were extracted from the expert papers.

New SI records live in `src/vtwin/domain/lubrication.py`; the solver lives in
`src/vtwin/engine/lubrication.py`. Plotting/output are separate in
`scripts/lubrication_example.py`. This spatial boundary-value problem uses a
banded linear solve, consistent with [ADR 0002](architecture/adr/0002-reference-engine-and-numerical-policy.md),
not the ODE integrator. Runner, UI, schemas and existing files are unchanged.
The module is independently callable but not registered with the runner.

## Equation, parameters and domain

An idealized stationary ring lies above a flat liner moving at `+U`. Coordinate
`x` follows sliding over length `L`; `z` crosses the film. For strip width `B`:

```text
h(x) = h_out + delta_h (1 - x/L)
d/dx [h^3 dp/dx] = 6 mu U dh/dx
p(0) = p(L) = 0 Pa gauge; W = B integral p dx
```

The model is steady, 1D, isothermal, incompressible and Newtonian, with constant
dynamic viscosity, smooth rigid surfaces, no slip, negligible inertia and no
squeeze motion or side leakage. Both edges open to the same ambient pressure;
flow need not vanish. Positive `U` through this converging film gives nonnegative
pressure without clipping or a cavitation model. Parallel films and zero speed
are supported limits; diverging films/reversed motion are rejected.

**Every parameter below is an illustrative choice**, with no empirical
uncertainty or real-engine applicability assigned:

| Input | SI value |
|---|---:|
| Length `L`; uniform transverse strip width `B` | `1e-3 m`; `1e-2 m` |
| Dynamic viscosity `mu`; sliding speed `U` | `1e-2 Pa s`; `1 m/s` |
| Isothermal temperature label | `313.15 K` |
| Absolute inlet rise `delta_h` | `1e-6 m` |
| Minimum/outlet film, prescribed case | `2e-6 m` |
| Inlet and outlet gauge pressures | `0 Pa` |
| Applied normal load, load-balance case | `5 N` |
| Root bracket for outlet film | `[0.2e-6, 8e-6] m` |
| Uniform grids | `51, 101, 201, 401, 801` nodes |

Temperature is a label for the prescribed constant viscosity, not a computed
state or viscosity law. `B` is a local strip width, not cylinder circumference.
The API requires finite positive lengths/viscosity, nonnegative rise/speed,
3–100001 nodes and `h_in/L <= 0.01`. These guards do not qualify oil suitability,
film Reynolds number or roughness separation; density/roughness evidence is absent.

For the first case **h_min is input** and supported load is output. For the second,
Brent iteration in `log(h_out)` balances integrated load against 5 N while holding
the **absolute inlet rise fixed**: both endpoint heights shift. The initial
outlet-film value is replaced. Thus **h_min is predicted only conditionally on
this synthetic fixed-taper model**, not for an engine. Root tolerance is `1e-12`
in log-film and required relative load residual is `<1e-9`. Invalid inputs,
unbracketed load and absent hydrodynamic support raise explicit errors.

## Friction and independent checks

The velocity is `u(z)=U(1-z/h)+p' z(z-h)/(2 mu)`. Signed resisting traction on the
moving lower liner is `tau=mu U/h + h p'/2` (Pa). Reported resistance is
`F=B integral tau dx` (N); actual fluid force on that liner is `-F` along x.
The Couette component `B integral mu U/h dx` is reported separately; it is not
the full wedge friction. No asperity contribution is included.

For constant film and equal boundary pressures, **p=0**, **tau=mu U/h**, and
**F=mu U A/h**, where `A=B L`: the example gives `5000 Pa` and `0.05 N`.
For a linear wedge, direct integration of Reynolds independently gives, with
`a=h_in`, `b=h_out`, `s=x/L`:

```text
p = 6 mu U L delta_h s(1-s) / [(a+b) h^2]
W_exact = 6 mu U B L^2 / delta_h^2 * [ln(a/b) - 2 delta_h/(a+b)]
F_Couette_exact = mu U B L / delta_h * ln(a/b)
F_exact = F_Couette_exact + delta_h W_exact/(2 L)
```

The last identity follows by integration by parts with zero edge pressures.
The parallel check uses its own limit to avoid cancellation. Reynolds has units
`Pa m` on each side; integrating pressure over `B dx` yields N.

The numerical scheme uses conservative centred differences with midpoint `h^3`,
binary64 banded solves, trapezoidal resultants and second-order pressure gradients.
Face flux `q=U h/2-h^3 p'/(12 mu)` must remain constant. Tests independently check
pressure, integrated load and full friction against the formulas above, and
load-balanced film against an analytical-load root. They also cover zero speed,
boundaries, positivity, flow conservation, grid refinement and explicit failures.

Predeclared software criteria: finest relative pressure error `<1e-5`; last
load/friction/predicted-film refinement changes `<1e-4`; relative root residual
`<1e-9`; relative flux spread `<1e-8`. These are not #4 physical tolerances.

## Run and artifacts

From the V-Twin root, with Python **3.13.16** and uv **0.13.1**:

```sh
uv sync --locked --extra api
uv run --locked --extra api --with matplotlib==3.11.0 python scripts/lubrication_example.py --output artifacts/lubrication
uv run --locked --extra api pytest tests/test_lubrication.py
uv run --locked --extra api pytest
uv run --locked --extra api python scripts/check_quality.py
uv run --locked --extra api vtwin check-numerics
```

Matplotlib is a pinned example-only extra; core dependencies and lockfile are
unchanged. Agg rendering needs no display. The example prints JSON, exits nonzero
if a check fails and regenerates these ignored artifacts (use another `--output`
directory to preserve a separate attempt):

| Under `artifacts/lubrication/` | Contents |
|---|---|
| `prescribed_film.csv` | 801 SI samples of x, prescribed h, numerical/analytical p and Couette/full moving-wall traction |
| `load_balanced_film.csv` | Same fields with conditionally predicted h |
| `grid_convergence.csv` | Five grids: load, pressure error, friction, predicted h and load residual |
| `lubrication.png` | One figure: pressure and film profiles, with an analytical overlay |
| `summary.json` | Inputs, classifications, numerical results, checks and runtime/library versions |

CSV headers carry SI units; plots convert to mm/MPa/micrometres. CSV/JSON values
are authoritative. No experimental observations are included.

## Executed results and limits of verification

Executed December 18 on Windows 11 with the toolchain above, NumPy **2.5.4**,
SciPy **1.18.1**, Matplotlib **3.11.0**, pytest **9.1.1**, using the existing lockfile.
All example checks passed, artifacts were inspected and the PNG visually reviewed.

| Finest-grid result | Value |
|---|---:|
| Prescribed minimum film (input) | `2 micrometres` |
| Supported load; peak gauge pressure | `3.2790585715 N`; `499999.8992 Pa` |
| Couette component; full moving-wall resistance | `0.04054651262 N`; `0.04218600041 N` |
| Conditional predicted minimum film for 5 N | `1.6777839879 micrometres` |
| Balanced load; relative residual | `4.999999999998 N`; `4.55e-13` |
| Parallel-film pressure / shear / force | `0 Pa / 5000 Pa / 0.05 N` |
| Finest relative pressure error; relative flux spread | `2.04e-7`; `1.51e-13` |
| Last load / friction / predicted-film relative changes | `5.76e-6 / 3.03e-6 / 2.59e-6` |

Pressure errors on successive grids were
`5.22e-5, 1.31e-5, 3.27e-6, 8.17e-7, 2.04e-7`: second-order convergence.
**27 lubrication tests passed** (`lubrication-pytest.xml`). The existing ODE check
passed: error `1.53e-10` versus threshold `1e-7`.

Full suite: **137 passed, 2 failed** (`pytest.xml`). Failures are
`test_shell.py::test_run_then_list_are_rendered_as_text` and
`test_shell.py::test_background_job_is_listed_then_stopped`. Both reproduce on
an untouched archive of baseline `a0e70a9` under a path containing spaces
(`baseline-shell-pytest.xml`); the first passes without spaces. They are unchanged.

Lint, formatting, import boundaries and strict typing of both new modules pass.
Full mypy still reports nine baseline errors in `adapters/shell.py` (unused
ignores/Windows readline attributes), reproduced independently; see
`artifacts/python-quality.json`. Frontend check was attempted but stopped at
missing ESLint/dependencies; installed Node 22.23.2/npm 10.9.8 also differ from
the frontend requirements. No frontend pass is claimed.

This session used an isolated runtime because system uv was old and the Store
Python launcher unusable. Actual uv executable:
`C:/Users/atanb/AppData/Local/Temp/vtwin-issue11-deliverable/check-env/Scripts/uv.exe`;
`UV_PROJECT_ENVIRONMENT` pointed to
`C:/Users/atanb/AppData/Local/Temp/vtwin-issue11-deliverable/repo-env`.
The declared project toolchain was not relaxed.

## Issue #11 criteria

| Criterion | Completion boundary |
|---|---|
| Dec 18 elementary reproducible lubrication example, equation, units, limits and reference check | **Completed for this synthetic case**, with executed tests, summary, CSVs and PNG |
| Dec 18 case/result/data-status handoff; defer integration while inputs are unqualified | **Documented here**; actual mentoring presentation not performed; full engine integration/trials deferred |
| Oil/parts/cooling states with provenance | **Partial**: illustrative local geometry, viscosity and prescribed temperature; full states deferred |
| Distinguish mean/lumped temperatures from resolved local quantities | **Completed for this example**: no temperature solved; h/p/traction are local 1D fields; full thermal documentation deferred |
| Energy conservation, heating/cooling reference cases | **Deferred**: no thermal network/energy equation; force/flow checks do not verify energy |
| Calibration and quantified regime discrepancies | **Deferred**: no qualified independent measurements or experimental validation |
| Technical Track parameters, limits, results, failure cases | **Numerical subset completed**; physical validation deferred |
| Dec 4 SCN-001/CONF-A and optional oil comparison | **Deferred**: no frozen engine scenario or calibrated oil pair |
| Wear and PINN comparison | **Deferred**: no wear law, damage/lifetime output or learning model |

Full #11 and #4 V0/V1/V2 gates are **not declared complete**. Cavitation,
starvation, mixed/boundary lubrication, roughness, elasticity, ring motion/tilt,
gas loading, reciprocation/dead-centre squeeze, thermal evolution, side leakage
and curvature remain outside this domain. The static root does not prove ring
stability or engine film thickness.

Next: qualify matched geometry/load/kinematics/oil and an independent film/friction
benchmark; agree measurement mapping and tolerances under #4, add applicable
cavitation/transient physics, then integrate with the runner. Thermal network,
real-engine calibration, experimental validation, wear and PINN work remain open.
