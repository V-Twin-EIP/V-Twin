"""Steady 1D Reynolds boundary-value solver; no engine or thermal coupling.

    d/dx(h**3 dp/dx) = 6 mu U dh/dx; p(0) = p(L) = 0 gauge.

The lower liner moves at +U; the upper idealized ring is stationary. Only a
converging or parallel, fully flooded, rigid, isothermal Newtonian film is supported.
Pressure is never clipped. See docs/lubrication.md for derivation and scope.
"""

from dataclasses import replace

import numpy as np
from scipy.linalg import solve_banded
from scipy.optimize import brentq

from vtwin.domain.errors import InvalidInput
from vtwin.domain.lubrication import LubricationResult, Wedge
from vtwin.domain.numerics import FloatArray, IntegrationFailure


def _validate(wedge: Wedge, nodes: int) -> None:
    for name in ("length_m", "width_m", "viscosity_pa_s", "outlet_film_m"):
        value = getattr(wedge, name)
        if not np.isfinite(value) or value <= 0:
            raise InvalidInput(f"{name} must be finite and positive.")
    for name in ("sliding_speed_m_s", "inlet_rise_m"):
        value = getattr(wedge, name)
        if not np.isfinite(value) or value < 0:
            raise InvalidInput(f"{name} must be finite and nonnegative for this model.")
    if isinstance(nodes, bool) or not isinstance(nodes, int) or not 3 <= nodes <= 100_001:
        raise InvalidInput("nodes must be an integer from 3 to 100001.")
    if (wedge.outlet_film_m + wedge.inlet_rise_m) / wedge.length_m > 0.01:
        raise InvalidInput("This demonstration requires inlet film / length <= 0.01.")


def solve_wedge(wedge: Wedge, nodes: int = 801) -> LubricationResult:
    """Conservative centred differences with midpoint h**3; trapezoidal resultants."""
    _validate(wedge, nodes)
    s = np.linspace(0.0, 1.0, nodes)
    x = wedge.length_m * s
    film = wedge.outlet_film_m + wedge.inlet_rise_m * (1.0 - s)
    relative_film = film / wedge.outlet_film_m
    face_h = 0.5 * (film[:-1] + film[1:])
    conductance = (0.5 * (relative_film[:-1] + relative_film[1:])) ** 3
    # Scale lengths by L and h_out; retain pressure in Pa to avoid tiny matrix entries.
    matrix = np.zeros((3, nodes - 2))
    matrix[1] = conductance[:-1] + conductance[1:]
    matrix[0, 1:] = -conductance[1:-1]
    matrix[2, :-1] = -conductance[1:-1]
    forcing = (
        6.0
        * wedge.viscosity_pa_s
        * wedge.sliding_speed_m_s
        * wedge.length_m
        / wedge.outlet_film_m**2
        * (wedge.inlet_rise_m / wedge.outlet_film_m)
        / (nodes - 1) ** 2
    )
    pressure = np.zeros(nodes)
    pressure[1:-1] = solve_banded((1, 1), matrix, np.full(nodes - 2, forcing))
    gradient = np.gradient(pressure, x, edge_order=2)
    couette = wedge.viscosity_pa_s * wedge.sliding_speed_m_s / film
    resisting_shear = couette + 0.5 * film * gradient
    flow = wedge.sliding_speed_m_s * face_h / 2.0 - face_h**3 * np.diff(pressure) / np.diff(x) / (
        12.0 * wedge.viscosity_pa_s
    )
    arrays = (x, film, pressure, couette, resisting_shear, flow)
    if not all(np.all(np.isfinite(array)) for array in arrays) or np.min(pressure) < 0:
        raise IntegrationFailure("Reynolds solution is nonfinite or has negative gauge pressure.")
    load = float(wedge.width_m * np.trapezoid(pressure, x))
    couette_force = float(wedge.width_m * np.trapezoid(couette, x))
    friction = float(wedge.width_m * np.trapezoid(resisting_shear, x))
    if not all(np.isfinite(value) for value in (load, couette_force, friction)):
        raise IntegrationFailure("Reynolds resultants are nonfinite.")
    for array in arrays:
        array.setflags(write=False)
    return LubricationResult(
        wedge,
        x,
        film,
        pressure,
        couette,
        resisting_shear,
        flow,
        load,
        couette_force,
        friction,
    )


def analytical_pressure(wedge: Wedge, x_m: FloatArray) -> FloatArray:
    """Independent closed-form solution for a linear film with zero end pressures."""
    _validate(wedge, 3)
    s = np.asarray(x_m, dtype=np.float64) / wedge.length_m
    if not np.all(np.isfinite(s)) or np.any((s < 0) | (s > 1)):
        raise InvalidInput("Analytical sample coordinates must lie in [0, L].")
    film = wedge.outlet_film_m + wedge.inlet_rise_m * (1.0 - s)
    return (
        6.0
        * wedge.viscosity_pa_s
        * wedge.sliding_speed_m_s
        * wedge.length_m
        * wedge.inlet_rise_m
        * s
        * (1.0 - s)
        / ((2.0 * wedge.outlet_film_m + wedge.inlet_rise_m) * film**2)
    )


def balance_load(
    wedge: Wedge,
    applied_load_n: float,
    film_bracket_m: tuple[float, float],
    nodes: int = 801,
) -> LubricationResult:
    """Find h_out by load balance, keeping the *absolute inlet rise* fixed.

    This replaces the supplied outlet film; it does not fit viscosity or geometry.
    Log-film Brent iteration has dimensionless root tolerance 1e-12. The physical
    bracket must enclose the requested positive load; failures are explicit.
    """
    _validate(wedge, nodes)
    if not np.isfinite(applied_load_n) or applied_load_n <= 0:
        raise InvalidInput("Applied load must be finite and positive.")
    if wedge.inlet_rise_m == 0 or wedge.sliding_speed_m_s == 0:
        raise InvalidInput("Positive load balance requires a converging film and positive speed.")
    low, high = film_bracket_m
    if not (np.isfinite(low) and np.isfinite(high) and 0 < low < high):
        raise InvalidInput("Film bracket must be finite, positive and increasing.")

    def residual(log_film: float) -> float:
        case = replace(wedge, outlet_film_m=float(np.exp(log_film)))
        return solve_wedge(case, nodes).supported_load_n / applied_load_n - 1.0

    endpoints = (residual(float(np.log(low))), residual(float(np.log(high))))
    if endpoints[0] * endpoints[1] > 0:
        raise InvalidInput("Film bracket does not enclose the prescribed load.")
    log_film = brentq(residual, np.log(low), np.log(high), xtol=1e-12, rtol=1e-12)
    result = solve_wedge(replace(wedge, outlet_film_m=float(np.exp(log_film))), nodes)
    if abs(result.supported_load_n / applied_load_n - 1.0) > 1e-9:
        raise IntegrationFailure("Load balance did not meet relative residual 1e-9.")
    return result
