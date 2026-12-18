"""Reproduce the synthetic December 18 issue #11 calculation, CSVs and PNG."""

import argparse
import json
import platform
import sys
from dataclasses import asdict, replace
from importlib.metadata import version
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from vtwin.domain.lubrication import LubricationResult, Wedge
from vtwin.engine.lubrication import analytical_pressure, balance_load, solve_wedge

# All values are chosen for numerical illustration, not sourced engine inputs.
EXAMPLE = Wedge(1e-3, 1e-2, 1e-2, 1.0, 2e-6, 1e-6)
APPLIED_LOAD_N = 5.0
TEMPERATURE_K = 313.15
FILM_BRACKET_M = (0.2e-6, 8e-6)
GRIDS = (51, 101, 201, 401, 801)


def save_field(path: Path, result: LubricationResult) -> None:
    np.savetxt(
        path,
        np.column_stack(
            (
                result.x_m,
                result.film_m,
                result.pressure_pa,
                analytical_pressure(result.wedge, result.x_m),
                result.couette_shear_pa,
                result.moving_wall_resisting_shear_pa,
            )
        ),
        delimiter=",",
        header=(
            "x_m,film_m,pressure_pa,analytical_pressure_pa,"
            "couette_shear_pa,moving_wall_resisting_shear_pa"
        ),
        comments="",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("artifacts/lubrication"))
    args = parser.parse_args()
    output = args.output
    output.mkdir(parents=True, exist_ok=True)
    rows = []
    pressure_errors = []
    balanced_films = []
    for nodes in GRIDS:
        prescribed = solve_wedge(EXAMPLE, nodes)
        predicted = balance_load(EXAMPLE, APPLIED_LOAD_N, FILM_BRACKET_M, nodes)
        exact = analytical_pressure(EXAMPLE, prescribed.x_m)
        error = float(np.max(np.abs(prescribed.pressure_pa - exact)) / np.max(exact))
        pressure_errors.append(error)
        balanced_films.append(predicted.wedge.outlet_film_m)
        rows.append(
            (
                nodes,
                prescribed.supported_load_n,
                error,
                prescribed.moving_wall_friction_n,
                predicted.wedge.outlet_film_m,
                predicted.supported_load_n,
                abs(predicted.supported_load_n / APPLIED_LOAD_N - 1.0),
            )
        )
    save_field(output / "prescribed_film.csv", prescribed)
    save_field(output / "load_balanced_film.csv", predicted)
    np.savetxt(
        output / "grid_convergence.csv",
        np.asarray(rows),
        delimiter=",",
        header=(
            "nodes,prescribed_load_n,pressure_relative_max_error,moving_wall_friction_n,"
            "predicted_minimum_film_m,balanced_load_n,load_relative_residual"
        ),
        comments="",
    )

    parallel = solve_wedge(replace(EXAMPLE, inlet_rise_m=0.0))
    expected_shear = EXAMPLE.viscosity_pa_s * EXAMPLE.sliding_speed_m_s / EXAMPLE.outlet_film_m
    expected_force = expected_shear * EXAMPLE.length_m * EXAMPLE.width_m
    flow_relative_spread = float(np.ptp(prescribed.flow_per_width_m2_s)) / float(
        np.mean(np.abs(prescribed.flow_per_width_m2_s))
    )
    finest_film_change = abs(balanced_films[-1] / balanced_films[-2] - 1.0)
    finest_load_change = abs(rows[-1][1] / rows[-2][1] - 1.0)
    finest_friction_change = abs(rows[-1][3] / rows[-2][3] - 1.0)
    checks = {
        "parallel_zero_pressure": bool(np.all(parallel.pressure_pa == 0)),
        "parallel_shear_mu_U_over_h": bool(
            np.allclose(parallel.moving_wall_resisting_shear_pa, expected_shear, rtol=1e-12)
        ),
        "parallel_friction_mu_U_A_over_h": bool(
            np.isclose(parallel.moving_wall_friction_n, expected_force, rtol=1e-12)
        ),
        "zero_gauge_boundary_pressure": all(
            result.pressure_pa[0] == result.pressure_pa[-1] == 0
            for result in (prescribed, predicted)
        ),
        "nonnegative_pressure_without_clipping": all(
            bool(np.all(result.pressure_pa >= 0)) for result in (prescribed, predicted)
        ),
        "pressure_error_decreases_each_refinement": bool(np.all(np.diff(pressure_errors) < 0)),
        "pressure_relative_max_error_below_1e_5": pressure_errors[-1] < 1e-5,
        "load_grid_change_below_1e_4": finest_load_change < 1e-4,
        "friction_grid_change_below_1e_4": finest_friction_change < 1e-4,
        "predicted_film_grid_change_below_1e_4": finest_film_change < 1e-4,
        "load_relative_residual_below_1e_9": rows[-1][-1] < 1e-9,
        "flow_relative_spread_below_1e_8": flow_relative_spread < 1e-8,
    }
    fig, axes = plt.subplots(2, 1, figsize=(8, 7), sharex=True, layout="constrained")
    axes[0].plot(prescribed.x_m * 1e3, prescribed.pressure_pa / 1e6, label="Prescribed h_min")
    axes[0].plot(
        prescribed.x_m * 1e3,
        analytical_pressure(EXAMPLE, prescribed.x_m) / 1e6,
        "--",
        label="Analytical (prescribed film)",
    )
    axes[0].plot(predicted.x_m * 1e3, predicted.pressure_pa / 1e6, label="Load-balanced h_min")
    axes[0].set_ylabel("Gauge pressure (MPa)")
    axes[0].legend()
    for result, label in ((prescribed, "Prescribed"), (predicted, "Load-balanced")):
        axes[1].plot(result.x_m * 1e3, result.film_m * 1e6, label=label)
    axes[1].set(
        xlabel="Sliding coordinate x (mm); liner U = +1 m/s",
        ylabel="Film thickness (um)",
    )
    axes[1].legend()
    for axis in axes:
        axis.grid(alpha=0.3)
    fig.suptitle("Illustrative steady wedge: synthetic inputs, no engine validation")
    fig.savefig(output / "lubrication.png", dpi=160)
    plt.close(fig)
    summary = {
        "claim": "Numerical verification of an illustrative steady wedge only",
        "prescribed_temperature_k": TEMPERATURE_K,
        "temperature": "Constant label for prescribed viscosity; no thermal state or viscosity law",
        "prescribed_inputs_si": asdict(EXAMPLE),
        "load_balance_inputs": {
            "applied_load_n": APPLIED_LOAD_N,
            "film_bracket_m": FILM_BRACKET_M,
            "fixed_geometry": "inlet_rise_m is fixed; outlet_film_m is replaced by root solve",
        },
        "prescribed_film_result": {
            "minimum_film_input_m": EXAMPLE.outlet_film_m,
            "supported_load_n": prescribed.supported_load_n,
            "peak_pressure_pa": float(np.max(prescribed.pressure_pa)),
            "couette_friction_component_n": prescribed.couette_friction_n,
            "moving_wall_viscous_friction_n": prescribed.moving_wall_friction_n,
        },
        "load_balance_result": {
            "predicted_minimum_film_m": predicted.wedge.outlet_film_m,
            "supported_load_n": predicted.supported_load_n,
            "load_relative_residual": rows[-1][-1],
            "peak_pressure_pa": float(np.max(predicted.pressure_pa)),
            "moving_wall_viscous_friction_n": predicted.moving_wall_friction_n,
        },
        "verification": {
            "nodes": GRIDS,
            "pressure_relative_max_errors": pressure_errors,
            "finest_load_relative_change": finest_load_change,
            "finest_friction_relative_change": finest_friction_change,
            "finest_predicted_film_relative_change": finest_film_change,
            "flow_relative_spread": flow_relative_spread,
            "parallel_shear_pa": expected_shear,
            "parallel_friction_n": parallel.moving_wall_friction_n,
            "checks": checks,
            "all_passed": all(checks.values()),
        },
        "environment": {
            "python": sys.version,
            "platform": platform.platform(),
            "packages": {name: version(name) for name in ("numpy", "scipy", "matplotlib")},
        },
        "artifacts_directory": str(output.resolve()),
    }
    rendered = json.dumps(summary, indent=2, allow_nan=False) + "\n"
    (output / "summary.json").write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
