"""Independent limiting, closed-form, conservation and mesh checks; no measured data."""

from dataclasses import replace

import numpy as np
import pytest
from scipy.optimize import brentq

from vtwin.domain.errors import InvalidInput
from vtwin.domain.lubrication import Wedge
from vtwin.engine.lubrication import analytical_pressure, balance_load, solve_wedge

CASE = Wedge(1e-3, 1e-2, 1e-2, 1.0, 2e-6, 1e-6)


def closed_form_load(case: Wedge) -> float:
    """Integral of the linear-wedge analytical pressure, evaluated independently."""
    a = case.outlet_film_m + case.inlet_rise_m
    b = case.outlet_film_m
    return float(
        6
        * case.viscosity_pa_s
        * case.sliding_speed_m_s
        * case.width_m
        * case.length_m**2
        / (a - b) ** 2
        * (np.log(a / b) - 2 * (a - b) / (a + b))
    )


def test_parallel_film_has_zero_pressure_and_couette_friction() -> None:
    case = replace(CASE, inlet_rise_m=0.0)
    result = solve_wedge(case)
    expected_shear = case.viscosity_pa_s * case.sliding_speed_m_s / case.outlet_film_m
    np.testing.assert_array_equal(result.pressure_pa, 0.0)
    np.testing.assert_allclose(result.moving_wall_resisting_shear_pa, expected_shear, rtol=1e-14)
    assert result.supported_load_n == 0.0
    assert result.moving_wall_friction_n == pytest.approx(
        expected_shear * case.width_m * case.length_m, rel=1e-14
    )


def test_stationary_wedge_has_no_pressure_or_shear() -> None:
    result = solve_wedge(replace(CASE, sliding_speed_m_s=0.0))
    np.testing.assert_array_equal(result.pressure_pa, 0.0)
    np.testing.assert_array_equal(result.moving_wall_resisting_shear_pa, 0.0)


def test_wedge_boundary_sign_flow_and_immutable_binary64() -> None:
    result = solve_wedge(CASE)
    assert result.pressure_pa[0] == result.pressure_pa[-1] == 0
    assert np.all(result.pressure_pa[1:-1] > 0)
    assert result.film_m[-1] == CASE.outlet_film_m
    assert result.film_m[0] == CASE.outlet_film_m + CASE.inlet_rise_m
    # Constant volume flux per unit width is the discretized mass balance.
    assert np.ptp(result.flow_per_width_m2_s) / np.mean(result.flow_per_width_m2_s) < 1e-8
    for array in (result.x_m, result.film_m, result.pressure_pa):
        assert np.all(np.isfinite(array))
        assert array.dtype == np.float64
        assert not array.flags.writeable


def test_pressure_load_and_full_wall_friction_converge_to_closed_form() -> None:
    errors = []
    load_errors = []
    friction_errors = []
    a = CASE.outlet_film_m + CASE.inlet_rise_m
    b = CASE.outlet_film_m
    expected_load = closed_form_load(CASE)
    expected_couette = (
        CASE.width_m
        * CASE.viscosity_pa_s
        * CASE.sliding_speed_m_s
        * CASE.length_m
        / CASE.inlet_rise_m
        * np.log(a / b)
    )
    # Integration by parts: B integral(h p'/2) dx = rise * load / (2 L).
    expected_friction = expected_couette + CASE.inlet_rise_m * expected_load / (2 * CASE.length_m)
    for nodes in (51, 101, 201, 401, 801):
        result = solve_wedge(CASE, nodes)
        exact = analytical_pressure(CASE, result.x_m)
        errors.append(float(np.max(np.abs(result.pressure_pa - exact)) / np.max(exact)))
        load_errors.append(abs(result.supported_load_n / expected_load - 1))
        friction_errors.append(abs(result.moving_wall_friction_n / expected_friction - 1))
    assert np.all(np.diff(errors) < 0)
    assert np.all(np.diff(load_errors) < 0)
    assert np.all(np.diff(friction_errors) < 0)
    # A factor two spacing refinement should reduce the second-order error by about four.
    assert 3.8 < errors[-2] / errors[-1] < 4.2
    assert errors[-1] < 1e-5
    assert load_errors[-1] < 1e-5
    assert friction_errors[-1] < 1e-5


def test_load_balance_predicts_film_and_converges_to_analytical_root() -> None:
    applied = 5.0
    bracket = (0.2e-6, 8e-6)
    exact_film = brentq(
        lambda film: closed_form_load(replace(CASE, outlet_film_m=film)) - applied,
        *bracket,
        xtol=1e-18,
    )
    errors = []
    for nodes in (101, 201, 401, 801):
        result = balance_load(CASE, applied, bracket, nodes)
        assert abs(result.supported_load_n / applied - 1.0) < 1e-9
        assert result.wedge.inlet_rise_m == CASE.inlet_rise_m
        errors.append(abs(result.wedge.outlet_film_m / exact_film - 1))
    assert np.all(np.diff(errors) < 0)
    assert errors[-1] < 1e-5
    assert CASE.outlet_film_m == 2e-6  # Original prescribed case is preserved.


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("length_m", 0.0),
        ("width_m", -1.0),
        ("viscosity_pa_s", np.nan),
        ("outlet_film_m", 0.0),
        ("outlet_film_m", np.inf),
        ("sliding_speed_m_s", -1.0),
        ("inlet_rise_m", -1e-6),
        ("inlet_rise_m", np.nan),
        ("outlet_film_m", 1e-3),
    ],
)
def test_invalid_or_unsupported_geometry_is_rejected(field: str, value: float) -> None:
    with pytest.raises(InvalidInput):
        solve_wedge(replace(CASE, **{field: value}))


@pytest.mark.parametrize("nodes", [2, True, 4.5, 100_002])
def test_invalid_grid_is_rejected(nodes: int) -> None:
    with pytest.raises(InvalidInput):
        solve_wedge(CASE, nodes)


@pytest.mark.parametrize("load", [0.0, -1.0, np.nan, 1e10])
def test_invalid_or_unbracketed_load_is_rejected(load: float) -> None:
    with pytest.raises(InvalidInput):
        balance_load(CASE, load, (0.2e-6, 8e-6))


@pytest.mark.parametrize("bracket", [(0.0, 1e-6), (2e-6, 1e-6), (1e-6, np.inf)])
def test_invalid_film_bracket_is_rejected(bracket: tuple[float, float]) -> None:
    with pytest.raises(InvalidInput):
        balance_load(CASE, 5.0, bracket)


@pytest.mark.parametrize("field", ["inlet_rise_m", "sliding_speed_m_s"])
def test_load_balance_without_hydrodynamic_support_is_rejected(field: str) -> None:
    with pytest.raises(InvalidInput):
        balance_load(replace(CASE, **{field: 0.0}), 5.0, (0.2e-6, 8e-6))
